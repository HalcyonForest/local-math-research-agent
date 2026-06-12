from __future__ import annotations

from langgraph_math_research_agent.memory.artifact_store import ArtifactStore


def test_add_update_query_export_import(tmp_path):
    store = ArtifactStore()
    art = store.add_artifact("CandidateAnswer", {"answer": "4"}, {"source_research_node_id": "n"})
    store.update_status(art["artifact_id"], "verified")
    assert store.query_by_type("CandidateAnswer")[0]["artifact_id"] == art["artifact_id"]
    assert store.query_by_status("verified")[0]["provenance"]["source_research_node_id"] == "n"
    assert store.query_by_research_node("n")[0]["content"]["answer"] == "4"
    path = tmp_path / "artifacts.jsonl"
    store.export_jsonl(path)
    loaded = ArtifactStore.load_jsonl(path)
    assert loaded.artifacts[0]["artifact_id"] == art["artifact_id"]
