"""RuleSmith: generate, evaluate, reflect, retry; visible tests only."""
import json
import operator
import os
import sys
from pathlib import Path
from typing import Annotated, TypedDict
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness.runner import TASKS, run_tests
from langgraph.graph import StateGraph, END
from starter.oneshot import MODEL, ask_llm, extract_code

# Three repair opportunities; at most 4 generations and 3 reflections.
MAX_ATTEMPTS = 4
MAX_LLM_CALLS = (2 * MAX_ATTEMPTS) - 1


class State(TypedDict):
    task_id: str
    spec: str
    code: str
    test_report: dict
    lessons: Annotated[list, operator.add]
    attempts: Annotated[list, operator.add]
    llm_calls: int


def generate(state: State) -> dict:

    # Keep the first generation identical to One-shot.
    prompt = (
        "Implement this function in Python 3.9 "
        "using only the standard library. "
        "Return one python code block with the full "
        "module, imports included.\n\n"
        + state["spec"]
    )

    if state["lessons"]:

        lessons = "\n".join(
            f"{i}. {lesson}"
            for i, lesson in enumerate(
                state["lessons"], 1
            )
        )

        feedback = json.dumps(
            state["test_report"],
            indent=2
        )

        prompt += f"""

PREVIOUS IMPLEMENTATION:
{state['code']}

ACTUAL VISIBLE-TEST FEEDBACK:
{feedback}

LESSONS FROM ALL PREVIOUS ATTEMPTS:
{lessons}

REPAIR INSTRUCTIONS:

- Correct the root cause of the reported failures.
- Apply all relevant reflection lessons.
- Preserve behavior that already passes tests.
- Review every requirement in the specification.
- Check applicable boundary and edge cases.
- Use Decimal for monetary calculations where required.
- Use only Python 3.9 standard-library modules.
- Verify imports and Python syntax.
- Do not hardcode test inputs or expected outputs.
- Do not introduce requirements absent from the spec.

Return the complete corrected Python module
in one Python code block.
"""

    print(
        f"GENERATE | {state['task_id']} "
        f"attempt {len(state['attempts']) + 1}; "
        f"lessons={len(state['lessons'])}",
        flush=True
    )

    code = extract_code(ask_llm(prompt))

    return {
        "code": code,
        "llm_calls": state["llm_calls"] + 1
    }



def visible_passed(report: dict) -> bool:
    total = report.get("total")
    return bool(total and not report.get("error") and report.get("passed") == total
                and report.get("all_passed", True))


def evaluate(state: State) -> dict:
    report = run_tests(state["task_id"], state["code"], suite="visible")
    attempt = {"n": len(state["attempts"]) + 1, "code": state["code"],
               "passed": report.get("passed", 0), "total": report.get("total"),
               "all_passed": visible_passed(report), "failures": report.get("failures", []),
               "error": report.get("error"), "test_report": report}
    print(f"EVALUATE | visible {attempt['passed']}/{attempt['total']}; error={bool(attempt['error'])}", flush=True)
    return {"test_report": report, "attempts": [attempt]}


def reflect(state: State) -> dict:

    previous_lessons = "\n".join(
        f"{i}. {lesson}"
        for i, lesson in enumerate(state["lessons"], 1)
    )

    prompt = f"""
You are a senior Python engineer reviewing a failed
banking business-rule implementation.

BUSINESS SPECIFICATION:
{state['spec']}

CURRENT IMPLEMENTATION:
{state['code']}

ACTUAL VISIBLE-TEST FEEDBACK:
{json.dumps(state['test_report'], indent=2)}

PREVIOUS REFLECTION LESSONS:
{previous_lessons or "None"}

Analyze the failure carefully.

1. Identify the exact business requirement violated.
2. Identify the expected and actual behavior,
   if available in the test report.
3. Identify the root cause in the implementation.
4. Describe the specific correction needed.
5. Explain any relevant boundary conditions.
6. Identify why previous lessons did not resolve
   the current failure, if applicable.
7. Preserve behavior that already passes the tests.

Check relevant requirements involving:
- Decimal arithmetic and rounding
- Inclusive and exclusive boundaries
- Date and time calculations
- Business days and holidays
- Input validation
- Python 3.9 standard-library compatibility

Only discuss requirements supported by the
business specification.

Do not invent requirements.
Do not hardcode test cases.
Do not assume missing expected results.
Do not access hidden check tests.
Do not write replacement code.

Return a concise, actionable reflection lesson.
"""

    print(
        "REFLECT | Analyzing failures",
        flush=True
    )

    lesson = ask_llm(prompt).strip()

    print(
        f"LESSON | {lesson}",
        flush=True
    )

    return {
        "lessons": [lesson],
        "llm_calls": state["llm_calls"] + 1
    }



def stop_reason(state: State) -> str:
    if visible_passed(state["test_report"]):
        return "all_visible_passed"
    if len(state["attempts"]) >= MAX_ATTEMPTS:
        return "max_attempts"
    if state["llm_calls"] + 2 > MAX_LLM_CALLS:
        return "llm_budget"
    return ""


def should_continue(state: State) -> str:
    reason = stop_reason(state)
    print(f"STOP | {reason}" if reason else "ROUTE | reflect", flush=True)
    return "done" if reason else "reflect"


def build_graph():
    graph = StateGraph(State)
    graph.add_node("generate", generate)
    graph.add_node("evaluate", evaluate)
    graph.add_node("reflect", reflect)
    graph.set_entry_point("generate")
    graph.add_edge("generate", "evaluate")
    graph.add_conditional_edges("evaluate", should_continue, {"done": END, "reflect": "reflect"})
    graph.add_edge("reflect", "generate")
    return graph.compile()


def best_attempt(attempts: list) -> dict:
    # Prefer passing suites, then non-error executions, then visible tests passed.
    # On a tie, preserve the earlier candidate; check results are never used.
    return max(attempts, key=lambda a: (a["all_passed"], not bool(a["error"]), a["passed"], -a["n"]))


def solve(task_id: str) -> dict:
    spec = (ROOT / "tasks" / TASKS[task_id]["folder"] / "spec.md").read_text(encoding="utf-8")
    initial = {"task_id": task_id, "spec": spec, "code": "", "test_report": {},
               "lessons": [], "attempts": [], "llm_calls": 0}
    return build_graph().invoke(initial, config={"recursion_limit": 3 * MAX_ATTEMPTS + 5})


def make_trace(final: State) -> dict:
    records = []
    for i, attempt in enumerate(final["attempts"]):
        records.append(dict(attempt, reflection=final["lessons"][i] if i < len(final["lessons"]) else None))
    selected = best_attempt(records)
    return {"task_id": final["task_id"], "model": MODEL, "llm_calls": final["llm_calls"],
            "max_attempts": MAX_ATTEMPTS, "max_llm_calls": MAX_LLM_CALLS,
            "stop_reason": stop_reason(final), "lessons": final["lessons"], "attempts": records,
            "selected_attempt": selected["n"], "all_visible_passed": selected["all_passed"],
            "timestamp": datetime.now(timezone.utc).isoformat(),"generation_calls": len(final["attempts"]),
            "reflection_calls": len(final["lessons"]),"evaluation_suite": "visible"}


def main():
    ids = sys.argv[1:] or sorted(TASKS)
    if any(tid not in TASKS for tid in ids):
        raise SystemExit("Unknown task ID; valid IDs: " + ", ".join(sorted(TASKS)))
    #out = ROOT / "runs" / "reflexion"
    out = Path(
        os.environ.get(
            "RULESMITH_OUTPUT_DIR",
             str(ROOT / "runs" / "reflexion_v2")
        )
    ).resolve()
    traces = out / "traces"
    traces.mkdir(parents=True, exist_ok=True)
    for tid in ids:
        final = solve(tid)
        trace = make_trace(final)
        selected = best_attempt(trace["attempts"])
        (out / f"{tid}.py").write_text(selected["code"], encoding="utf-8")
        (traces / f"{tid}.json").write_text(json.dumps(trace, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"SUMMARY | {tid}: attempts={len(trace['attempts'])}, calls={trace['llm_calls']}, "
              f"selected={selected['n']}, visible={selected['passed']}/{selected['total']}", flush=True)


if __name__ == "__main__":
    main()
