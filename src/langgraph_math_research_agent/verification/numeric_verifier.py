from __future__ import annotations

from .equivalence import equivalent_with_details


def numeric_equivalent(predicted: str | None, target: str | None, tolerance: float = 1e-9) -> bool:
    result = equivalent_with_details(predicted, target)
    return result.equivalent and result.method in {"exact", "numeric"}
