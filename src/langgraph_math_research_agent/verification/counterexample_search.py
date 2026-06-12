from __future__ import annotations

import random

import sympy as sp


def find_simple_counterexample(claim: str, trials: int = 20) -> dict:
    """Tiny deterministic MVP for claims like 'x**2 >= x for all integers'."""
    if ">=" not in claim:
        return {"status": "not_applicable", "details": "unsupported claim shape"}
    left, right = claim.split(">=", 1)
    x = sp.symbols("x")
    random.seed(0)
    for value in list(range(-5, 6)) + [random.randint(-20, 20) for _ in range(trials)]:
        try:
            ok = bool(sp.sympify(left.replace("^", "**")).subs(x, value) >= sp.sympify(right.replace("^", "**")).subs(x, value))
        except Exception:
            return {"status": "error", "details": "could not parse claim"}
        if not ok:
            return {"status": "failed", "counterexample": {"x": value}, "details": f"claim fails at x={value}"}
    return {"status": "passed", "details": "no counterexample found in bounded search"}
