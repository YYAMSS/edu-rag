import pytest
from app.clients.embedding_client import EmbeddingClient


class TestEmbeddingClient:
    def test_singleton_exists(self):
        from app.clients.embedding_client import embedding_client
        assert embedding_client is not None

    def test_client_has_methods(self):
        client = EmbeddingClient()
        assert hasattr(client, "embed_query")
        assert hasattr(client, "rerank")
