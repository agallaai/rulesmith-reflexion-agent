$ErrorActionPreference = "Stop"

$experimentRoot = "runs/experiments/v3_repeats"

function Run-Python {
    param([string[]]$Arguments)

    & python @Arguments

    if ($LASTEXITCODE -ne 0) {
        throw "Python execution failed: $Arguments"
    }
}

foreach ($i in 2..3) {

    Write-Host "`n========================================"
    Write-Host "STARTING EXPERIMENT RUN $i"
    Write-Host "========================================"

    $archive = "$experimentRoot/run$i"

    # Prevent overwriting previous experiments
    if (Test-Path $archive) {
        throw "Archive already exists: $archive"
    }

    if ((Test-Path "runs/oneshot") -or
        (Test-Path "runs/reflexion_v3")) {
        throw "Previous output directories still exist."
    }

    # Generate fresh implementations
    Run-Python -Arguments @(
        "starter/oneshot.py"
    )

    Run-Python -Arguments @(
        "starter/reflexion_graph_v3.py"
    )

    # Verify completeness
    $baselineCount = @(
        Get-ChildItem runs/oneshot/RS-*.py
    ).Count

    $reflexionCount = @(
        Get-ChildItem runs/reflexion_v3/RS-*.py
    ).Count

    $traceCount = @(
        Get-ChildItem runs/reflexion_v3/traces/*.json
    ).Count

    if ($baselineCount -ne 20 -or
        $reflexionCount -ne 20 -or
        $traceCount -ne 20) {
        throw "Experiment incomplete. Stopping."
    }

    # Score both approaches
    foreach ($suite in @("visible", "check")) {

        Run-Python -Arguments @(
            "harness/score.py",
            "runs/oneshot",
            "--suite",
            $suite
        )

        Run-Python -Arguments @(
            "harness/score.py",
            "runs/reflexion_v3",
            "--suite",
            $suite
        )
    }

    # Verify score files
    foreach ($folder in @(
        "runs/oneshot",
        "runs/reflexion_v3"
    )) {
        if (-not (Test-Path "$folder/score_check.json")) {
            throw "Missing score file: $folder"
        }
    }

    # Archive experiment
    New-Item -ItemType Directory $archive | Out-Null

    Move-Item runs/oneshot "$archive/oneshot"

    Move-Item runs/reflexion_v3 "$archive/reflexion"

    Write-Host "EXPERIMENT RUN $i COMPLETED"
}

Write-Host "`nALL EXPERIMENTS COMPLETED"