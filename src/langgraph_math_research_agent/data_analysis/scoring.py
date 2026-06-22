from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation


def normalize_data_answer(answer: str | None) -> str:
    if answer is None:
        return ""
    text = str(answer).strip().strip("`")
    text = re.sub(r"\s+", " ", text)
    text = text.strip(" \t\r\n.,;:")
    text = _canonical_iso_midnight_datetime(text)
    text = _canonical_boolean(text)
    return text.lower()


def score_data_prediction(predicted: str | None, target: str | None) -> dict:
    pred = normalize_data_answer(predicted)
    tgt = normalize_data_answer(target)
    exact = bool(pred) and pred == tgt and not _is_nonfinite_token(pred)
    numeric = _numeric_equivalent(pred, tgt)
    percent = _percentage_equivalent(pred, tgt)
    return {
        "prediction": pred,
        "target": tgt,
        "exact": exact,
        "numeric": numeric,
        "percentage": percent,
        "is_correct": exact or numeric or percent,
    }


def data_answers_equivalent(left: str | None, right: str | None) -> bool:
    return score_data_prediction(left, right)["is_correct"]


def _canonical_boolean(text: str) -> str:
    lowered = text.strip().lower()
    truthy = {"true", "yes", "y", "yeah", "correct"}
    falsy = {"false", "no", "n", "incorrect"}
    if lowered in truthy:
        return "true"
    if lowered in falsy:
        return "false"
    return text


def _canonical_iso_midnight_datetime(text: str) -> str:
    """Treat timestamp-at-midnight answers as the same date scalar.

    DataBench date targets are often plain YYYY-MM-DD strings, while pandas can
    scalarize the same value as "YYYY-MM-DD 00:00:00+00:00". This is a format
    normalization only; non-midnight timestamps remain unchanged.
    """
    stripped = text.strip()
    match = re.fullmatch(
        r"(\d{4}-\d{2}-\d{2})(?:[ T]00:00(?::00(?:\.0+)?)?)(?:\s*(?:Z|[+-]\d{2}:?\d{2}))?",
        stripped,
        flags=re.I,
    )
    if match:
        return match.group(1)
    return text


def _is_nonfinite_token(text: str) -> bool:
    return text.strip().lower() in {"nan", "+nan", "-nan", "inf", "+inf", "-inf", "infinity", "+infinity", "-infinity"}


def _numeric_equivalent(left: str, right: str) -> bool:
    left_num = _parse_decimal(left)
    right_num = _parse_decimal(right)
    if left_num is None or right_num is None:
        return False
    return _close(left_num, right_num)


def _percentage_equivalent(left: str, right: str) -> bool:
    left_has_percent = left.endswith("%")
    right_has_percent = right.endswith("%")
    if left_has_percent == right_has_percent:
        return False
    left_num = _parse_decimal(left[:-1] if left_has_percent else left)
    right_num = _parse_decimal(right[:-1] if right_has_percent else right)
    if left_num is None or right_num is None:
        return False
    if left_has_percent:
        left_num = left_num / Decimal(100)
    if right_has_percent:
        right_num = right_num / Decimal(100)
    return _close(left_num, right_num)


def _parse_decimal(text: str) -> Decimal | None:
    cleaned = text.strip().replace(",", "")
    cleaned = cleaned.removeprefix("$")
    try:
        value = Decimal(cleaned)
    except (InvalidOperation, ValueError):
        return None
    if not value.is_finite():
        return None
    return value


def _close(left: Decimal, right: Decimal) -> bool:
    if left == right:
        return True
    target_scale = max(0, -right.as_tuple().exponent)
    if target_scale > 0:
        quantizer = Decimal(1).scaleb(-target_scale)
        try:
            if left.quantize(quantizer) == right:
                return True
        except InvalidOperation:
            pass
    left_float = float(left)
    right_float = float(right)
    return math.isclose(left_float, right_float, rel_tol=1e-6, abs_tol=1e-8)
