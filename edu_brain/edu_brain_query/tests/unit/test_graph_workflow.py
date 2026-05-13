import pytest
from unittest.mock import patch, AsyncMock

from app.graph.fusion import RetrievalState


class TestRetrievalState:
    def test_default_state(self):
        state: RetrievalState = {
            "query": "test",
            "mode": "knowledge_qa",
            "session_id": None,
            "filters": {},
            "fusion_inputs": [],
            "fused_results": [],
            "reranked_results": [],
            "source_type": "",
            "citations": [],
            "error": "",
        }
        assert state["query"] == "test"
        assert state["fusion_inputs"] == []


class TestGraphBuild:
    def test_graph_compiles(self):
        from app.graph.retrieval_graph import build_retrieval_graph
        graph = build_retrieval_graph()
        assert graph is not None


class TestFusionNode:
    @pytest.mark.asyncio
    async def test_fusion_empty(self):
        from app.graph.retrieval_graph import fusion_node

        state: RetrievalState = {
            "query": "test",
            "mode": "knowledge_qa",
            "session_id": None,
            "filters": {},
            "fusion_inputs": [],
            "fused_results": [],
            "reranked_results": [],
            "source_type": "",
            "citations": [],
            "error": "",
        }
        result = await fusion_node(state)
        assert result["fused_results"] == []
        assert result["source_type"] == "hybrid"
