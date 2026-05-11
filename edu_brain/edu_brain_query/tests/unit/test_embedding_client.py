"""
Unit tests for EmbeddingClient — BGE‑M3 dense + sparse encoding.
"""

import numpy as np
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture(autouse=True)
def mock_flag_embedding_import():
    """Prevent the real FlagEmbedding / torch / transformers from being imported."""
    with patch.dict("sys.modules", {
        "FlagEmbedding": MagicMock(),
        "torch": MagicMock(),
        "transformers": MagicMock(),
        "FlagEmbedding.BGEM3FlagModel": MagicMock(),
    }):
        yield


def _make_encode_output(texts=None, return_dense=True, return_sparse=True, **kwargs):
    """Return mock output matching the number of input texts."""
    if texts is None:
        texts = kwargs.get("sentences", kwargs.get("queries", [""]))
    if isinstance(texts, str):
        texts = [texts]
    n = len(texts) if texts else 1
    out = {}
    if return_dense:
        out["dense_vecs"] = np.random.randn(n, 1024).astype(np.float32)
    if return_sparse:
        out["lexical_weights"] = [{0: 0.5, 5: 0.3, 10: 0.2} for _ in range(n)]
    return out


@pytest.fixture
def mock_bge_model():
    """Return a fake BGEM3FlagModel that generates fixed dense + sparse output."""
    model = MagicMock(name="BGEM3FlagModel")
    model.encode.side_effect = _make_encode_output
    return model


@pytest.fixture
def client_with_model(mock_bge_model):
    """Return an EmbeddingClient that has the model already loaded."""
    from app.clients.embedding_client import EmbeddingClient

    c = EmbeddingClient()
    c._model = mock_bge_model
    return c


class TestGetModel:
    """Tests for lazy singleton model loading."""

    @pytest.mark.asyncio
    async def test_get_model_lazy_loads(self):
        """On first call the model should be loaded from FlagEmbedding."""
        from app.clients.embedding_client import EmbeddingClient

        c = EmbeddingClient(model_path="BAAI/bge-m3")
        assert c._model is None

        model = await c.get_model()
        assert model is not None
        assert c._model is model

        # Second call returns cached
        model2 = await c.get_model()
        assert model2 is model


class TestEncodeQuery:
    """Tests for encode_query."""

    def test_returns_dense_sparse(self, client_with_model):
        result = client_with_model.encode_query("hello world")
        assert "dense" in result
        assert "sparse" in result
        assert isinstance(result["dense"], list)
        assert len(result["dense"]) == 1024
        assert isinstance(result["sparse"], dict)
        assert all(isinstance(k, int) for k in result["sparse"].keys())
        assert all(isinstance(v, float) for v in result["sparse"].values())

    def test_dense_only(self, client_with_model):
        result = client_with_model.encode_query(
            "hello", return_dense=True, return_sparse=False
        )
        assert "dense" in result
        assert "sparse" not in result

    def test_sparse_only(self, client_with_model):
        result = client_with_model.encode_query(
            "hello", return_dense=False, return_sparse=True
        )
        assert "sparse" in result
        assert "dense" not in result

    def test_raises_when_model_not_loaded(self):
        from app.clients.embedding_client import EmbeddingClient

        c = EmbeddingClient()
        with pytest.raises(RuntimeError, match="Model not loaded"):
            c.encode_query("hello")


class TestEncodeBatch:
    """Tests for encode_batch."""

    def test_batch_returns_list_of_dicts(self, client_with_model):
        texts = ["text one", "text two", "text three"]
        results = client_with_model.encode_batch(texts)
        assert len(results) == 3
        for r in results:
            assert "dense" in r
            assert "sparse" in r
            assert len(r["dense"]) == 1024
            assert isinstance(r["sparse"], dict)

    def test_batch_with_dense_only(self, client_with_model):
        texts = ["a", "b"]
        results = client_with_model.encode_batch(
            texts, return_dense=True, return_sparse=False
        )
        assert len(results) == 2
        for r in results:
            assert "dense" in r
            assert "sparse" not in r

    def test_batch_splits_large_input(self, client_with_model):
        """A batch larger than 32 should be split into sub‑batches."""
        texts = [f"text {i}" for i in range(50)]
        results = client_with_model.encode_batch(texts)
        assert len(results) == 50
        # encode should have been called multiple times
        assert client_with_model._model.encode.call_count >= 2

    def test_empty_batch(self, client_with_model):
        results = client_with_model.encode_batch([])
        assert results == []

    def test_batch_raises_when_model_not_loaded(self):
        from app.clients.embedding_client import EmbeddingClient

        c = EmbeddingClient()
        with pytest.raises(RuntimeError, match="Model not loaded"):
            c.encode_batch(["hello"])
