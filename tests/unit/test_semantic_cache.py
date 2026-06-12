from __future__ import annotations

from langgraph_math_research_agent.memory.semantic_cache import SemanticResearchCache


def test_cache_hits_operation_isolation_and_disabled():
    cache = SemanticResearchCache()
    cache.add("proof_attempt", "  Solve 2 + 2 ", ["a"])
    hit = cache.lookup("proof_attempt", "solve 2 + 2")
    assert hit and hit["hit_count"] == 1
    assert cache.lookup("verification", "solve 2 + 2") is None
    disabled = SemanticResearchCache(enabled=False)
    disabled.add("proof_attempt", "x", ["a"])
    assert disabled.lookup("proof_attempt", "x") is None
