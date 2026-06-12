from __future__ import annotations

from .equivalence import equivalent_with_details


def symbolic_equivalent(predicted: str | None, target: str | None) -> bool:
    result = equivalent_with_details(predicted, target)
    return result.equivalent and result.method in {"exact", "symbolic", "tuple", "set", "complex"}
