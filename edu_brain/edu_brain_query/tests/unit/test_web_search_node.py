import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.graph.fusion import RetrievalState


class TestWebSearchNode:
    @pytest.fixture
    def base_state(self) -> RetrievalState:
        return {
            "query": "latest AI news",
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

    @pytest.mark.asyncio
    async def test_execute_appends_results(self, base_state):
        with patch("app.nodes.web_search_node.search_client") as mock_client:
            mock_client.web_search = AsyncMock(return_value=[
                {"title": "Result 1", "snippet": "Snippet 1", "url": "http://example.com/1"},
                {"title": "Result 2", "snippet": "Snippet 2", "url": "http://example.com/2"},
            ])

            from app.nodes.web_search_node import WebSearchNode
            node = WebSearchNode()
            result = await node.execute(base_state)

            assert len(result["fusion_inputs"]) == 1
            assert len(result["fusion_inputs"][0]) == 2

    @pytest.mark.asyncio
    async def test_execute_empty_results(self, base_state):
        with patch("app.nodes.web_search_node.search_client") as mock_client:
            mock_client.web_search = AsyncMock(return_value=[])

            from app.nodes.web_search_node import WebSearchNode
            node = WebSearchNode()
            result = await node.execute(base_state)

            # Empty results should not be appended
            assert result["fusion_inputs"] == []

    @pytest.mark.asyncio
    async def test_execute_fails_gracefully(self, base_state):
        with patch("app.nodes.web_search_node.search_client") as mock_client:
            mock_client.web_search = AsyncMock(side_effect=Exception("Network error"))

            from app.nodes.web_search_node import WebSearchNode
            node = WebSearchNode()
            result = await node.execute(base_state)

            # Should not raise, should return state unchanged
            assert result["fusion_inputs"] == []
