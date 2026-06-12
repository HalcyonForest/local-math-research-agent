from __future__ import annotations

import re
from typing import Any


def classify_problem(problem: str) -> dict[str, Any]:
    text = problem or ""
    plain = _plain(text)
    lower = plain.lower()
    types: list[str] = []
    features: dict[str, Any] = {"signals": []}

    def add(kind: str) -> None:
        if kind not in types:
            types.append(kind)

    domain = "unknown"
    answer_type = "unknown"
    confidence = 0.25

    if "simplify" in lower or "expand and simplify" in lower:
        add("expression_simplification")
        domain = "algebra"
        answer_type = "expression"
        confidence = max(confidence, 0.75)

    if (
        re.search(r"\d+\s*\^\s*\{?\d+\}?.*=\s*\d+\s*\^\s*\{?[a-z]\}?", text)
        or re.search(r"\d+\s*\^\s*\{?\d+\}?\s*(?:\\cdot|\*)\s*\d+\s*\^\s*\{?[a-z]\}?", text)
        or "what power of" in lower
    ):
        add("exponential_equation")
        domain = "algebra" if domain == "unknown" else domain
        answer_type = "rational"
        confidence = max(confidence, 0.75)

    if "least positive integer multiple" in lower and "digits" in lower:
        add("digit_divisibility")
        domain = "number_theory"
        answer_type = "integer"
        confidence = max(confidence, 0.85)
        multiple = re.search(r"multiple of\s+(\d+)", lower)
        if multiple:
            features["multiple"] = int(multiple.group(1))

    for signal, pattern in {
        "parity": r"\b(even|odd|parity)\b",
        "absolute_value": r"absolute value|\|[^|]+\|",
        "piecewise": r"piecewise|cases|\\begin\{cases\}",
        "max_min": r"\b(maximum|minimum|maximal|minimal|least|greatest)\b",
        "case": r"\bcase(s)?\b| either | or ",
        "operation": r"\b(move|operation|replace|after each|game)\b",
    }.items():
        if re.search(pattern, lower if signal != "absolute_value" else plain, re.I):
            features["signals"].append(signal)

    if "proper divisors" in lower and "sum of the proper divisors" in lower:
        add("divisor_sum")
        domain = "number_theory"
        answer_type = "integer"
        confidence = max(confidence, 0.8)

    if "greatest average speed" in lower and "[asy]" in lower and "dot((" in lower:
        add("asy_graph_ratio")
        domain = "text_graph"
        answer_type = "text"
        confidence = max(confidence, 0.85)

    if "angle between these lines" in lower and re.search(r"\[[^\]]*[xyz][^\]]*=", text, re.S):
        add("line_angle")
        domain = "precalculus"
        answer_type = "angle"
        confidence = max(confidence, 0.8)

    if "roots of unity" in lower and re.search(r"z\^\d+", text):
        add("roots_of_unity")
        domain = "precalculus"
        answer_type = "integer"
        confidence = max(confidence, 0.8)

    if "|" in text and "i" in lower and "^" in text:
        add("complex_magnitude")
        domain = "complex"
        answer_type = "real"
        confidence = max(confidence, 0.7)

    if "distance between the points" in lower:
        add("geometry_formula")
        domain = "geometry"
        answer_type = "real"
        confidence = max(confidence, 0.7)

    if "two fair" in lower and "dice" in lower:
        add("probability_enumeration")
        domain = "probability"
        answer_type = "rational"
        confidence = max(confidence, 0.75)

    if "geometric sequence" in lower or "arithmetic sequence" in lower or re.search(r"\bsequence\b", lower):
        add("sequence_sum" if "sum" in lower else "sequence_term")
        domain = "algebra"
        answer_type = "rational"
        confidence = max(confidence, 0.55)

    if "polynomial" in lower and "degree of" in lower and "f(x)" in text:
        add("polynomial_degree")
        domain = "algebra"
        answer_type = "integer"
        confidence = max(confidence, 0.75)

    if "vertical asymptotes" in lower and "horizontal asymptote" in lower:
        add("rational_asymptote_sum")
        domain = "algebra"
        answer_type = "real"
        confidence = max(confidence, 0.75)

    if "projection of" in lower and "find" in lower:
        add("vector_projection")
        domain = "precalculus"
        answer_type = "real"
        confidence = max(confidence, 0.7)

    if "sin" in lower and "cos" in lower and "tan" in lower:
        add("trig_identity")
        domain = "geometry"
        answer_type = "real"
        confidence = max(confidence, 0.75)

    if "regular" in lower and "rotated" in lower and "coincides with its original position" in lower:
        add("regular_polygon_rotation")
        domain = "geometry"
        answer_type = "angle"
        confidence = max(confidence, 0.75)

    if "f(x)" in text and re.search(r"f\(-?\d+\)", text):
        add("function_evaluation")
        domain = "algebra" if domain == "unknown" else domain
        answer_type = "real"
        confidence = max(confidence, 0.65)

    if re.search(r"\b[A-Z][a-z]+\b", plain) and ("which" in lower or "who" in lower):
        add("text_label_selection")
        answer_type = "text" if answer_type == "unknown" else answer_type

    return {
        "domain": domain,
        "problem_types": types or ["unknown"],
        "answer_type": answer_type,
        "features": features,
        "confidence": round(confidence, 3),
    }


def _plain(problem: str) -> str:
    return problem.replace("{,}", ",").replace("$", "").replace("\\,", "")
