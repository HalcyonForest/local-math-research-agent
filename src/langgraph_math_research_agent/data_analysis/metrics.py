from __future__ import annotations


def aggregate_data_metrics(predictions: list[dict]) -> dict:
    n = len(predictions)
    if n == 0:
        return {}
    executed = [p for p in predictions if p.get("code_execution_status") not in {None, "not_run", "no_code"}]
    passed = [p for p in predictions if p.get("code_execution_passed")]
    evidence_supported = [p for p in predictions if p.get("evidence_supported")]
    return {
        "num_examples": n,
        "accuracy": sum(1 for p in predictions if p.get("is_correct")) / n,
        "verified_accuracy": sum(1 for p in predictions if p.get("is_correct") and p.get("is_verified")) / n,
        "format_pass_rate": sum(1 for p in predictions if p.get("format_pass")) / n,
        "avg_llm_calls": sum(p.get("llm_calls", 0) for p in predictions) / n,
        "avg_tool_calls": sum(p.get("tool_calls", 0) for p in predictions) / n,
        "avg_latency_sec": sum(p.get("latency_sec", 0.0) for p in predictions) / n,
        "code_execution_rate": len(executed) / n,
        "code_execution_success_rate": len(passed) / max(1, len(executed)),
        "evidence_supported_answer_rate": len(evidence_supported) / n,
        "avg_data_artifact_count": sum(p.get("data_artifact_count", 0) for p in predictions) / n,
        "total_runtime_sec": sum(p.get("latency_sec", 0.0) for p in predictions),
    }

