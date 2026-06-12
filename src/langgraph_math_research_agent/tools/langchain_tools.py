from __future__ import annotations

from langchain_core.tools import tool

from .python_tool import run_python
from .sympy_tool import sympy_simplify, sympy_solve


@tool
def python_math_tool(code: str) -> str:
    """Run short deterministic Python math code and return stdout or an error."""
    return str(run_python(code))


@tool
def sympy_simplify_tool(expr: str) -> str:
    """Simplify a SymPy expression."""
    return str(sympy_simplify(expr))


@tool
def sympy_solve_tool(expr: str, symbol: str = "x") -> str:
    """Solve a symbolic equation expression for a symbol."""
    return str(sympy_solve(expr, symbol))


def get_langchain_tools():
    return [python_math_tool, sympy_simplify_tool, sympy_solve_tool]
