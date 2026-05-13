import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.graph.fusion import RetrievalState


class TestRetrievalService:
    @pytest.mark.asyncio
    async def test_retrieve_builds_state_and_invokes_graph(self):
        with patch("app.services.retrieval_service.retrieval_graph") as mock_graph:
            mock_graph.ainvoke = AsyncMock(return_value={
                "query": "test query",
                "mode": "knowledge_qa",
                "session_id": None,
                "filters": None,
                "fusion_inputs": [[{"chunk_id": "1", "text": "result"}]],
                "fused_results": [{"chunk_id": "1", "text": "result"}],
                "reranked_results": [],
                "source_type": "hybrid",
                "citations": [],
                "error": "",
            })

            from app.services.retrieval_service import RetrievalService
            result = await RetrievalService.retrieve("test query", "knowledge_qa")

            assert result["query"] == "test query"
            assert result["mode"] == "knowledge_qa"
            assert len(result["fused_results"]) == 1
            mock_graph.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_retrieve_with_filters_and_session(self):
        with patch("app.services.retrieval_service.retrieval_graph") as mock_graph:
            mock_graph.ainvoke = AsyncMock(return_value={
                "query": "q",
                "mode": "doc_search",
                "session_id": "sess-123",
                "filters": {"item_names": ["AI"]},
                "fusion_inputs": [],
                "fused_results": [],
                "reranked_results": [],
                "source_type": "",
                "citations": [],
                "error": "",
            })

            from app.services.retrieval_service import RetrievalService
            result = await RetrievalService.retrieve(
                "q", "doc_search",
                filters={"item_names": ["AI"]},
                session_id="sess-123",
            )

            assert result["session_id"] == "sess-123"
            assert result["filters"] == {"item_names": ["AI"]}
