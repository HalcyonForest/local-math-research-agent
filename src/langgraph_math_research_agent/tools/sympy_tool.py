from __future__ import annotations

import sympy as sp


def sympy_simplify(expr: str) -> dict:
    try:
        simplified = sp.simplify(expr.replace("^", "**"))
        return {"status": "ok", "result": str(simplified)}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def sympy_solve(expr: str, symbol: str = "x") -> dict:
    try:
        x = sp.symbols(symbol)
        solutions = sp.solve(sp.sympify(expr.replace("^", "**")), x)
        return {"status": "ok", "solutions": [str(s) for s in solutions]}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}
