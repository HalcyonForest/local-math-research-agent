from __future__ import annotations

import re
import warnings
from dataclasses import dataclass
from fractions import Fraction

import sympy as sp

from langgraph_math_research_agent.utils.text import normalize_text


@dataclass(frozen=True)
class EquivalenceResult:
    equivalent: bool
    method: str
    canonical_prediction: str
    canonical_target: str


def equivalent_with_details(predicted: str | None, target: str | None) -> EquivalenceResult:
    pred = canonicalize_answer(predicted)
    tgt = canonicalize_answer(target)
    if pred == "" or tgt == "":
        return EquivalenceResult(False, "missing", pred, tgt)
    if pred == tgt:
        return EquivalenceResult(True, "exact", pred, tgt)
    numeric = _numeric_equivalent(pred, tgt)
    if numeric:
        return EquivalenceResult(True, "numeric", numeric[0], numeric[1])
    set_result = _set_equivalent(pred, tgt)
    if set_result:
        return EquivalenceResult(True, "set", set_result[0], set_result[1])
    tuple_result = _tuple_equivalent(pred, tgt)
    if tuple_result:
        return EquivalenceResult(True, "tuple", tuple_result[0], tuple_result[1])
    symbolic = _symbolic_equivalent(pred, tgt)
    if symbolic:
        return EquivalenceResult(True, "symbolic", symbolic[0], symbolic[1])
    complex_result = _complex_equivalent(pred, tgt)
    if complex_result:
        return EquivalenceResult(True, "complex", complex_result[0], complex_result[1])
    text = _text_equivalent(pred, tgt)
    if text:
        return EquivalenceResult(True, "text", text[0], text[1])
    return EquivalenceResult(False, "none", pred, tgt)


def canonicalize_answer(answer: str | None) -> str:
    text = normalize_text(answer)
    text = text.replace("°", "")
    text = text.replace("\\circ", "")
    text = re.sub(r"\^\s*$", "", text)
    text = re.sub(r"(?<=\d)\s*(?:degrees?|degree|inches?|inch|cm|centimeters?|percent|%)\.?$", "", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip(" .")
    text = _rhs_if_simple_equation(text)
    return text


def _text_equivalent(pred: str, tgt: str) -> tuple[str, str] | None:
    pred_text = re.sub(r"[^a-z0-9]+", "", pred.lower())
    tgt_text = re.sub(r"[^a-z0-9]+", "", tgt.lower())
    if pred_text and tgt_text and pred_text == tgt_text and any(c.isalpha() for c in pred_text + tgt_text):
        return pred_text, tgt_text
    return None


def _numeric_equivalent(pred: str, tgt: str, tolerance: float = 1e-9) -> tuple[str, str] | None:
    try:
        pred_num = float(Fraction(pred))
        tgt_num = float(Fraction(tgt))
        if abs(pred_num - tgt_num) <= tolerance:
            return str(pred_num), str(tgt_num)
    except Exception:
        pass
    try:
        pred_val = float(sp.N(_expr(pred)))
        tgt_val = float(sp.N(_expr(tgt)))
        if abs(pred_val - tgt_val) <= tolerance:
            return str(pred_val), str(tgt_val)
    except Exception:
        pass
    return None


def _symbolic_equivalent(pred: str, tgt: str) -> tuple[str, str] | None:
    try:
        pred_expr = _expr(pred)
        tgt_expr = _expr(tgt)
        if bool(sp.simplify(pred_expr - tgt_expr) == 0):
            return str(pred_expr), str(tgt_expr)
    except Exception:
        return None
    return None


def _complex_equivalent(pred: str, tgt: str) -> tuple[str, str] | None:
    try:
        pred_expr = _expr(pred.replace("i", "I"))
        tgt_expr = _expr(tgt.replace("i", "I"))
        if bool(sp.simplify(pred_expr - tgt_expr) == 0):
            return str(pred_expr), str(tgt_expr)
    except Exception:
        return None
    return None


def _tuple_equivalent(pred: str, tgt: str) -> tuple[str, str] | None:
    pred_parts = _parts(pred, "(", ")")
    tgt_parts = _parts(tgt, "(", ")")
    if not pred_parts or not tgt_parts or len(pred_parts) != len(tgt_parts):
        return None
    for pred_part, tgt_part in zip(pred_parts, tgt_parts):
        if not equivalent_with_details(pred_part, tgt_part).equivalent:
            return None
    return str(pred_parts), str(tgt_parts)


def _set_equivalent(pred: str, tgt: str) -> tuple[str, str] | None:
    pred_parts = _parts(pred, "{", "}")
    tgt_parts = _parts(tgt, "{", "}")
    if not pred_parts or not tgt_parts or len(pred_parts) != len(tgt_parts):
        return None
    unmatched = list(tgt_parts)
    for pred_part in pred_parts:
        for idx, tgt_part in enumerate(unmatched):
            if equivalent_with_details(pred_part, tgt_part).equivalent:
                unmatched.pop(idx)
                break
        else:
            return None
    return str(sorted(pred_parts)), str(sorted(tgt_parts))


def _parts(text: str, open_char: str, close_char: str) -> list[str] | None:
    text = text.strip()
    if not (text.startswith(open_char) and text.endswith(close_char) and "," in text):
        return None
    inner = text[1:-1]
    parts: list[str] = []
    depth = 0
    start = 0
    for idx, char in enumerate(inner):
        if char in "({[":
            depth += 1
        elif char in ")}]":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(inner[start:idx].strip())
            start = idx + 1
    parts.append(inner[start:].strip())
    return parts


def _expr(text: str):
    text = text.strip()
    text = text.replace("^", "**")
    text = text.replace("π", "pi")
    text = re.sub(r"(?<=\d)(?=sqrt|pi|[a-zA-Z])", "*", text)
    text = re.sub(r"(?<=\))(?=sqrt|pi|[a-zA-Z0-9])", "*", text)
    with warnings.catch_warnings():
        warnings.simplefilter("error", SyntaxWarning)
        return sp.sympify(text)


def _rhs_if_simple_equation(text: str) -> str:
    match = re.fullmatch(r"[a-zA-Z]\s*=\s*(.+)", text.strip())
    return match.group(1) if match else text
