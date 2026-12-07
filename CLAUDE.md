# CLAUDE.md — RuleSmith project instructions

## Purpose and scope

RuleSmith is an educational Python/LangGraph agent that implements banking business rules, runs development tests, reflects on failures and retries. One-shot is the baseline; `starter/reflexion_graph_v3.py` is the frozen final experiment implementation. The user is learning agent development and wants to implement the generate, evaluate and reflect nodes personally. Explain before editing; do not substitute a completed implementation for a requested learning exercise.

## Non-negotiable evaluation boundaries

- **Never read, list, search, open, import, summarize or execute `eval/check/` or `_private/` contents.** Do not use shell, file tools, Git history, other agents or connectors to circumvent this boundary. Do not inspect check score details to design fixes, tests, prompts or select candidates. Do not run check scoring yourself: the human evaluator runs it after candidate selection.
- Use only `tasks/index.json`, task `spec.md`, `tests_visible.py`, agent development code, mocked fixtures and development traces for implementation and diagnosis. Avoid broad repository searches that might include forbidden directories. Do not read historical check results when working on the agent.
- Never add check results to a prompt, reflection lesson, test validator, auto memory or candidate selection. Do not modify official visible tests, task specifications, the check suite or harness scoring semantics to improve scores.
- Do not hardcode visible example values or task-specific answers. Implement the general specified rules. Do not invent requirements. If a specification is ambiguous, ask or document uncertainty rather than guessing.
- Preserve the original benchmark outputs and three run archives. Do not overwrite any recorded candidate, trace, score or snapshot. Use a separate scratch workspace for practice and new experiments; confirm the destination before writing.

These are instructions, not a security boundary. Restrict tool access to sensitive directories in the development workspace and keep check/private data outside that workspace where feasible. Generated Python is untrusted: subprocess `-I` and timeouts are not a sandbox. Candidate execution should be isolated from API keys, sensitive files, check tests and network access. Never claim that these protections were historically enforced without evidence.

## Project map

| Path | Responsibility |
|---|---|
| `starter/oneshot.py` | One-shot baseline, shared model/API helper and code extraction |
| `starter/reflexion_graph_v3.py` | Graph, state, generation, evaluation, reflection, selection and traces |
| `starter/selftest_runner.py` | JSON/tagged-value validation and execution of accepted self-tests |
| `harness/runner.py` | Official test interface; agents use only `suite="visible"` |
| `harness/_child.py` | Existing child-process harness |
| `test_v3_logic.py` | Nine mocked/offline unit tests |
| `tasks/` | Public business specifications and visible tests |
| `runs/experiments/v3_repeats/` | Immutable historical experiment evidence; do not use for agent improvement |
| `submission/` | Report, configuration and evidence; reporting only, no agent feedback |

## Coding rules

- Candidate solutions must be Python 3.9-compatible and standard-library only. Preserve the required function signature and return type. The orchestration code uses OpenAI and LangGraph packages.
- Money is `Decimal`, not binary `float`. Build amounts from strings or existing Decimal values. Follow the specified rounding mode (e.g. `ROUND_HALF_UP` where explicitly required), scale, sign and zero behavior. Use `quantize` only according to the specification; equality alone does not enforce Decimal scale.
- Check inclusive/exclusive boundaries, zero and negative values, case handling, currency grouping, exact output formats, and exceptions where the specification requires them.
- Use `timedelta` for calendar-day addition. Keep date/time types compatible. Handle timezone and DST correctly; do not approximate New York time with a fixed offset. Standard-library `zoneinfo` requires usable timezone data on the host; verify availability and follow the task constraints rather than silently adding dependencies.
- Keep test cases declarative. Use JSON `true`, `false`, `null` and the existing tagged objects with exactly `$type` and `value` for supported Python-specific types. No generated executable test text. Use exact specification references, independently derive expected results, and reject ambiguous or unsupported cases. LLM judgments are not ground truth.
- Prefer small, clear functions and focused unit tests. Do not add dependencies or change prompts, model, budgets or selection rules in the frozen implementation without explicit approval for a separate experiment.

## Frozen V3 behavior

- `MODEL` defaults to `gpt-4o-mini` and is shared by both agents. `ask_llm` uses OpenAI Chat Completions; JSON mode is limited to the test generation/validation nodes.
- State starts fresh for each task. `lessons` and `attempts` use append reducers (`Annotated[list, operator.add]`). Retries include the previous candidate, development test report and all prior lessons.
- Graph: `generate_tests -> validate_tests -> generate -> evaluate`; evaluate routes to `reflect -> generate` or END. Validation makes no LLM call when there are no proposals. The accepted self-test set remains fixed throughout retries.
- Maximum six proposed cases, four candidate generations and nine logical LLM calls per task. Stop when development tests pass, maximum attempts are reached, or the remaining call budget cannot support another reflection and generation. Empty accepted suites fall back to visible-only evaluation and are labeled explicitly.
- Candidate priority: full visible pass, no visible load error, visible pass count, self-test pass count, then earlier attempt. Keep attempt numbers, test reports, lessons, validation decisions and selected attempt in the JSON trace. Never choose by check performance.

## Development commands

Run from the repository root with the existing virtual environment activated. Before running any command, ensure it does not overwrite historical outputs. The following test command mocks model requests; the OpenAI client still requires a key variable at import (a dummy value is sufficient for offline mocked tests only).

```powershell
python -m unittest test_v3_logic -v
```

For a human-provided candidate in a clean scratch workspace:

```powershell
python harness/runner.py RS-01 runs/reflexion_v3/RS-01.py --suite visible
python harness/score.py runs/reflexion_v3 --suite visible
```

The live generation commands below are documentation for the user. Ask before running them because they use paid API calls and overwrite fixed output paths. Never launch a full experiment autonomously.

```powershell
python starter/oneshot.py RS-01
python starter/reflexion_graph_v3.py RS-01
```

No secrets in prompts, source, logs, screenshots or auto memory. Do not read `.env`, dump environment variables or print API keys. Use existing session configuration without inspecting secret values. Never run destructive commands or publish artifacts without explicit authorization.

## Collaboration workflow

1. Enter Plan mode before each node exercise or requested code change. Read only the permitted files needed for the task.
2. Explain the goal, inputs, outputs, state changes, likely edge cases, and proposed minimal change. Wait for the user's approval before edits. For the three core nodes, guide the user to type the implementation themselves unless they request otherwise.
3. Work in a separate scratch file/branch without modifying frozen outputs. For practice, prefer mock LLM calls and synthetic inputs.
4. Review the diff, run relevant offline or visible tests with permission, and report exact outcomes including failures. Do not claim a test ran if it did not.
5. Save only general, non-sensitive development conventions in Claude Code auto memory. Distinguish that developer memory from RuleSmith's per-task reflection state. Never save check information, secrets or customer data. Inspect memory with the user and remove inappropriate entries through the supported interface.

## Definition of done

A development task is complete when the user can explain the change, relevant permitted tests have been run and accurately reported, and no frozen experiment artifacts or evaluation boundaries were changed. For documentation tasks, use the recorded results as evidence and disclose missing historical configuration, incomplete isolation and uncertainty. Do not claim Claude Code exercises were completed until the user actually performs them.
