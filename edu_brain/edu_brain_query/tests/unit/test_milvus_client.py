"""
Unit tests for MilvusClient — hybrid search, filter builder.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture
def mock_connections():
    """Prevent real Milvus connections."""
    with patch(
        "app.clients.milvus_client.connections", autospec=True
    ) as conn:
        yield conn


@pytest.fixture
def mock_collection():
    """Return a MagicMock Collection whose .hybrid_search returns usable hits."""
    col = MagicMock(name="Collection")

    # Build a fake hit
    hit = MagicMock()
    hit.id = "507f1f77bcf86cd799439011"
    hit.score = 0.85
    hit.entity.get.side_effect = lambda k: {
        "item_name": "test_item",
        "chunk_text": "hello world",
        "course_name": "CS101",
    }.get(k)

    result_set = MagicMock()
    result_set.__iter__.return_value = [hit]

    col.hybrid_search.return_value = [result_set]
    return col


@pytest.fixture
def client(mock_connections):
    """Provide a fresh MilvusClient with mocked connections."""
    from app.clients.milvus_client import MilvusClient

    c = MilvusClient()
    return c


class TestBuildItemFilter:
    """Tests for the static _build_item_filter helper."""

    def test_single_item(self):
        from app.clients.milvus_client import MilvusClient

        result = MilvusClient._build_item_filter(["doc_a"])
        assert result == 'item_name in ["doc_a"]'

    def test_multiple_items(self):
        from app.clients.milvus_client import MilvusClient

        result = MilvusClient._build_item_filter(["doc_a", "doc_b"])
        assert result == 'item_name in ["doc_a", "doc_b"]'

    def test_escapes_quote_in_name(self):
        from app.clients.milvus_client import MilvusClient

        result = MilvusClient._build_item_filter(['doc"a'])
        assert result == 'item_name in ["doc\\"a"]'

    def test_empty_list(self):
        from app.clients.milvus_client import MilvusClient

        result = MilvusClient._build_item_filter([])
        assert result == "item_name in []"


class TestHybridSearch:
    """Tests for hybrid_search with mocked pymilvus internals."""

    @pytest.mark.asyncio
    async def test_hybrid_search_returns_dicts(self, client, mock_connections, mock_collection):
        """hybrid_search should return a list of dicts with expected keys."""
        with patch(
            "app.clients.milvus_client.Collection",
            return_value=mock_collection,
        ):
            results = await client.hybrid_search(
                collection_name="test_col",
                dense_vector=[0.1] * 1024,
                sparse_vector={i: 0.01 for i in range(100)},
                limit=5,
                output_fields=["item_name", "chunk_text", "course_name"],
            )

        assert isinstance(results, list)
        assert len(results) == 1
        assert results[0]["id"] == "507f1f77bcf86cd799439011"
        assert results[0]["score"] == pytest.approx(1.0)  # normalized
        assert results[0]["item_name"] == "test_item"

    @pytest.mark.asyncio
    async def test_hybrid_search_passes_filter_expr(self, client, mock_connections, mock_collection):
        """The filter_expr should be forwarded to AnnSearchRequest."""
        with patch(
            "app.clients.milvus_client.Collection",
            return_value=mock_collection,
        ):
            from app.clients.milvus_client import AnnSearchRequest

            with patch(
                "app.clients.milvus_client.AnnSearchRequest",
                wraps=AnnSearchRequest,
            ) as mock_req:
                await client.hybrid_search(
                    collection_name="test_col",
                    dense_vector=[0.1] * 1024,
                    sparse_vector={0: 1.0},
                    filter_expr='course_name == "CS101"',
                    limit=5,
                )

        # Both dense and sparse AnnSearchRequest should be created with the expr
        assert mock_req.call_count == 2
        for call_args in mock_req.call_args_list:
            assert call_args[1]["expr"] == 'course_name == "CS101"'

    @pytest.mark.asyncio
    async def test_hybrid_search_uses_weighted_ranker(self, client, mock_connections, mock_collection):
        """Custom rank_params should be passed to WeightedRanker."""
        with patch(
            "app.clients.milvus_client.Collection",
            return_value=mock_collection,
        ):
            from app.clients.milvus_client import WeightedRanker

            with patch(
                "app.clients.milvus_client.WeightedRanker",
                wraps=WeightedRanker,
            ) as mock_ranker:
                await client.hybrid_search(
                    collection_name="test_col",
                    dense_vector=[0.1] * 1024,
                    sparse_vector={0: 1.0},
                    limit=5,
                    rank_params={"weights": [0.7, 0.3]},
                )

        mock_ranker.assert_called_once_with(0.7, 0.3)

    @pytest.mark.asyncio
    async def test_normalize_scores_false(self, client, mock_connections, mock_collection):
        """When normalize_scores=False scores should be raw."""
        with patch(
            "app.clients.milvus_client.Collection",
            return_value=mock_collection,
        ):
            results = await client.hybrid_search(
                collection_name="test_col",
                dense_vector=[0.1] * 1024,
                sparse_vector={0: 1.0},
                limit=5,
                normalize_scores=False,
            )

        assert results[0]["score"] == 0.85

    @pytest.mark.asyncio
    async def test_hybrid_search_no_hits(self, client, mock_connections, mock_collection):
        """Empty result sets should return an empty list."""
        empty_set = MagicMock()
        empty_set.__iter__.return_value = []
        mock_collection.hybrid_search.return_value = [empty_set]

        with patch(
            "app.clients.milvus_client.Collection",
            return_value=mock_collection,
        ):
            results = await client.hybrid_search(
                collection_name="test_col",
                dense_vector=[0.1] * 1024,
                sparse_vector={0: 1.0},
                limit=5,
            )

        assert results == []
