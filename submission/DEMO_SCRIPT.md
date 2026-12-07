# RuleSmith — Five-minute demonstration

## Setup (before recording)

- Open the project root in VS Code and activate the existing virtual environment.
- Copy `demo_replay.py` to the project root (not `submission/`). It reads the original evidence under `submission/`.
- Open `README.md`, `starter/oneshot.py`, `starter/reflexion_graph_v3.py`, and `submission/REPORT.md`. Open the report preview and check that its Mermaid diagram renders. If it does not, use `architecture.svg` in a browser.
- Rehearse the three commands below. They read archived traces and scores; they do not call any model, run candidate code, or score hidden cases. Label the demonstration as a replay, not live inference.
- Hide credentials, private test files, notifications and personal paths. Use a readable font and record your screen and microphone. The narration is approximately five minutes including pauses and screen changes; rehearse to fit the limit.

## 0:00–0:30 — Introduction
**Screen:** README project title.

**Narration:**

Hello everyone. Today I am presenting RuleSmith, an agentic AI project that generates Python implementations of banking business rules. Financial software needs precise calculations, correct date handling and consistent behavior at edge cases. A language model can produce convincing code that still contains bugs. My goal was to investigate whether an agent that tests its work, reflects on failures and retries can produce more reliable implementations. I used Python, LangGraph and GPT-4o-mini.

## 0:30–1:00 — One-shot baseline
**Screen:** `starter/oneshot.py`, then the results table in the report.

**Narration:**

I started with a one-shot baseline. For each of twenty banking specifications, the model generates a Python module once. The baseline has no feedback loop and does not repair its own errors. Across three experiments it solved thirty-eight out of sixty task executions, an average accuracy of sixty-three point three three percent. This gave me a reference point for measuring the iterative agent using the same model configuration and benchmark tasks.

## 1:00–2:00 — Architecture
**Screen:** Report's architecture diagram (or supplied SVG); optionally show `build_graph()` in `starter/reflexion_graph_v3.py`.

**Narration:**

Here is the final architecture, Reflexion Version Three. The first node generates additional tests from the business specification in structured JSON. The validation node checks their schema and uses the model to review whether expected results are supported by the specification. Numbered rule references help preserve the exact source text.

The generate node creates a candidate Python module. The evaluate node executes official visible tests and accepted self-tests. If the implementation fails, the reflect node analyzes the feedback and writes a reusable lesson. LangGraph state preserves the attempt history and appends each lesson, so the next generation receives earlier lessons as well as the specification.

The conditional router stops when tests pass or the budget is exhausted. Each task allows up to four generations and nine logical model calls. If no self-tests are accepted, visible testing is used. The best candidate is selected using development results, prioritizing visible tests. The check suite is evaluated separately after generation; its case details are not part of the learning loop.

## 2:00–3:30 — Actual failure-to-success example
**Screen:** Terminal. Run:

```powershell
python demo_replay.py repair
```

**Narration:**

Now I will replay a real execution from my third experiment. This is archived evidence, not a new model request. The task is RS-10, which determines whether an ATM withdrawal is allowed under the banking rules.

The first candidate imported a third-party timezone library called pytz. The dependency was unavailable, so the module could not load. No visible tests passed, and both accepted self-tests failed. The agent did not install another library or change the tests. Instead, it generated a reflection lesson recommending supported standard-library facilities rather than unavailable dependencies.

The next generation incorporated the lesson and produced a revised implementation. This second attempt passed all three visible tests and both accepted self-tests. The agent selected attempt two and stopped after five logical model calls. The separately executed check suite also passed all three cases.

This illustrates the main difference between one-shot generation and Reflexion: failure becomes feedback for another attempt. The original trace includes the generated code, test reports, corrective lesson and selected attempt. These recorded results do not prove that the implementation handles every possible timezone or daylight-saving scenario, but they show an actual repair on the supplied benchmark.

**Screen cue:** Scroll to attempt one, point at the error; pause at the lesson; then show attempt two and the final check result. If desired, open the original JSON trace and search for `ModuleNotFoundError` and `selected_attempt`.

## 3:30–4:30 — Results and trade-off
**Screen:** Terminal, then report table. Run:

```powershell
python demo_replay.py results
```

**Narration:**

I repeated the experiment three times and retained every result. In run one, the baseline scored fourteen out of twenty and Reflexion scored nineteen. In run two, the scores were twelve and fifteen. In run three, they were twelve and eighteen.

Average check accuracy improved from sixty-three point three three percent to eighty-six point six seven percent, a gain of twenty-three point three three percentage points. Failed task executions dropped from twenty-two to eight. Reflexion outperformed the baseline in every run and exceeded the assignment target in two runs. Its best score was ninety-five percent, not its average.

This gain required more inference: four hundred thirteen logical model calls across sixty V3 task executions, or about six point eight eight calls per task, compared with one per task for the baseline. This is a trade-off between reliability and inference usage, not a measured dollar-cost comparison.

## 4:30–5:00 — Limitations and conclusion
**Screen:** Report limitations, or optionally run `python demo_replay.py limitations`.

**Narration:**

The system still has limitations. RS-09 failed a check case in every run. In run one, malformed tagged test values led to rejection of all six generated cases. LLM-generated tests and their validation can also be incorrect. The results are from repeated runs of the same benchmark, not an untouched dataset. RuleSmith demonstrates how execution feedback, memory and controlled retries can improve code generation, while highlighting the need for trustworthy tests and independent evaluation. Thank you.

## Recording checklist

- Graph and each node explained.
- Real failed attempt, lesson, improved attempt and external check score displayed.
- All three runs and average results shown, with no cherry-picking.
- Replay explicitly identified as archived evidence.
- Limits and inference trade-off included.
- Microphone and screen readability checked; duration approximately five minutes.
- Video link tested; paste it in the assignment Tracker alongside repository, report and portfolio links.

## Evidence notes

This script is based on the reviewed submission ZIP: `submission/traces/run3_RS-10.json`, `submission/traces/run1_RS-09.json`, and the six archived check-score JSON files. The reported call total of 413 comes from the experiment summary. It is not a recording and does not establish that historical dependency settings were identical. The assignment's Claude Code exercises are separate and must not be marked complete unless actually performed.
