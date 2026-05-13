import pytest
from unittest.mock import patch, MagicMock
from app.clients.milvus_client import MilvusClient


class TestMilvusClient:
    def test_client_config(self):
        client = MilvusClient()
        assert client.collection_name == "edu_rag_chunks"
        assert client.host == "localhost"
        assert client.port == 19530

    @patch("app.clients.milvus_client.connections")
    @patch("app.clients.milvus_client.Collection")
    def test_search(self, mock_collection, mock_connections):
        mock_col = MagicMock()
        mock_collection.return_value = mock_col
        mock_col.hybrid_search.return_value = [[]]
        client = MilvusClient()
        result = client.search([0.1] * 1024, {"token": 0.5}, top_k=5)
        assert result == [[]]
