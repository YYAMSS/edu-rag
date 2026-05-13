import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.graph.fusion import RetrievalState


class TestKGSearchNode:
    @pytest.fixture
    def mock_components(self):
        extractor = MagicMock()
        extractor.extract = AsyncMock(return_value=["RAG", "Embedding"])

        aligner = MagicMock()
        aligner.align = AsyncMock(return_value=["检索增强生成", "嵌入向量"])

        graph_reader = MagicMock()
        graph_reader.exact_search = AsyncMock(return_value=[
            {"name": "检索增强生成", "chunk_id": "c1"}
        ])
        graph_reader.fuzzy_search = AsyncMock(return_value=[])
        graph_reader.get_one_hop = AsyncMock(return_value=[
            {"name": "向量检索", "chunk_id": "c3"}
        ])

        backfiller = MagicMock()
        backfiller.lookup_chunks = AsyncMock(return_value=[
            {"chunk_id": "c1", "content": "RAG chunk", "item_name": "AI", "total_score": 2.0},
            {"chunk_id": "c3", "content": "vector chunk", "item_name": "AI", "total_score": 1.0},
        ])

        return MagicMock(
            extractor=extractor,
            aligner=aligner,
            graph_reader=graph_reader,
            backfiller=backfiller,
        )

    @pytest.fixture
    def base_state(self) -> RetrievalState:
        return {
            "query": "什么是RAG？",
            "mode": "knowledge_qa",
            "session_id": None,
            "filters": {"item_names": ["AI知识库"]},
            "fusion_inputs": [],
            "fused_results": [],
            "reranked_results": [],
            "source_type": "",
            "citations": [],
            "error": "",
        }

    @pytest.mark.asyncio
    async def test_execute_full_pipeline(self, mock_components, base_state):
        from app.nodes.kg_search_node import KGSearchNode
        node = KGSearchNode()
        node._extractor = mock_components.extractor
        node._aligner = mock_components.aligner
        node._graph_reader = mock_components.graph_reader
        node._backfiller = mock_components.backfiller

        result = await node.execute(base_state)
        assert len(result["fusion_inputs"]) == 1
        assert len(result["fusion_inputs"][0]) == 2

    @pytest.mark.asyncio
    async def test_extracts_and_aligns_entities(self, mock_components, base_state):
        from app.nodes.kg_search_node import KGSearchNode
        node = KGSearchNode()
        node._extractor = mock_components.extractor
        node._aligner = mock_components.aligner
        node._graph_reader = mock_components.graph_reader
        node._backfiller = mock_components.backfiller

        await node.execute(base_state)
        node._extractor.extract.assert_called_once()
        node._aligner.align.assert_called_once()

    @pytest.mark.asyncio
    async def test_handles_empty_item_names(self, mock_components, base_state):
        from app.nodes.kg_search_node import KGSearchNode
        node = KGSearchNode()
        node._extractor = mock_components.extractor
        node._aligner = mock_components.aligner
        node._graph_reader = mock_components.graph_reader
        node._backfiller = mock_components.backfiller

        base_state["filters"] = {"item_names": []}
        result = await node.execute(base_state)
        # Should not raise, should return state gracefully
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_exact_then_fuzzy_fallback(self, mock_components, base_state):
        from app.nodes.kg_search_node import KGSearchNode
        node = KGSearchNode()
        node._extractor = mock_components.extractor
        node._aligner = mock_components.aligner
        node._graph_reader = mock_components.graph_reader
        node._backfiller = mock_components.backfiller

        node._graph_reader.exact_search = AsyncMock(return_value=[])
        node._graph_reader.fuzzy_search = AsyncMock(return_value=[
            {"name": "模糊匹配实体", "chunk_id": "c99"}
        ])
        node._backfiller.lookup_chunks = AsyncMock(return_value=[
            {"chunk_id": "c99", "content": "fuzzy content", "item_name": "AI", "total_score": 2.0},
        ])

        result = await node.execute(base_state)
        assert len(result["fusion_inputs"]) == 1
        assert result["fusion_inputs"][0][0]["chunk_id"] == "c99"
        node._graph_reader.fuzzy_search.assert_called()

    @pytest.mark.asyncio
    async def test_fails_gracefully_on_error(self, base_state):
        from app.nodes.kg_search_node import KGSearchNode
        node = KGSearchNode()
        node._extractor = MagicMock()
        node._extractor.extract = AsyncMock(side_effect=Exception("LLM down"))

        # Should not raise, should return state unchanged
        result = await node.execute(base_state)
        assert result["fusion_inputs"] == []
