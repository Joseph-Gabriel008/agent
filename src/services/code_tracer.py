"""Static, pre-verified step-by-step execution traces (ZERO exec/eval — 100% safe)."""

from __future__ import annotations

from typing import Any

TRACES: dict[str, dict[str, Any]] = {
    "variables": {
        "title": "List Aliasing vs Independent Copy",
        "code": [
            "a = [1, 2]",
            "b = a          # alias (same object!)",
            "b.append(3)",
            "c = a.copy()   # new object",
            "c.append(4)",
            "print(a, c)",
        ],
        "steps": [
            {"line": 0, "vars": {"a": "0x101 → [1, 2]"}, "stack": ["<module>"], "out": "", "note": "List object created at address 0x101 and bound to name `a`."},
            {"line": 1, "vars": {"a": "0x101 → [1, 2]", "b": "0x101 → [1, 2]"}, "stack": ["<module>"], "out": "", "note": "`b = a` copies the REFERENCE, not the list! Both share 0x101."},
            {"line": 2, "vars": {"a": "0x101 → [1, 2, 3]", "b": "0x101 → [1, 2, 3]"}, "stack": ["<module>"], "out": "", "note": "Mutating `b` mutates 0x101 — so `a` sees 3 immediately!"},
            {"line": 3, "vars": {"a": "0x101 → [1, 2, 3]", "b": "0x101 → [1, 2, 3]", "c": "0x208 → [1, 2, 3]"}, "stack": ["<module>"], "out": "", "note": "`.copy()` allocates a brand-new list at address 0x208."},
            {"line": 4, "vars": {"a": "0x101 → [1, 2, 3]", "b": "0x101 → [1, 2, 3]", "c": "0x208 → [1, 2, 3, 4]"}, "stack": ["<module>"], "out": "", "note": "Appending to `c` only updates 0x208; `a` stays [1, 2, 3]."},
            {"line": 5, "vars": {"a": "0x101 → [1, 2, 3]", "b": "0x101 → [1, 2, 3]", "c": "0x208 → [1, 2, 3, 4]"}, "stack": ["<module>"], "out": "[1, 2, 3] [1, 2, 3, 4]", "note": "Output confirms `a` and `c` are independent."},
        ],
    },
    "conditions": {
        "title": "Short-Circuit Guard & Branch Order",
        "code": [
            "arr = []",
            "if len(arr) > 0 and arr[0] > 5:",
            "    status = 'Big head'",
            "elif len(arr) == 0:",
            "    status = 'Empty safe'",
            "print(status)",
        ],
        "steps": [
            {"line": 0, "vars": {"arr": "[]"}, "stack": ["<module>"], "out": "", "note": "`arr` initialized as empty list (length 0, falsy)."},
            {"line": 1, "vars": {"arr": "[]", "len(arr)>0": "False"}, "stack": ["<module>"], "out": "", "note": "Left side of `and` is False → Python short-circuits and NEVER evaluates `arr[0]`!"},
            {"line": 3, "vars": {"arr": "[]", "len(arr)==0": "True"}, "stack": ["<module>"], "out": "", "note": "Moves to `elif`, which evaluates to True."},
            {"line": 4, "vars": {"arr": "[]", "status": "'Empty safe'"}, "stack": ["<module>"], "out": "", "note": "Executes matching branch and exits the if/elif chain."},
            {"line": 5, "vars": {"arr": "[]", "status": "'Empty safe'"}, "stack": ["<module>"], "out": "Empty safe", "note": "Zero IndexError because the guard ran on the left of `and`."},
        ],
    },
    "loops": {
        "title": "range(1, 5) Accumulator Trace",
        "code": [
            "total = 0",
            "for i in range(1, 5):",
            "    total += i",
            "print(total)",
        ],
        "steps": [
            {"line": 0, "vars": {"total": "0"}, "stack": ["<module>"], "out": "", "note": "Accumulator initialized OUTSIDE loop so it is never reset."},
            {"line": 1, "vars": {"total": "0", "i": "1"}, "stack": ["<module>"], "out": "", "note": "Iteration 1: `i = 1` (range yields 1, 2, 3, 4 — excludes 5)."},
            {"line": 2, "vars": {"total": "1", "i": "1"}, "stack": ["<module>"], "out": "", "note": "`total = 0 + 1 = 1`."},
            {"line": 2, "vars": {"total": "3", "i": "2"}, "stack": ["<module>"], "out": "", "note": "Iteration 2: `total = 1 + 2 = 3`."},
            {"line": 2, "vars": {"total": "6", "i": "3"}, "stack": ["<module>"], "out": "", "note": "Iteration 3: `total = 3 + 3 = 6`."},
            {"line": 2, "vars": {"total": "10", "i": "4"}, "stack": ["<module>"], "out": "", "note": "Iteration 4 (final): `total = 6 + 4 = 10`."},
            {"line": 3, "vars": {"total": "10", "i": "4"}, "stack": ["<module>"], "out": "10", "note": "Loop ends cleanly before 5! Prints 10 (NOT 15)."},
        ],
    },
    "functions": {
        "title": "Local Scope & Explicit return Value",
        "code": [
            "def double(n):",
            "    return n * 2",
            "x = 5",
            "res = double(x) + 3",
            "print(res)",
        ],
        "steps": [
            {"line": 0, "vars": {"double": "<fn>"}, "stack": ["<module>"], "out": "", "note": "Function object defined in module scope (body does not run yet)."},
            {"line": 2, "vars": {"x": "5"}, "stack": ["<module>"], "out": "", "note": "Global `x` bound to 5."},
            {"line": 3, "vars": {"x": "5", "n": "5 (local)"}, "stack": ["<module>", "double(n=5)"], "out": "", "note": "New stack frame pushed for `double(5)`."},
            {"line": 1, "vars": {"x": "5", "return": "10"}, "stack": ["<module>", "double(n=5)"], "out": "", "note": "`return 10` passes int back to caller (`print` would have returned `None`!)."},
            {"line": 3, "vars": {"x": "5", "res": "13"}, "stack": ["<module>"], "out": "", "note": "Frame popped! Caller computes `10 + 3 = 13`."},
            {"line": 4, "vars": {"x": "5", "res": "13"}, "stack": ["<module>"], "out": "13", "note": "Clean, predictable, unit-testable function."},
        ],
    },
    "recursion": {
        "title": "LIFO Call Stack: fact(3)",
        "code": [
            "def fact(n):",
            "    if n <= 1:",
            "        return 1",
            "    return n * fact(n - 1)",
            "print(fact(3))",
        ],
        "steps": [
            {"line": 4, "vars": {"n": "3"}, "stack": ["<module>", "fact(3)"], "out": "", "note": "Push frame `fact(3)` onto the call stack."},
            {"line": 3, "vars": {"n": "2", "waiting": "3 * fact(2)"}, "stack": ["<module>", "fact(3)", "fact(2)"], "out": "", "note": "`fact(3)` pauses and pushes `fact(2)`."},
            {"line": 3, "vars": {"n": "1", "waiting": "2 * fact(1)"}, "stack": ["<module>", "fact(3)", "fact(2)", "fact(1)"], "out": "", "note": "`fact(2)` pauses and pushes `fact(1)`."},
            {"line": 2, "vars": {"n": "1", "return": "1"}, "stack": ["<module>", "fact(3)", "fact(2)", "fact(1)"], "out": "", "note": "BASE CASE HIT! `fact(1)` returns 1 without recursing."},
            {"line": 3, "vars": {"n": "2", "return": "2 * 1 = 2"}, "stack": ["<module>", "fact(3)", "fact(2)"], "out": "", "note": "Unwind: `fact(2)` finishes with `2` and pops."},
            {"line": 3, "vars": {"n": "3", "return": "3 * 2 = 6"}, "stack": ["<module>", "fact(3)"], "out": "", "note": "Unwind: `fact(3)` finishes with `6` and pops."},
            {"line": 4, "vars": {"result": "6"}, "stack": ["<module>"], "out": "6", "note": "All frames unwound cleanly! Prints 6."},
        ],
    },
}


def get_trace(concept_id: str) -> dict[str, Any]:
    return TRACES.get(concept_id, TRACES["variables"])
