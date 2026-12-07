"""Tiny test recorder: every check is logged with expected/actual/status and saved to JSON."""
import json, os, traceback
RESULTS = []


class Res(tuple):
    """Explicit (ok, actual_text) result."""


def res(ok, text):
    return Res((ok, text))

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)


def check(group, name, expected, fn):
    """fn() returns the actual value (compared with expected) or (ok, actual_text)."""
    try:
        r = fn()
        if isinstance(r, Res):
            ok, actual = r
        else:
            actual = r
            ok = (actual == expected) if not callable(expected) else expected(actual)
        status = "PASS" if ok else "FAIL"
    except Exception as e:  # noqa: BLE001
        actual, status = f"EXCEPTION {type(e).__name__}: {e}", "FAIL"
        traceback.print_exc()
    RESULTS.append({"group": group, "test": name, "expected": str(expected) if not callable(expected) else "see test", "actual": str(actual)[:300], "status": status})
    print(f"[{status}] {group} :: {name}  -> {str(actual)[:120]}")
    return status == "PASS"


def save(name):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, indent=2)
    fails = [r for r in RESULTS if r["status"] != "PASS"]
    print(f"\n{len(RESULTS)} checks, {len(RESULTS) - len(fails)} passed, {len(fails)} failed")
    return len(fails)
