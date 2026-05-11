import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.nodes.base import RetrievalResult


class TestWebSearchNode:
    @pytest.mark.asyncio
    async def test_execute_returns_results(self):
        from app.nodes.web_search_node import WebSearchNode

        node = WebSearchNode()
        node._search_web = AsyncMock(return_value=[
            {"content": "Snippet 1", "source": "web", "score": 0.9},
            {"content": "Snippet 2", "source": "web", "score": 0.8},
        ])

        state = {"rewritten_query": "test", "filters": {}, "top_k": 3}
        results = await node.execute(state)

        assert len(results) == 2
        assert isinstance(results[0], RetrievalResult)
        assert results[0].chunk_id == "web_0"
        assert results[1].chunk_id == "web_1"

    @pytest.mark.asyncio
    async def test_execute_empty_query_raises(self):
        from app.nodes.web_search_node import WebSearchNode
        node = WebSearchNode()
        with pytest.raises(Exception):
            await node.execute({"rewritten_query": "", "filters": {}, "top_k": 3})

    @pytest.mark.asyncio
    async def test_execute_web_prefixed_ids(self):
        from app.nodes.web_search_node import WebSearchNode

        node = WebSearchNode()
        node._search_web = AsyncMock(return_value=[
            {"content": "S1", "source": "web_search", "score": 1.0},
        ])

        state = {"rewritten_query": "latest AI", "filters": {}, "top_k": 3}
        results = await node.execute(state)

        assert results[0].chunk_id.startswith("web_")
        assert results[0].item_name == "web_search"
