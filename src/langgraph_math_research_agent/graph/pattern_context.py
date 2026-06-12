from __future__ import annotations

from typing import Any


def build_pattern_context(pattern_artifacts: list[dict[str, Any]], max_chars: int = 1200) -> str:
    useful = [
        artifact for artifact in pattern_artifacts or []
        if artifact.get("kind") != "PatternFailure"
        and (not artifact.get("rejected") or artifact.get("kind") == "Counterexample")
    ][:3]
    if not useful:
        return ""
    sections = ["Pattern discovery artifacts. Use these as hypotheses, not proof. Verify before final answer."]
    used = 0
    for artifact in useful:
        support_count = len(artifact.get("support_cases") or [])
        holdout = artifact.get("holdout_checks") or []
        holdout_status = ",".join(str(row.get("status", "unknown")) for row in holdout[:2]) if holdout else "none"
        obligations = "; ".join((artifact.get("proof_obligations") or [])[:2])
        parts = [
            f"- {artifact.get('artifact_id')}: {artifact.get('kind')} via {artifact.get('source_tool')}",
        ]
        if artifact.get("conjecture"):
            parts.append(f"  conjecture: {artifact.get('conjecture')}")
        if artifact.get("exact_form"):
            parts.append(f"  exact_form: {artifact.get('exact_form')}")
        parts.append(f"  support_cases: {support_count}; holdout: {holdout_status}")
        if obligations:
            parts.append(f"  proof obligations: {obligations}")
        if artifact.get("rejected"):
            parts.append(f"  rejected: {artifact.get('rejection_reason')}")
        block = "\n".join(parts)
        if used + len(block) > max_chars:
            break
        sections.append(block)
        used += len(block)
    return "\n".join(sections)[:max_chars]
