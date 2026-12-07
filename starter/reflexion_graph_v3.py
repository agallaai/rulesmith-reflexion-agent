"""RuleSmith V3: generate/validate self-tests, generate/evaluate/reflect/retry.
Only specifications, official visible feedback and accepted self-tests enter prompts.
"""
import json
import operator
import sys
from pathlib import Path
from typing import Annotated, TypedDict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness.runner import TASKS, run_tests
from langgraph.graph import StateGraph, END
from starter.oneshot import MODEL, ask_llm, extract_code
from starter.selftest_runner import MAX_CASES, parse_json, validate_case, run_self_tests

MAX_ATTEMPTS = 4
MAX_LLM_CALLS = 2 + 2 * MAX_ATTEMPTS - 1

SCHEMA = '''Return a JSON object {"tests": [case, ...]} with at most six cases.
Each case is {"id":"unique-id", "args":[...], "kwargs":{}, "expected":..., "rule_quote":"exact substring of specification", "reason":"derive expected result from rule"}.
For an explicitly required exception, replace expected with "raises":"ValueError" (or the required supported exception).
Use normal JSON for strings, integers, booleans, null, lists and string-key dictionaries.
For Python-specific values, use {"$type":"Decimal","value":"3.00"}, {"$type":"date","value":"2026-01-02"}, {"$type":"datetime","value":"2026-01-02T10:00:00-05:00"}, {"$type":"time","value":"10:00:00"}, {"$type":"timedelta","value":60} (seconds), {"$type":"tuple","value":[...]}, {"$type":"set","value":[...]}, or {"$type":"dict","value":[[key,value],...]} for non-string keys.
For Decimal return values add "decimal_places":2 only when the spec explicitly requires exactly two places (or other specified scale).
Do not use executable code, named time zones that cannot be represented faithfully, approximate numeric expectations, or unsupported value types. Omit such cases rather than guessing.Return strictly valid JSON.
All values must be concrete JSON values.
Never include literal ellipses or placeholder values.
Use true, false and null instead of True, False and None.
Use tagged JSON objects instead of Python expressions.'''


class State(TypedDict):
    task_id: str
    spec: str
    code: str
    test_report: dict
    lessons: Annotated[list, operator.add]
    attempts: Annotated[list, operator.add]
    llm_calls: int
    proposed_tests: list
    accepted_tests: list
    test_decisions: list

def specification_catalog(spec: str) -> dict:
    return {
        f"L{i}": line.strip()
        for i, line in enumerate(spec.splitlines(), 1)
        if line.strip()
    }


def resolve_rule_quote(quote, spec: str):
    if not isinstance(quote, str):
        return quote

    catalog = specification_catalog(spec)

    # Convert a line reference into the exact original text.
    # Also support existing verbatim quotes.
    return catalog.get(quote, quote)


def generate_tests(state: State) -> dict:

    catalog = specification_catalog(state["spec"])

    prompt = f"""
You are a senior banking software test engineer.

Design additional unit tests for the specified banking
function independently of any candidate implementation.

Use ONLY the supplied business specification.

TEST DESIGN REQUIREMENTS:

1. Generate at most six distinct test cases.
2. Focus on explicit business rules and edge cases.
3. Do not duplicate the public examples.
4. Calculate expected results carefully.
5. Verify that expected results match your reasoning.
6. Do not invent business requirements.
7. Do not use hidden check tests.
8. Omit ambiguous cases.

{SCHEMA}

SPECIFICATION:
{state["spec"]}

SPECIFICATION REFERENCE CATALOG:
{json.dumps(catalog, indent=2, ensure_ascii=False)}

IMPORTANT RULE REFERENCE INSTRUCTIONS:

For the rule_quote field, return ONLY the relevant
line reference ID from the catalog, such as L13.

Do not copy or paraphrase the business rule.
Do not invent reference IDs.

These reference instructions override the earlier
instruction to return a verbatim quote.

Return a valid JSON object containing the tests array.
Use concrete values, not placeholders.

Before returning, verify each expected value
against its calculation.
"""

    raw = ask_llm(prompt, json_mode=True)

    print("\n========== GENERATED TESTS ==========")
    print(raw)
    print("=====================================\n")

    proposed, decisions = [], []

    try:
        parsed = parse_json(raw)

        cases = (
            parsed.get("tests")
            if isinstance(parsed, dict)
            else None
        )

        if not isinstance(cases, list):
            raise ValueError("Expected a tests array")

        seen = set()

        for case in cases[:MAX_CASES]:

            try:
                # Resolve line reference into exact text.
                if isinstance(case, dict):
                    case = dict(case)

                    case["rule_quote"] = resolve_rule_quote(
                        case.get("rule_quote"),
                        state["spec"]
                    )

                # Preserve the original schema validation.
                validate_case(case, state["spec"])

                if case["id"] in seen:
                    raise ValueError("Duplicate test id")

                seen.add(case["id"])
                proposed.append(case)

            except (
                ValueError,
                TypeError,
                ArithmeticError,
                RecursionError
            ) as e:

                decisions.append({
                    "id": (
                        case.get("id")
                        if isinstance(case, dict)
                        else None
                    ),
                    "accepted": False,
                    "reason": str(e),
                    "stage": "schema"
                })

    except (
        ValueError,
        TypeError,
        RecursionError
    ) as e:

        decisions.append({
            "id": None,
            "accepted": False,
            "reason": str(e),
            "stage": "generation"
        })

    if decisions:
        print("\n========== REJECTED TESTS ==========")
        print(json.dumps(decisions, indent=2))
        print("====================================\n")

    print(
        f"GENERATE_TESTS | {state['task_id']} "
        f"proposed={len(proposed)}",
        flush=True
    )

    return {
        "proposed_tests": proposed,
        "test_decisions": decisions,
        "llm_calls": state["llm_calls"] + 1
    }



def validate_tests(state: State) -> dict:
    if not state["proposed_tests"]:
        return {"accepted_tests": []}
    prompt = f'''Independently verify proposed tests against the business specification. You have no candidate code. Recompute the expected result from the spec; the proposed reasoning is not authoritative. Reject duplicates of public examples, ambiguous assumptions, incorrect types or values, unsupported exception or Decimal scale assertions, and any expectation you cannot establish with confidence. Do not modify cases. Quote the exact supporting specification text and explain the independent derivation for each decision.
Return JSON only: {{"decisions":[{{"id":"test-id","accept":true,"rule_quote":"verbatim supporting substring","reason":"independent derivation"}}]}}. Use false for rejection and explain why. Include exactly one decision per test.
Tagged values denote Python types: Decimal strings, ISO date/datetime/time strings, timedelta seconds, tuple/set lists, and dict key/value pairs.
SPECIFICATION:\n{state['spec']}
PROPOSED TESTS:\n{json.dumps(state['proposed_tests'], ensure_ascii=False, indent=2)}
Return the decisions object, not a tests object.'''
    catalog = specification_catalog(state["spec"])

    prompt += (
        "\n\nSPECIFICATION REFERENCE CATALOG:\n"
        + json.dumps(
            catalog,
            indent=2,
            ensure_ascii=False
        )
        + "\nFor rule_quote, return only the relevant "
          "line reference ID from the catalog. "
          "Do not paraphrase the rule. "
          "This overrides the earlier quote instruction. "
          "Independently recalculate every expected result "
          "and reject incorrect or ambiguous expectations."
    )

    raw = ask_llm(prompt, json_mode=True)
    print("\n========== VALIDATION RESPONSE ==========")
    print(raw)
    print("=========================================\n")
    accepted, decisions = [], list(state["test_decisions"])
    try:
        parsed = parse_json(raw)
        rows = parsed.get("decisions") if isinstance(parsed, dict) else None
        if not isinstance(rows, list):
            raise ValueError("Expected decisions array")
    except (ValueError, TypeError, RecursionError) as e:
        rows = []
        decisions.append({"id": None, "accepted": False, "stage": "validation", "reason": str(e)})
    for case in state["proposed_tests"]:
        matches = [r for r in rows if isinstance(r, dict) and r.get("id") == case["id"]]
        row = matches[0] if len(matches) == 1 else {}
        quote = resolve_rule_quote(
            row.get("rule_quote"),
            state["spec"]
)

        reason = row.get("reason")
        ok = (row.get("accept") is True and isinstance(quote, str) and bool(quote.strip()) and quote in state["spec"] and isinstance(reason, str) and bool(reason.strip()))
        decisions.append({"id": case["id"], "accepted": ok, "stage": "validation", "rule_quote": quote, "reason": reason if isinstance(reason, str) and reason.strip() else "Missing or ambiguous validation decision"})
        if ok:
            accepted.append(case)
    print(f"VALIDATE_TESTS | accepted={len(accepted)}/{len(state['proposed_tests'])}", flush=True)
    return {"accepted_tests": accepted, "test_decisions": decisions, "llm_calls": state["llm_calls"] + 1}


def generate(state: State) -> dict:
    # Same first generation prompt as original V1; verify baseline independently.
    prompt = ("Implement this function in Python 3.9 using only the standard library. "
              "Return one python code block with the full module, imports included.\n\n" + state["spec"])
    if state["lessons"]:
        lessons = "\n".join(f"{i}. {lesson}" for i, lesson in enumerate(state["lessons"], 1))
        prompt += ("\n\nPrevious implementation:\n" + state["code"]
                   + "\n\nActual test feedback (visible and specification-derived self-tests only):\n" + json.dumps(state["test_report"], indent=2)
                   + "\n\nAll previous lessons:\n" + lessons
                   + "\n\nRepair the underlying business rules, preserve passing behavior, and use only Python 3.9 standard library. "
                     "Review edge cases specified by the business rules. Self-tests are fallible; the specification is authoritative. "
                     "Do not hardcode test cases or invent requirements. Return the complete Python module in one code block.")
    print(f"GENERATE | {state['task_id']} attempt {len(state['attempts'])+1}; lessons={len(state['lessons'])}", flush=True)
    return {"code": extract_code(ask_llm(prompt)), "llm_calls": state["llm_calls"] + 1}


def visible_passed(report: dict) -> bool:
    total = report.get("total")
    return bool(total and not report.get("error") and report.get("passed") == total and report.get("all_passed", True))


def both_passed(report):
    # Empty accepted suite falls back to visible tests; trace explicitly records it.
    return visible_passed(report["visible"]) and report["self"]["all_passed"] and not report["self"].get("error")


def evaluate(state: State) -> dict:
    visible = run_tests(state["task_id"], state["code"], suite="visible")
    extra = run_self_tests(state["task_id"], TASKS[state["task_id"]]["func"], state["code"], state["accepted_tests"])
    report = {"visible": visible, "self": extra}
    attempt = {"n": len(state["attempts"])+1, "code": state["code"], "passed": visible.get("passed", 0), "total": visible.get("total"), "all_passed": visible_passed(visible), "error": visible.get("error"), "failures": visible.get("failures", []), "self_passed": extra["passed"], "self_total": extra["total"], "both_passed": both_passed(report), "test_report": report}
    print(f"EVALUATE | visible {attempt['passed']}/{attempt['total']}; self {extra['passed']}/{extra['total']} ({extra['status']})", flush=True)
    return {"test_report": report, "attempts": [attempt]}


def reflect(state: State) -> dict:
    prompt = f'''Review the failed implementation using ONLY the business specification and supplied visible and specification-derived self-test feedback.
SPECIFICATION:\n{state['spec']}
CODE:\n{state['code']}
TEST FEEDBACK:\n{json.dumps(state['test_report'], indent=2)}
PREVIOUS LESSONS:\n{json.dumps(state['lessons'], indent=2)}
Identify the violated rule, expected versus actual behavior, root cause, and concrete correction. Explain why earlier lessons did not resolve it when applicable. Preserve correct behavior. If a self-test contradicts the spec, flag uncertainty; never change correct code merely to satisfy it. No invented requirements, hidden tests, hardcoding, or replacement code. Return a concise reusable lesson.'''
    lesson = ask_llm(prompt).strip()
    print(f"REFLECT | {lesson}", flush=True)
    return {"lessons": [lesson], "llm_calls": state["llm_calls"] + 1}


def stop_reason(state: State) -> str:
    if both_passed(state["test_report"]):
        return "all_visible_and_self_passed" if state["accepted_tests"] else "all_visible_passed_no_self_tests"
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
    for name, node in [("generate_tests", generate_tests), ("validate_tests", validate_tests), ("generate", generate), ("evaluate", evaluate), ("reflect", reflect)]:
        graph.add_node(name, node)
    graph.set_entry_point("generate_tests")
    graph.add_edge("generate_tests", "validate_tests")
    graph.add_edge("validate_tests", "generate")
    graph.add_edge("generate", "evaluate")
    graph.add_conditional_edges("evaluate", should_continue, {"done": END, "reflect": "reflect"})
    graph.add_edge("reflect", "generate")
    return graph.compile()


def best_attempt(attempts):
    # Official visible results take precedence over fallible self-tests.
    return max(attempts, key=lambda a: (a["all_passed"], not bool(a["error"]), a["passed"], a["self_passed"], -a["n"]))


def solve(task_id):
    spec = (ROOT / "tasks" / TASKS[task_id]["folder"] / "spec.md").read_text(encoding="utf-8")
    initial = {"task_id": task_id, "spec": spec, "code": "", "test_report": {}, "lessons": [], "attempts": [], "llm_calls": 0, "proposed_tests": [], "accepted_tests": [], "test_decisions": []}
    return build_graph().invoke(initial, config={"recursion_limit": 3 * MAX_ATTEMPTS + 8})


def make_trace(final):
    records = [dict(a, reflection=final["lessons"][i] if i < len(final["lessons"]) else None) for i, a in enumerate(final["attempts"])]
    selected = best_attempt(records)
    return {"task_id": final["task_id"], "model": MODEL, "llm_calls": final["llm_calls"], "max_attempts": MAX_ATTEMPTS, "max_llm_calls": MAX_LLM_CALLS, "stop_reason": stop_reason(final), "lessons": final["lessons"], "attempts": records, "selected_attempt": selected["n"], "all_visible_passed": selected["all_passed"], "all_self_passed": selected["test_report"]["self"]["all_passed"] if final["accepted_tests"] else None, "proposed_tests": final["proposed_tests"], "accepted_tests": final["accepted_tests"], "test_decisions": final["test_decisions"], "self_test_status": selected["test_report"]["self"]["status"]}


def main():
    ids = sys.argv[1:] or sorted(TASKS)
    if any(tid not in TASKS for tid in ids):
        raise SystemExit("Unknown task ID; valid IDs: " + ", ".join(sorted(TASKS)))
    out = ROOT / "runs" / "reflexion_v3"
    traces = out / "traces"
    traces.mkdir(parents=True, exist_ok=True)
    print(f"OUTPUT DIRECTORY | {out}", flush=True)
    for tid in ids:
        final = solve(tid)
        trace = make_trace(final)
        selected = best_attempt(trace["attempts"])
        (out / f"{tid}.py").write_text(selected["code"], encoding="utf-8")
        (traces / f"{tid}.json").write_text(json.dumps(trace, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"SUMMARY | {tid}: attempts={len(trace['attempts'])}, calls={trace['llm_calls']}, selected={selected['n']}, visible={selected['passed']}/{selected['total']}, self={selected['self_passed']}/{selected['self_total']}", flush=True)


if __name__ == "__main__":
    main()
