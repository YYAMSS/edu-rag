import pytest
from unittest.mock import patch, AsyncMock

from app.graph.retrieval_graph import (
    RetrievalState,
    build_retrieval_graph,
    _run_vector_search,
    _run_hyde_search,
    _run_kg_search,
    _join_and_fuse,
)
from app.graph.fusion import reciprocal_rank_fusion


class TestRetrievalState:
    def test_default_state(self):
        state: RetrievalState = {
            "rewritten_query": "test",
            "filters": {},
            "top_k": 10,
        }
        assert state["rewritten_query"] == "test"
        assert state["top_k"] == 10
        assert state.get("vector_results") is None
        assert state.get("hyde_results") is None
        assert state.get("kg_results") is None


class TestGraphBuild:
    def test_graph_compiles(self):
        graph = build_retrieval_graph()
        assert graph is not None


class TestJoinAndFuse:
    @pytest.mark.asyncio
    async def test_join_and_fuse_empty(self):
        state: RetrievalState = {
            "rewritten_query": "test",
            "filters": {},
            "top_k": 10,
            "vector_results": [],
            "hyde_results": [],
            "kg_results": [],
        }
        result = await _join_and_fuse(state)
        assert result["fused_results"] == []
