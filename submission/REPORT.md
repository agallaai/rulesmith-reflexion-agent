# RuleSmith: Improving Banking Business Rule Generation with Reflexion Agents

**Project:** P1B — RuleSmith  
**Final implementation:** Reflexion V3  
**Model:** `gpt-4o-mini` (current configuration confirmed by terminal output)  
**Framework:** Python, LangGraph, OpenAI Chat Completions API, RuleSmith test harness

## 1. Executive summary

RuleSmith is an agentic AI system that generates Python implementations of banking business rules, executes tests, reflects on failures and retries with accumulated corrective lessons. It extends one-shot generation with execution feedback and adds specification-grounded test generation, test validation and best-candidate selection.

Across three repetitions of the 20-task benchmark, One-shot solved 38 of 60 task executions (63.33%), while Reflexion V3 solved 52 of 60 (86.67%). The improvement was 23.33 percentage points, with 14 fewer failed task executions (63.64% reduction in failures). Reflexion outperformed One-shot in every repetition and exceeded the assignment's 17/20 check-score threshold in two of three runs. Its best score was 19/20 (95%), not its average.

The improvement came with additional inference usage: V3 recorded 413 logical LLM calls across 60 tasks, or 6.88 calls per task. The results support the value of the combined architecture on this benchmark, but do not isolate the causal effect of any individual feature or establish production readiness.

## 2. Problem statement and objectives

Banking rules require precise monetary arithmetic, date and time handling, boundary conditions, payment allocation and formatting. One-shot LLM generation can produce implementations that appear plausible but fail at execution or on edge cases. RuleSmith investigates whether iterative, test-driven correction improves the fraction of tasks that pass a separate check suite.

Objectives:

- Implement a LangGraph generate–evaluate–reflect loop with conditional routing, append-only attempt/lesson history and bounded execution.
- Compare One-shot and Reflexion on the same 20 tasks using the same model configuration.
- Keep check tests outside the agent's learning workflow and select candidates using development evidence only.
- Extend the agent with specification-derived self-tests, test acceptance decisions and best-so-far selection.
- Preserve experimental outputs and trace evidence and report all repetitions, including unsuccessful ones.

## 3. Architecture

```mermaid
flowchart TD
    S([Start: task specification]) --> T[Generate tests: JSON cases]
    T --> V[Validate tests: schema and specification evidence]
    V --> G[Generate candidate Python module]
    G --> E[Evaluate visible tests and accepted self-tests]
    E --> D{Pass condition or budget exhausted?}
    D -->|No| R[Reflect on development failures]
    R --> M[Append corrective lesson to memory]
    M --> G
    D -->|Yes| B[Select best candidate using development evidence]
    B --> A[Save candidate and JSON trace]
    A -.-> C[External check scoring]
```

Check scoring is a separate, post-generation operation and has no edge returning into the learning loop. If no self-tests are accepted, the agent falls back to visible-only evaluation and records that condition.

| Node or component | Responsibility |
|---|---|
| `generate_tests()` | Propose up to six additional structured tests from the business specification before generating candidate code. |
| `validate_tests()` | Review the proposed cases against specification evidence and expected outcomes; reject invalid or ambiguous cases. |
| `generate()` | Produce the Python module, incorporating earlier code, development feedback and accumulated lessons on retries. |
| `evaluate()` | Run official visible tests and the accepted additional tests; record the results. |
| `reflect()` | Analyze development-test failures and produce a corrective lesson for subsequent generations. |
| Conditional router | Continue only when the pass condition has not been reached and the attempt/call budget allows. |
| State and memory | Maintain per-task specification, candidate, reports, proposed and accepted tests, decisions, attempt history, lessons and logical call count. Append reducers preserve attempts and lessons. |
| Best-attempt selection | Prioritize official visible-test performance and use self-test performance as additional selection evidence, not check scores. |
| Trace writer | Save the selected module and per-task JSON evidence, including reflections and stop reason. |
| External scorer | Evaluate finalized modules on the check suite after generation. |

### 3.1 Development history

| Version | Change | Single-run check score |
|---|---|---:|
| One-shot (initial baseline) | One generation, no feedback loop | 14/20 |
| Reflexion V1 | Generate, evaluate, reflect, memory and best-so-far selection | 16/20 |
| Reflexion V2 | More detailed repair prompts and visible failure evidence | 15/20 |
| Reflexion V3 (Run 1) | Structured self-test generation and validation | 19/20 |

V1 and V2 are development experiments, not repetitions of V3. V2's lower single-run score does not establish that detailed prompting is inherently worse: LLM generations vary between runs.

### 3.2 Engineering challenges

- **Malformed JSON:** The first V3 smoke test produced no usable tests because the model returned invalid JSON. JSON response mode was enabled only for test generation and validation, retaining normal text mode for code generation and reflection.
- **Specification grounding:** Valid-looking tests were rejected because the model paraphrased Markdown-formatted rule quotations. A numbered specification catalog lets the model reference a line while Python retrieves the original text.
- **Fallible test oracle:** In an early RS-01 test-generation response, the expected fee was $6.50 even though the accompanying arithmetic correctly calculated $4.50 ($3.00 plus 1% of $150.00). The validator is intended to screen inconsistent or unsupported expectations, but acceptance does not prove correctness.
- **Smoke-test success:** After the fixes, an RS-01 smoke test proposed and accepted six cases, passed all three visible and six self-tests, and completed using three logical LLM calls. This was a development smoke test, distinct from the full benchmark runs.

## 4. Experimental methodology

| Parameter | Configuration |
|---|---|
| Benchmark | 20 banking business-rule tasks (RS-01 through RS-20) |
| Model | `gpt-4o-mini` (currently confirmed; historical per-run model settings should be verified from preserved source/configuration and trace metadata) |
| Candidate language | Python 3.9-compatible code, standard library only |
| One-shot budget | One logical generation call per task (assumed from the baseline design; not independently counted here) |
| V3 maximum generations | 4 per task |
| V3 maximum logical LLM calls | 9 per task: up to 2 test-design/validation calls, 4 generations and 3 reflections |
| Additional test budget | Up to 6 proposed tests per task |
| Repetitions | 3 reported runs of each approach |
| Development feedback | Official visible tests and accepted specification-derived self-tests |
| Final evaluation | Official check suite via `harness/score.py` |
| Primary metric | Tasks passing every check case divided by total tasks |
| Secondary metrics | Logical LLM calls, repair transitions, test acceptance and stop reasons |

The reported repetitions use the frozen V3 approach, with fresh generations and separate archived output directories. Historical code hashes, environment snapshots and API settings have not been independently audited for this report. Run 1 uses the original One-shot baseline paired with the first full V3 run. Earlier aggregate check results informed development of the subsequent architecture; therefore, the repeated experiments measure consistency on a previously used benchmark, not an untouched held-out dataset.

A task is counted as solved only if all its check cases pass. The 60 observations per approach are repeated executions of the same 20 tasks, not 60 distinct banking specifications. No individual check cases are reproduced here, and the reported agent design uses only development evidence for learning and candidate selection.

## 5. Experimental results

### 5.1 Before-versus-after comparison

| Experiment | One-shot solved | One-shot accuracy | V3 solved | V3 accuracy | Improvement (percentage points) | V3 logical LLM calls |
|---|---:|---:|---:|---:|---:|---:|
| Run 1 | 14/20 | 70% | 19/20 | 95% | +25 | 144 |
| Run 2 | 12/20 | 60% | 15/20 | 75% | +15 | 129 |
| Run 3 | 12/20 | 60% | 18/20 | 90% | +30 | 140 |
| **Mean** | **12.67/20** | **63.33%** | **17.33/20** | **86.67%** | **+23.33** | **137.67** |
| Total | 38/60 | 63.33% | 52/60 | 86.67% | +23.33 | 413 |

```text
Check accuracy (each # represents 5 percentage points)
Run 1 One-shot  ##############       70%
      V3        ###################  95%
Run 2 One-shot  ############         60%
      V3        ###############      75%
Run 3 One-shot  ############         60%
      V3        ##################   90%
```

- Reflexion outperformed One-shot in 3/3 repetitions.
- The target of more than 17/20 was reached in 2/3 repetitions (Runs 1 and 3). The mean score was below 18/20.
- Failed task executions fell from 22 to 8, a reduction of `(22 - 8) / 22 = 63.64%`.
- V3 scores ranged from 75% to 95%, demonstrating variability despite the improved average.

### 5.2 Reliability versus inference usage

| Metric | One-shot | Reflexion V3 |
|---|---:|---:|
| Task executions | 60 | 60 |
| Successful task executions | 38 | 52 |
| Failed task executions | 22 | 8 |
| Logical LLM calls | 60 (assumed) | 413 (recorded) |
| Average calls per task | 1 (assumed) | 6.88 |
| Best check accuracy | 70% | 95% |

V3 used approximately 6.88 times the baseline's assumed logical call count. Token usage, actual API charges, provider-level retries and latency were not measured in the supplied results. Call counts are a proxy for inference workload, not monetary cost.

### 5.3 V3 Run 1 development diagnostics

| Metric | Observed value |
|---|---:|
| Official visible tasks solved | 19/20 |
| Official visible cases passed | 59/60 |
| Schema-valid proposed tests | 104 |
| Accepted tests | 70 (67.31% of proposed) |
| Proposed but not accepted | 34 |
| Accepted tests passed by selected candidates | 43/70 (61.43%) |
| Code generations | 63 |
| Reflection lessons | 43 |
| Logical LLM calls | 144 |
| Tasks stopped after passing visible and self-tests | 5 |
| Tasks stopped after passing visible tests with no usable self-tests | 2 |
| Tasks stopped at maximum attempts | 13 |

These diagnostics describe Run 1 only. They are not totals across all three runs. Proposed counts refer to the trace's `proposed_tests` list after initial schema checks, so malformed raw proposals are not necessarily represented in the denominator.

### 5.4 Check results by task across repetitions

| Task | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| RS-01 | 5/5 | 5/5 | 5/5 |
| RS-02 | 4/4 | 4/4 | 4/4 |
| RS-03 | 4/4 | 4/4 | 4/4 |
| RS-04 | 3/3 | 3/3 | 3/3 |
| RS-05 | 3/3 | 3/3 | 3/3 |
| RS-06 | 4/4 | 4/4 | 4/4 |
| RS-07 | 4/4 | 4/4 | 4/4 |
| RS-08 | 4/4 | 4/4 | 4/4 |
| RS-09 | 2/3 (fail) | 2/3 (fail) | 2/3 (fail) |
| RS-10 | 3/3 | 0/3 (fail) | 3/3 |
| RS-11 | 3/3 | 2/3 (fail) | 3/3 |
| RS-12 | 4/4 | 4/4 | 4/4 |
| RS-13 | 3/3 | 3/3 | 3/3 |
| RS-14 | 3/3 | 3/3 | 3/3 |
| RS-15 | 3/3 | 1/3 (fail) | 3/3 |
| RS-16 | 3/3 | 2/3 (fail) | 3/3 |
| RS-17 | 3/3 | 3/3 | 2/3 (fail) |
| RS-18 | 4/4 | 4/4 | 4/4 |
| RS-19 | 3/3 | 3/3 | 3/3 |
| RS-20 | 3/3 | 3/3 | 3/3 |
| **Solved** | **19/20** | **15/20** | **18/20** |

Fourteen distinct tasks passed in all three repetitions; five passed in two of three; RS-09 failed in all three.

## 6. Five reflection lessons associated with successful repairs

The following examples are extracted from the supplied repair log. The transitions describe adjacent attempts and the final check score describes the selected candidate, not an independent check of every intermediate attempt. Lesson text is summarized, rather than endorsing every code suggestion the model produced. These observations establish a temporal association, not proof that the lesson alone caused the repair.

| Task / run | Attempt transition | Visible before → after | Self before → after | Final check |
|---|---|---|---|---|
| RS-10 / 3 | 1 → 2 | 0 passed, total unavailable → 3/3 | 0/2 → 2/2 | 3/3 |
| RS-11 / 3 | 2 → 3 | 0/3 → 3/3 | 0/3 → 2/3 | 3/3 |
| RS-13 / 3 | 1 → 2 | 2/3 → 3/3 | 0/0 → 0/0 | 3/3 |
| RS-16 / 3 | 3 → 4 | 0/3 → 3/3 | 4/5 → 4/5 | 3/3 |
| RS-18 / 2 | 3 → 4 | 2/3 → 3/3 | 5/5 → 5/5 | 4/4 |

### Lesson 1 — RS-10: Dependency portability (Run 3)

- **Failure:** A `ModuleNotFoundError` for `pytz` prevented the ATM withdrawal implementation from executing. Third-party dependencies are also contrary to the standard-library-only constraint.
- **Lesson:** Prefer supported standard-library facilities rather than unavailable external dependencies.
- **Repair direction:** Remove the `pytz` dependency while retaining correct timezone and withdrawal-limit handling. Python's `zoneinfo` is a standard-library option, subject to availability of timezone data in the runtime. An input datetime's `dst()` value alone does not determine New York daylight-saving status; the lesson's illustrative fixed-offset code should not be treated as a proven solution.
- **Observed outcome:** The next attempt passed all three visible and both accepted self-tests; the selected candidate passed 3/3 check cases.

### Lesson 2 — RS-11: Compatible time types (Run 3)

- **Failure:** The wire value-date implementation compared a `datetime.time` value with a `datetime.datetime`, producing a `TypeError`.
- **Lesson:** Compare like types in time-sensitive business logic.
- **Repair direction:** Compare the local time and cutoff using compatible `time` objects, preserving the specification's date, timezone and holiday rules.
- **Observed outcome:** Visible tests improved from 0/3 to 3/3 and self-tests from 0/3 to 2/3; the final candidate passed 3/3 check cases. One accepted self-test still failed in the recorded transition.

### Lesson 3 — RS-13: Decimal rounding API (Run 3)

- **Failure:** The round-up savings code invoked a nonexistent `Decimal.ceil()` method, raising `AttributeError`.
- **Lesson:** Verify available standard-library methods and apply rounding to the appropriate signed or absolute value.
- **Repair direction:** For a positive debit magnitude, use `to_integral_value(rounding=ROUND_CEILING)` and calculate the positive difference between the rounded amount and the original magnitude, subject to the specification.
- **Observed outcome:** Visible tests improved from 2/3 to 3/3 and final check tests passed 3/3. No additional self-tests were available for this transition; the original Reflexion loop was still effective.

### Lesson 4 — RS-16: APR allocation and decimal precision (Run 3)

- **Failure:** According to the reflection, the minimum-payment portion was not consistently assigned to the lowest-APR balances first, and some Decimal outputs lacked required two-place formatting.
- **Lesson:** Implement prioritization rules explicitly and enforce required monetary precision.
- **Repair direction:** Sort balances by the required APR priority in the minimum-payment phase, and construct result values using the specified Decimal precision without disrupting other allocation rules.
- **Observed outcome:** Visible tests improved from 0/3 to 3/3. Self-tests remained 4/5, and the selected candidate passed 3/3 check cases.

### Lesson 5 — RS-18: INR currency formatting (Run 2)

- **Failure:** The reflection reported that INR formatting dropped the fractional part: `12,34,567 INR` rather than the expected `12,34,567.89 INR`.
- **Lesson:** Currency formatting must preserve both the specified digit grouping and fractional precision.
- **Repair direction:** Combine the grouped whole-number portion with the rounded fractional portion for currencies requiring decimals, while separately handling currencies requiring zero decimal places.
- **Observed outcome:** Visible tests improved from 2/3 to 3/3, all five accepted self-tests remained passing, and the selected candidate passed 4/4 check cases.

## 7. Three remaining failure examples

The best run had only one failed check task. Three genuine examples are therefore selected across the repetitions, rather than inventing additional failures in Run 1. Check scores are used only for outcome reporting; investigation of root causes relies on development evidence.

| Task / run | Check result | Development evidence | Interpretation |
|---|---:|---|---|
| RS-09 / 1 | 2/3 | No usable self-tests; first attempt passed 3/3 visible tests; stopped after two logical calls | Development tests did not expose a defect before stopping. The same check score occurred in all three repetitions. The exact business-rule defect is not established by the supplied summary. |
| RS-11 / 2 | 2/3 | Attempt 1 → 2 improved from a dependency-related load failure to 3/3 visible and 4/6 self-tests | Repairing executability does not guarantee correct cutoff/date logic on unseen inputs. The supplied transition does not establish which defect remained in the selected code. |
| RS-17 / 3 | 2/3 | Attempt 1 → 2 improved from 1/3 to 3/3 visible and 0/3 to 3/3 self-tests after a lesson about date arithmetic | Even a successful development-test transition does not guarantee correctness on check tests. The exact check-case defect remains unverified. |

RS-17's reflection recommended replacing `date.replace(day=...)` with `timedelta(days=...)` to avoid invalid calendar days. Its illustrative code also omitted a separately stated 120-day condition in the `not_received` branch. This is a risk visible in the lesson itself, not proof of the selected implementation's check failure. It illustrates why reflection output must be treated as fallible guidance.

Other unsuccessful V3 outcomes were RS-10, RS-15 and RS-16 in Run 2. RS-18 in Run 1 passed 4/4 check cases but only 2/3 visible and 4/6 accepted self-tests, demonstrating that the suites measure different coverage. No failing visible tests were removed on that basis.

## 8. Representative trace evidence

The following excerpts are reconstructed summaries of supplied console/trace-derived data, not full original JSON traces. The report should be submitted with the actual archived traces listed below.

### Trace A — successful self-test and visible-test repair (Run 3, RS-10)

```text
Attempt 1: visible 0 passed (total unavailable), self 0/2
Reflection: remove dependency on unavailable pytz; prefer built-in tools
Attempt 2: visible 3/3, self 2/2
Final selected candidate, external check: 3/3
```

Source: `runs/experiments/v3_repeats/run3/reflexion/traces/RS-10.json`

### Trace B — iterative formatting correction (Run 2, RS-18)

```text
Attempt 2: visible 1/3, self 4/5
Reflection: handle zero-decimal currencies without assuming a decimal part
Attempt 3: visible 2/3, self 5/5
Reflection: retain INR fractional digits after applying digit grouping
Attempt 4: visible 3/3, self 5/5
Final selected candidate, external check: 4/4
```

Source: `runs/experiments/v3_repeats/run2/reflexion/traces/RS-18.json`

### Trace C — visible-only fallback and unresolved failure (Run 1, RS-09)

```text
Proposed tests: 0; accepted tests: 0
Attempt 1: visible 3/3, self 0/0
Stop: all_visible_passed_no_self_tests
Logical LLM calls: 2
Final selected candidate, external check: 2/3
```

Source: `runs/experiments/v3_repeats/run1/reflexion/traces/RS-09.json`

Copy the original traces into `submission/traces/` with run-specific filenames. Do not edit the trace content. See the accompanying submission instructions for the copy commands.

## 9. Stretch goals

### Best-so-far candidate selection

Implemented in V1 and retained in V3. Candidate selection uses development-test evidence instead of automatically saving the last attempt. Earlier candidates can be retained when later repairs regress. Check scores are excluded from selection.

### Agent-generated tests and test trust decisions

Implemented in V3. The model generates structured cases before code generation; Python validates schema and specification references, and a separate model call reviews expected outcomes and rule support. The accepted test suite is reused across attempts for each task. A separate runner executes these cases without using Python `eval()` to interpret model-produced inputs.

Run 1 produced 104 schema-valid proposals and accepted 70. This records a meaningful acceptance/rejection mechanism, but it does not prove that rejected tests were incorrect or that accepted tests were all correct.

## 10. Limitations and future work

1. **Benchmark exposure:** Earlier aggregate scores informed architectural development. The repeated check suite is not a fresh holdout. A new unseen task set would strengthen generalization claims.
2. **Test-oracle reliability:** The model can generate an incorrect expected answer or approve a flawed test. Thirteen tasks reached the retry cap in Run 1; twelve of those passed all check cases. Further review of test validity is needed before attributing these retries to implementation defects.
3. **Incomplete self-test coverage:** RS-09 and RS-13 produced no usable self-tests in Run 1. Future work could introduce bounded test-generation retries and clearer schema errors across all tasks.
4. **Stochastic variation:** V3 scored 19, 15 and 18 out of 20; the threshold was not reached on every run. More repetitions and controlled ablations could isolate the contribution of self-tests from prompt changes and additional inference.
5. **Inference overhead:** V3 recorded 413 logical calls. Token counts, latency and dollar costs were not captured in the supplied results.
6. **Security:** The official runner uses a child process, isolated Python mode and timeout. These are not a complete security sandbox. Candidate code may access resources available to the OS user. A restricted container or VM without secrets, network access or hidden-test mounts would provide stronger isolation.
7. **Reproducibility:** The current model name was confirmed, but historical per-run configurations, dependency versions and file hashes have not been independently checked here. Preserve them with the archived runs when available.
8. **Reflection quality:** Some lessons contain code despite the instruction to produce guidance, and some suggested fixes are themselves incomplete or conflict with standard-library requirements. Treat these as hypotheses and validate by execution, not as authoritative banking logic.

## 11. Reproduction and repository artifacts

From the project root, using the existing virtual environment and configured API credentials:

```powershell
python -m unittest test_v3_logic -v
python starter/oneshot.py
python starter/reflexion_graph_v3.py
python harness/score.py runs/oneshot --suite visible
python harness/score.py runs/oneshot --suite check
python harness/score.py runs/reflexion_v3 --suite visible
python harness/score.py runs/reflexion_v3 --suite check
```

**Before rerunning**, archive any existing output directories so earlier results are not overwritten. Use a fresh directory for each repetition. The nine V3 unit tests passed during development before the final JSON/reference-catalog patches; rerun them on the frozen final version to record its current status.

Expected archived layout:

```text
runs/experiments/v3_repeats/
  run1/{oneshot,reflexion}/
  run2/{oneshot,reflexion}/
  run3/{oneshot,reflexion}/
  experiment_summary.csv
  repair_examples.csv
```

Each method directory should contain 20 generated modules and `score_check.json`. The Reflexion directories also contain the per-task `traces/` directory. Preserve the visible score files when available. The project README should document dependency setup and credential configuration. The project CLAUDE.md should prohibit accessing `eval/check/` during agent development and specify monetary-precision and standard-library constraints.

## 12. Conclusion

RuleSmith demonstrates a functioning Reflexion architecture and two stretch capabilities: best-candidate selection and specification-grounded self-generated testing with trust decisions. Across the three reported repetitions, V3 improved average check accuracy from 63.33% to 86.67%, reducing failed task executions from 22 to 8. It reached 95% in its best run and exceeded 17/20 in two of three runs.

The findings support the effectiveness of the combined architecture on this banking benchmark, while exposing trade-offs in inference usage, test-oracle reliability, security isolation and stochastic variation. Future work should prioritize stronger independent test validation, fresh held-out evaluation and efficiency measurements rather than optimizing against the existing check suite.

## Evidence and submission notes

This report is grounded in the assignment brief, supplied source-code excerpts, Run 1 trace summary, three-run aggregate results, and the uploaded PowerShell repair-example/check-score output. The full candidate modules, final trace JSON files, frozen source hashes and historical model configurations were not supplied for independent verification. The three trace excerpts above are summaries; attach the original files before submission. Complete the README, CLAUDE.md/Claude Code workflow, portfolio post, five-minute demo and Tracker links separately.
