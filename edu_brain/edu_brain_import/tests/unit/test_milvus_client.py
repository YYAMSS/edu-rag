import pytest
from unittest.mock import MagicMock, patch


def test_collection_name():
    from app.clients.milvus_client import MilvusClient
    client = MilvusClient()
    assert client.collection_name == "edu_rag_chunks"
    assert client.host == "localhost"
    assert client.port == 19530
