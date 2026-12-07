"""Structured, specification-derived self-tests. Never loads official test suites.
Subprocess isolation + timeout is NOT a security sandbox.
"""
import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path

MAX_CASES = 6
MAX_JSON = 60_000
EXCEPTIONS = {"ValueError", "TypeError", "KeyError", "IndexError", "ZeroDivisionError", "OverflowError", "ArithmeticError", "NotImplementedError", "InvalidOperation"}


def decode(v):
    """Decode data only; never eval a model-supplied expression."""
    if isinstance(v, list):
        return [decode(x) for x in v]
    if isinstance(v, dict):
        if "$type" not in v:
            return {k: decode(x) for k, x in v.items()}
        if set(v) != {"$type", "value"}:
            raise ValueError("Tagged values require exactly $type and value")
        t, x = v["$type"], v["value"]
        if t == "Decimal" and isinstance(x, str):
            d = Decimal(x)
            if not d.is_finite():
                raise ValueError("Non-finite Decimal unsupported")
            return d
        if t in ("date", "datetime", "time") and isinstance(x, str):
            cls = {"date": date, "datetime": datetime, "time": time}[t]
            return cls.fromisoformat(x.replace("Z", "+00:00") if t != "date" else x)
        if t == "timedelta" and type(x) is int:
            return timedelta(seconds=x)
        if t in ("tuple", "set") and isinstance(x, list):
            return (tuple if t == "tuple" else set)(decode(y) for y in x)
        if t == "dict" and isinstance(x, list):
            if not all(isinstance(pair, list) and len(pair) == 2 for pair in x):
                raise ValueError("Tagged dict requires key/value pairs")
            return {decode(k): decode(y) for k, y in x}
        raise ValueError(f"Unsupported tagged value: {t}")
    if type(v) is float and not math.isfinite(v):
        raise ValueError("Non-finite float unsupported")
    if type(v) in (str, int, float, bool) or v is None:
        return v
    raise ValueError("Unsupported value")


def parse_json(raw):
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        if len(lines) < 3 or lines[-1].strip() != "```":
            raise ValueError("Incomplete JSON fence")
        raw = "\n".join(lines[1:-1])
    if len(raw) > MAX_JSON:
        raise ValueError("JSON response too large")
    def reject_constant(s):
        raise ValueError(f"Non-finite JSON number: {s}")
    return json.loads(raw, parse_constant=reject_constant)


def validate_case(case, spec):
    if not isinstance(case, dict):
        raise ValueError("Case must be an object")
    if not set(case) <= {"id", "args", "kwargs", "expected", "raises", "decimal_places", "rule_quote", "reason"}:
        raise ValueError("Unknown case fields")
    for key in ("id", "rule_quote", "reason"):
        if not isinstance(case.get(key), str) or not case[key].strip():
            raise ValueError(f"Missing {key}")
    if case["rule_quote"] not in spec:
        raise ValueError("Rule quote not present verbatim in specification")
    if not isinstance(case.get("args"), list) or not isinstance(case.get("kwargs"), dict):
        raise ValueError("args must be a list and kwargs an object")
    decode(case["args"])
    for v in case["kwargs"].values():
        decode(v)
    if ("expected" in case) == ("raises" in case):
        raise ValueError("Supply exactly one of expected or raises")
    if "raises" in case:
        if case["raises"] not in EXCEPTIONS or "decimal_places" in case:
            raise ValueError("Unsupported exception expectation")
    else:
        expected = decode(case["expected"])
        if "decimal_places" in case:
            places = case["decimal_places"]
            if type(places) is not int or not 0 <= places <= 28 or not isinstance(expected, Decimal):
                raise ValueError("decimal_places requires Decimal and 0..28")
            if expected.as_tuple().exponent != -places:
                raise ValueError("Expected Decimal scale inconsistent")
    return case


def equal(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, (list, tuple)):
        return len(actual) == len(expected) and all(equal(a, b) for a, b in zip(actual, expected))
    if isinstance(expected, dict):
        return len(actual) == len(expected) and all(any(equal(k, ek) and equal(v, ev) for k, v in actual.items()) for ek, ev in expected.items())
    if isinstance(expected, set):
        return len(actual) == len(expected) and all(any(equal(a, e) for a in actual) for e in expected)
    return bool(actual == expected)


def child(solution, function, case_path):
    """Invoked in a disposable subprocess, one process per test."""
    case = json.loads(Path(case_path).read_text(encoding="utf-8"))
    spec = importlib.util.spec_from_file_location("solution", solution)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["solution"] = mod
    try:
        spec.loader.exec_module(mod)
        func = getattr(mod, function)
    except Exception as e:
        return {"ok": False, "message": f"Load error: {type(e).__name__}: {e}"}
    try:
        actual = func(*decode(case["args"]), **{k: decode(v) for k, v in case["kwargs"].items()})
    except Exception as e:
        ok = case.get("raises") == type(e).__name__
        return {"ok": ok, "message": f"Raised {type(e).__name__}: {e}"}
    if "raises" in case:
        return {"ok": False, "message": f"Expected {case['raises']}; returned {actual!r}"}
    expected = decode(case["expected"])
    ok = equal(actual, expected)
    if ok and "decimal_places" in case:
        ok = actual.as_tuple().exponent == -case["decimal_places"]
    return {"ok": ok, "message": f"Expected {expected!r}; actual {actual!r}"}


def run_self_tests(task_id, function, code, cases, timeout=5):
    failures = []
    passed = 0
    # Do not pass API keys or other arbitrary parent environment variables.
    allowed = {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "PATH", "TEMP", "TMP", "TMPDIR", "TZ", "LANG", "LC_ALL"}
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        sol, case_path = tmp / "solution.py", tmp / "case.json"
        sol.write_text(code, encoding="utf-8")
        for case in cases:
            case_path.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
            cmd = [sys.executable, "-I", str(Path(__file__).resolve()), "--child", str(sol), function, str(case_path)]
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=str(tmp), env=env)
                result = json.loads(p.stdout.strip().splitlines()[-1])
                if p.returncode != 0 or not isinstance(result, dict) or type(result.get("ok")) is not bool:
                    raise ValueError("Invalid subprocess result")
            except subprocess.TimeoutExpired:
                result = {"ok": False, "message": f"Timed out after {timeout}s"}
            except (ValueError, IndexError, OSError) as exc:
                result = {"ok": False, "message": f"Self-test subprocess error: {exc}"}
            if result["ok"]:
                passed += 1
            else:
                failures.append({"name": case["id"], "call": {"args": case["args"], "kwargs": case["kwargs"]}, "expected": case.get("expected", case.get("raises")), "rule_quote": case["rule_quote"], "message": str(result.get("message", ""))[:2000]})
    return {"task_id": task_id, "suite": "self", "passed": passed, "total": len(cases), "all_passed": passed == len(cases), "failures": failures, "error": None, "status": "executed" if cases else "no_accepted_tests"}


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] != "--child":
        raise SystemExit("Internal self-test child entry point")
    print(json.dumps(child(*sys.argv[2:]), ensure_ascii=True))
