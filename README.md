# RuleSmith — Banking Rules with a Reflexion Agent

RuleSmith generates Python implementations of banking business rules, executes tests, learns corrective lessons from failures, and retries within a fixed budget. It compares a one-shot LLM baseline with a LangGraph Reflexion agent. V3 adds specification-grounded test generation, test validation and best-so-far selection.

## Results

The primary metric is the fraction of tasks passing **every** official check test. Each run covers the same 20 tasks; all three runs are reported.

| Run | One-shot | Reflexion V3 | Improvement | V3 logical LLM calls |
|---|---:|---:|---:|---:|
| 1 | 14/20 (70%) | 19/20 (95%) | +25 pp | 144 |
| 2 | 12/20 (60%) | 15/20 (75%) | +15 pp | 129 |
| 3 | 12/20 (60%) | 18/20 (90%) | +30 pp | 140 |
| Total | 38/60 | 52/60 | — | 413 |
| Mean accuracy | 63.33% | 86.67% | +23.33 pp | 137.67 per run |

V3 reduced failed task executions from 22 to 8 (63.64% reduction), outperforming One-shot in all three repetitions. Two runs exceeded 17/20. The best check score was 95%; the mean was 86.67%. V3 averaged 6.88 logical LLM calls per task; One-shot is designed for one call per task. Token usage and actual monetary cost were not measured.

See [the full report](submission/REPORT.md), [experiment configuration](submission/configuration/EXPERIMENT_CONFIG.md), and the original evidence under `submission/results/` and `submission/traces/`.

## Architecture

```mermaid
flowchart TD
    S([Task specification]) --> T[Generate self-tests]
    T --> V[Validate self-tests]
    V --> G[Generate Python module]
    G --> E[Evaluate visible and accepted self-tests]
    E --> D{Passed or budget exhausted?}
    D -->|No| R[Reflect on failures]
    R --> M[Append lesson]
    M --> G
    D -->|Yes| B[Select best attempt]
    B --> A[Save code and trace]
    A -.-> C[External check scoring]
```

| Component | Purpose |
|---|---|
| `generate_tests` | Proposes up to six structured JSON cases before candidate generation. |
| `validate_tests` | Reviews specification references and expected outcomes; accepts supported cases. |
| `generate` | Writes the complete candidate; retries include previous code, feedback and all earlier lessons. |
| `evaluate` | Runs official visible tests and the fixed accepted self-test suite. |
| `reflect` | Produces a lesson from development failures and earlier lessons. |
| Router | Stops on development success or budget exhaustion; otherwise reflects and retries. |
| `best_attempt` | Prefers visible-suite success, no load error, visible pass count, self-test pass count, then earlier attempt. |

The first code-generation prompt is shared with One-shot. JSON mode is used only for the test-design and validation calls. Tests cite numbered specification lines, which Python resolves to the original text. If no self-tests survive validation, the graph uses visible-only evaluation. The validation model is fallible; the specification remains authoritative. Lessons and attempts are appended per task, not shared across tasks.

## Repository layout

```text
p1b-rulesmith/
├── README.md
├── CLAUDE.md
├── starter/
│   ├── oneshot.py
│   ├── reflexion_graph_v3.py
│   └── selftest_runner.py
├── harness/
│   ├── runner.py
│   ├── _child.py
│   └── score.py
├── tasks/                         # index.json, spec.md, tests_visible.py
├── eval/check/                    # evaluator only; never agent input
├── test_v3_logic.py
├── runs/
│   ├── oneshot/                   # generated RS-*.py + scores
│   ├── reflexion_v3/              # selected RS-*.py + scores + traces/
│   └── experiments/v3_repeats/    # run1, run2, run3 archives
└── submission/
    ├── REPORT.md
    ├── configuration/
    ├── results/
    └── traces/
```

The complete original RuleSmith starter repository (including the task index, specifications, visible tests and harness child runner) is required. The reviewed submission ZIP is evidence, not a standalone runnable repository. Older V1/V2 files may also be retained. Do not copy the flat retrospective source snapshot over the working source tree.

## Setup (Windows PowerShell)

Run from the root of your local clone. Use the existing virtual environment when reproducing an experiment. Candidate implementations target Python 3.9-compatible standard-library code; the host interpreter must also satisfy the installed OpenAI and LangGraph versions. Python 3.11 is a suggested fresh-environment starting point, not a verified historical version.

```powershell
cd C:\path\to\p1b-rulesmith
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
```

If a captured dependency snapshot exists, review it and install it in a fresh environment:

```powershell
python -m pip install -r submission/configuration/requirements_snapshot.txt
```

Otherwise, use the original repository's requirements file if available. As a minimal fallback for the inspected V3 sources:

```powershell
python -m pip install openai langgraph
```

The fallback is not a historical dependency lock. Do not upgrade the frozen experiment environment just to follow this README. Record the actual versions for a new experiment.

Set the OpenAI API key through your approved secret-management process or interactively for the current PowerShell session (input is masked):

```powershell
$secret = Read-Host 'OpenAI API key' -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
Remove-Variable secret
$env:MODEL = 'gpt-4o-mini'
python -c "from starter.oneshot import MODEL; print(MODEL)"
```

Both agents use `MODEL` from `starter/oneshot.py`. Do not print the key, store it in source, or commit it. The current module constructs an OpenAI client at import, so the environment variable must be present even for mocked tests. For **offline mocked tests only**, use a non-secret placeholder in a separate session if no key is configured; do not use that placeholder for live generation.

## Run the project

**Protect previous results first.** Both generation commands write to fixed output folders and overwrite same-named task files. Keep the existing `runs/experiments/v3_repeats/` archives untouched. Use a separate working copy or archive any existing `runs/oneshot` and `runs/reflexion_v3` before a new experiment. Generated code is untrusted: the harness subprocess/timeouts are not a security sandbox. For safe execution use a restricted VM/container with no sensitive files, no candidate access to secrets, no network and no check tests mounted during development. The generation process needs API access; isolate candidate execution from it. These are recommended precautions, not a claim that the historical harness enforced them.

### 1. Offline unit tests

```powershell
python -m unittest test_v3_logic -v
```

The recorded final run passed all nine tests. They cover JSON validator rejection, retry after visible success, visible-first selection, self-test execution, Decimal scale, invalid rule quotes, empty suites and timeout handling. Mocked tests do not require live LLM requests.

### 2. Optional smoke test

In a clean working copy:

```powershell
python starter/oneshot.py RS-01
python starter/reflexion_graph_v3.py RS-01
python harness/runner.py RS-01 runs/reflexion_v3/RS-01.py --suite visible
```

The smoke test uses live API calls. Do not score a partial output folder as a full run; missing tasks are counted as failures. Archive smoke results or remove the scratch output folders only after confirming they contain no experiment evidence.

### 3. Full generation

```powershell
python starter/oneshot.py
python starter/reflexion_graph_v3.py
```

Check that each folder contains 20 candidate modules, and V3 has 20 traces:

```powershell
(Get-ChildItem runs/oneshot/RS-*.py).Count
(Get-ChildItem runs/reflexion_v3/RS-*.py).Count
(Get-ChildItem runs/reflexion_v3/traces/*.json).Count
```

### 4. Score finalized candidates (human/evaluator only)

Run visible scoring first. Only after generation and selection are complete, the human evaluator runs the official check scorer in a separate evaluation context.

```powershell
python harness/score.py runs/oneshot --suite visible
python harness/score.py runs/reflexion_v3 --suite visible
python harness/score.py runs/oneshot --suite check
python harness/score.py runs/reflexion_v3 --suite check
```

The scorer prints task-level results and writes `score_visible.json` or `score_check.json` into the given directory. Scoring uses no LLM calls. Do not send check-test cases, failure details or results back to an agent to repair or select candidates. Report aggregate scores after the experiment.

### 5. Preserve each run

Use a new archive directory (never reuse the existing three-run evidence). For example:

```powershell
$archive = 'runs/experiments/new_run1'
if (Test-Path $archive) { throw 'Archive already exists' }
New-Item -ItemType Directory $archive | Out-Null
Move-Item runs/oneshot "$archive/oneshot"
Move-Item runs/reflexion_v3 "$archive/reflexion"
```

Repeat with a new archive name for each repetition, holding model, code, prompts and budgets constant. Preserve score files, traces, generated modules and configuration. The existing three-run results are already complete; reproducing them does not require rerunning the benchmark just to submit the project.

### 6. Assignment-compatible output directories (existing evidence)

The assignment requests `runs/oneshot/` and `runs/reflexion/`. V3 writes `runs/reflexion_v3/`. To present the originally reported Run 1 in the required layout, without changing its evidence, copy the archived folders only when the destinations do not exist:

```powershell
if (Test-Path runs/oneshot) { throw 'Preserve existing One-shot output first' }
if (Test-Path runs/reflexion) { throw 'Preserve existing Reflexion output first' }
Copy-Item runs/experiments/v3_repeats/run1/oneshot runs/oneshot -Recurse
Copy-Item runs/experiments/v3_repeats/run1/reflexion runs/reflexion -Recurse
```

These are presentation copies of Run 1 (14/20 vs 19/20), not new experiments. Retain all three archives and report the mean as the primary repeated-run result. Do not replace these copies with a later run based on check performance.

## Configuration and guardrails

| Setting | Value |
|---|---|
| Default model | `gpt-4o-mini` (`MODEL` environment override) |
| Tasks | 20 |
| Candidate generation attempts | At most 4 per task |
| Logical LLM calls | At most 9 per V3 task |
| Proposed self-tests | At most 6 per task |
| Candidate dependencies | Python 3.9-compatible standard library only |
| Memory | Per-task append reducers |
| Evaluation input | Visible tests + accepted self-tests only |

A full V3 run is bounded at 180 logical LLM calls, excluding SDK/provider retries. The One-shot run adds 20 logical calls. No test cases or code from `eval/check/` or private tests may enter generation, reflection, self-test generation/validation or candidate selection.

## Evidence and limitations

- Three original representative traces: `run3_RS-10.json` (dependency repair), `run2_RS-18.json` (currency-formatting retries), `run1_RS-09.json` (all proposed tests rejected during schema validation, followed by check failure).
- RS-09 failed the check suite in all three repetitions. Four tasks failed only in Run 2 and RS-17 failed only in Run 3. Fourteen tasks passed every check run.
- Accepted self-tests can still be wrong; valid tests can also be rejected. Retry performance need not improve monotonically. Benchmark success is not proof of correct financial behavior.
- Check tests were excluded from the intended learning workflow, but earlier aggregate scores informed development. No fresh untouched evaluation or causal ablation is available. The historical harness did not enforce strong file/network isolation.
- Model responses vary; configuration evidence is retrospective. Historical source and dependency equivalence cannot be independently established from the supplied snapshots. Capture missing environment files locally; do not present new hashes as historical ones.
- This project is an educational prototype, not production banking software.

## Troubleshooting

| Symptom | Action |
|---|---|
| `ModuleNotFoundError: starter` | Run from the repository root with the correct virtual environment. |
| Missing API key / authentication error | Verify the session's secret configuration without printing the key. |
| `proposed=0` or `accepted=0` | Inspect the development trace's `test_decisions`; do not consult check cases. |
| `max_attempts` | The agent exhausted its retry budget; inspect development traces without altering the recorded run. |
| Missing output files | Treat the run as incomplete and preserve any partial evidence separately. |

## Project workflow

`CLAUDE.md` documents coding conventions and evaluation boundaries for Claude Code. `submission/CLAUDE_CODE_EXERCISES.md` provides the remaining hands-on exercises (Plan mode, auto memory and a one-node graph) without modifying the frozen V3 experiment. The report and evidence are separate from the practice exercises.
