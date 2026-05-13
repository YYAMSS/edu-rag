import pytest
from app.clients.neo4j_client import Neo4jClient


class TestNeo4jClient:
    def test_client_instantiation(self):
        client = Neo4jClient()
        assert client is not None

    def test_has_search_methods(self):
        client = Neo4jClient()
        assert hasattr(client, "exact_search")
        assert hasattr(client, "fuzzy_search")
        assert hasattr(client, "get_one_hop")
        assert hasattr(client, "to_readable_text")
