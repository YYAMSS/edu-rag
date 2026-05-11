import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.nodes.base import RetrievalResult


class TestKgSearchNode:
    @pytest.fixture
    def mock_components(self):
        extractor = MagicMock()
        extractor.extract = AsyncMock(return_value=["RAG", "Embedding"])

        aligner = MagicMock()
        aligner.align = AsyncMock(return_value=["检索增强生成", "嵌入向量"])

        graph_reader = MagicMock()
        graph_reader.exact_search = AsyncMock(return_value=[
            {"name": "检索增强生成", "chunk_ids": ["c1", "c2"]}
        ])
        graph_reader.fuzzy_search = AsyncMock(return_value=[])
        graph_reader.get_one_hop = AsyncMock(return_value=[
            {"name": "向量检索", "chunk_ids": ["c3"]}
        ])
        graph_reader.to_readable_text = MagicMock(return_value="关系文本")

        backfiller = MagicMock()
        backfiller.lookup_chunks = AsyncMock(return_value=[
            {"chunk_id": "c1", "content": "RAG chunk", "item_name": "AI", "total_score": 2.0},
            {"chunk_id": "c2", "content": "RAG chunk 2", "item_name": "AI", "total_score": 2.0},
            {"chunk_id": "c3", "content": "向量检索 chunk", "item_name": "AI", "total_score": 1.0},
        ])

        return MagicMock(
            extractor=extractor,
            aligner=aligner,
            graph_reader=graph_reader,
            backfiller=backfiller,
        )

    @pytest.fixture
    def node(self, mock_components):
        from app.nodes.kg_search_node import KgSearchNode
        node = KgSearchNode()
        node._extractor = mock_components.extractor
        node._aligner = mock_components.aligner
        node._graph_reader = mock_components.graph_reader
        node._backfiller = mock_components.backfiller
        return node

    @pytest.mark.asyncio
    async def test_execute_full_pipeline(self, node):
        state = {
            "rewritten_query": "什么是RAG？",
            "filters": {"item_names": ["AI知识库"]},
            "top_k": 10,
        }
        results = await node.execute(state)
        assert len(results) == 3
        assert isinstance(results[0], RetrievalResult)

    @pytest.mark.asyncio
    async def test_extracts_and_aligns_entities(self, node):
        state = {
            "rewritten_query": "RAG和Embedding的关系",
            "filters": {"item_names": ["AI"]},
            "top_k": 10,
        }
        await node.execute(state)
        node._extractor.extract.assert_called_once()
        node._aligner.align.assert_called_once()

    @pytest.mark.asyncio
    async def test_seed_weight_2_neighbor_weight_1(self, node):
        state = {
            "rewritten_query": "test",
            "filters": {"item_names": ["AI"]},
            "top_k": 10,
        }
        results = await node.execute(state)
        scores = {(r.chunk_id, r.score) for r in results}
        # Seed chunks have higher scores than neighbors
        seed_scores = [r.score for r in results if r.chunk_id in ("c1", "c2")]
        neighbor_scores = [r.score for r in results if r.chunk_id == "c3"]
        assert all(s >= 2.0 for s in seed_scores)
        assert all(s == 1.0 for s in neighbor_scores)

    @pytest.mark.asyncio
    async def test_empty_item_names_raises(self, node):
        state = {
            "rewritten_query": "test",
            "filters": {"item_names": []},
            "top_k": 10,
        }
        with pytest.raises(Exception):
            await node.execute(state)

    @pytest.mark.asyncio
    async def test_exact_then_fuzzy_fallback(self, node):
        # Make exact return empty, fuzzy return results
        node._graph_reader.exact_search = AsyncMock(return_value=[])
        node._graph_reader.fuzzy_search = AsyncMock(return_value=[
            {"name": "模糊匹配实体", "chunk_ids": ["c99"]}
        ])
        node._backfiller.lookup_chunks = AsyncMock(return_value=[
            {"chunk_id": "c99", "content": "fuzzy content", "item_name": "AI", "total_score": 2.0},
        ])

        state = {
            "rewritten_query": "test",
            "filters": {"item_names": ["AI"]},
            "top_k": 10,
        }
        results = await node.execute(state)
        assert len(results) == 1
        assert results[0].chunk_id == "c99"
        node._graph_reader.fuzzy_search.assert_called()
