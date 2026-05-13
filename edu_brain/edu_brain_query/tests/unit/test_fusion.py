import pytest
from app.graph.fusion import RetrievalState, reciprocal_rank_fusion


class TestReciprocalRankFusion:
    def test_basic_fusion(self):
        sets = [
            [{"chunk_id": "a", "text": "text a"}],
            [{"chunk_id": "b", "text": "text b"}],
            [{"chunk_id": "c", "text": "text c"}],
        ]
        results = reciprocal_rank_fusion(sets, k=60, top_n=10)
        assert len(results) == 3

    def test_dedup_across_paths(self):
        shared = {"chunk_id": "shared", "text": "text"}
        sets = [
            [shared, {"chunk_id": "a", "text": "text a"}],
            [shared, {"chunk_id": "b", "text": "text b"}],
            [],
        ]
        results = reciprocal_rank_fusion(sets, k=60, top_n=10)
        # shared deduped, plus 2 uniques
        assert len(results) <= 3

    def test_rank1_score(self):
        sets = [[{"chunk_id": "a", "text": "text"}]]
        results = reciprocal_rank_fusion(sets, k=60, top_n=10)
        assert len(results) == 1

    def test_empty_sets(self):
        results = reciprocal_rank_fusion([], k=60, top_n=10)
        assert results == []

    def test_top_n_truncation(self):
        sets = [[{"chunk_id": str(i), "text": f"text {i}"} for i in range(30)]]
        results = reciprocal_rank_fusion(sets, k=60, top_n=5)
        assert len(results) == 5

    def test_fallback_id(self):
        sets = [[{"text": "no chunk_id here"}]]
        results = reciprocal_rank_fusion(sets, k=60, top_n=10)
        assert len(results) == 1


class TestRetrievalState:
    def test_default_state(self):
        state: RetrievalState = {
            "query": "test",
            "mode": "knowledge_qa",
            "session_id": None,
            "filters": None,
            "fusion_inputs": [],
            "fused_results": [],
            "reranked_results": [],
            "source_type": "",
            "citations": [],
            "error": "",
        }
        assert state["query"] == "test"
        assert state["mode"] == "knowledge_qa"
        assert state["fusion_inputs"] == []

    def test_state_accumulates_fusion_inputs(self):
        state: RetrievalState = {
            "query": "test",
            "mode": "knowledge_qa",
            "session_id": None,
            "filters": None,
            "fusion_inputs": [],
            "fused_results": [],
            "reranked_results": [],
            "source_type": "",
            "citations": [],
            "error": "",
        }
        state["fusion_inputs"].append([{"chunk_id": "1"}])
        state["fusion_inputs"].append([{"chunk_id": "2"}])
        assert len(state["fusion_inputs"]) == 2
