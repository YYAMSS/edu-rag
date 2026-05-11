"""
Unit tests for Neo4jClient — exact/fuzzy search, one‑hop, readable text.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture
def mock_neo4j_driver():
    """Return a mocked AsyncGraphDatabase.driver that yields a session."""
    driver = MagicMock(name="driver")

    async def mock_execute(query, **params):
        return [], None, None

    driver.execute_query = mock_execute
    return driver


@pytest.fixture
def client():
    """Return a Neo4jClient with the driver mocked."""
    with patch(
        "app.clients.neo4j_client.AsyncGraphDatabase", autospec=True
    ) as mock_db:
        mock_db.driver.return_value = MagicMock()
        from app.clients.neo4j_client import Neo4jClient

        c = Neo4jClient()
        yield c, mock_db


class TestExactSearch:
    """exact_search MATCH … WHERE … RETURN e"""

    @pytest.mark.asyncio
    async def test_returns_entity_dicts(self, client):
        c, mock_db = client
        # Build a fake record
        entity_data = {"name": "EntityA", "item_name": "doc_1", "type": "Concept"}
        record = MagicMock()
        record.__getitem__.side_effect = lambda k: entity_data if k == "e" else entity_data[k]

        driver = mock_db.driver.return_value
        driver.execute_query = AsyncMock(
            return_value=([record], None, None)
        )

        results = await c.exact_search("doc_1", "EntityA")
        assert len(results) == 1
        assert results[0]["name"] == "EntityA"
        assert results[0]["item_name"] == "doc_1"
        assert results[0]["type"] == "Concept"

    @pytest.mark.asyncio
    async def test_empty_result(self, client):
        c, mock_db = client
        driver = mock_db.driver.return_value
        driver.execute_query = AsyncMock(return_value=([], None, None))

        results = await c.exact_search("missing", "NoEntity")
        assert results == []


class TestFuzzySearch:
    """fuzzy_search uses CONTAINS and LIMIT."""

    @pytest.mark.asyncio
    async def test_uses_contains_and_limit(self, client):
        c, mock_db = client
        driver = mock_db.driver.return_value

        ea = {"name": "EntityA"}
        eb = {"name": "EntityB"}
        rec_a = MagicMock()
        rec_a.__getitem__.side_effect = lambda k: ea if k == "e" else ea[k]
        rec_b = MagicMock()
        rec_b.__getitem__.side_effect = lambda k: eb if k == "e" else eb[k]

        driver.execute_query = AsyncMock(
            return_value=([rec_a, rec_b], None, None)
        )

        results = await c.fuzzy_search("doc", "Ent", top_k=2)
        assert len(results) == 2
        assert results[0]["name"] == "EntityA"
        assert results[1]["name"] == "EntityB"

        # Verify CONTAINS was used
        call_args = driver.execute_query.call_args
        query_str = call_args[0][0]
        assert "CONTAINS" in query_str
        assert "LIMIT $top_k" in query_str

    @pytest.mark.asyncio
    async def test_fuzzy_search_empty(self, client):
        c, mock_db = client
        driver = mock_db.driver.return_value
        driver.execute_query = AsyncMock(return_value=([], None, None))

        results = await c.fuzzy_search("doc", "Ent")
        assert results == []


class TestGetOneHop:
    """get_one_hop traverses neighbours."""

    @pytest.mark.asyncio
    async def test_returns_neighbor_and_relation(self, client):
        c, mock_db = client
        driver = mock_db.driver.return_value

        record = MagicMock()
        record.__getitem__.side_effect = lambda k: {
            "neighbor": {"name": "EntityB", "type": "Topic"},
            "r": {"type": "RELATES_TO", "weight": 0.9},
        }[k]

        driver.execute_query = AsyncMock(
            return_value=([record], None, None)
        )

        results = await c.get_one_hop("EntityA")
        assert len(results) == 1
        assert results[0]["neighbor"]["name"] == "EntityB"
        assert results[0]["relation"]["type"] == "RELATES_TO"

    @pytest.mark.asyncio
    async def test_get_one_hop_no_neighbors(self, client):
        c, mock_db = client
        driver = mock_db.driver.return_value
        driver.execute_query = AsyncMock(return_value=([], None, None))

        results = await c.get_one_hop("LonelyEntity")
        assert results == []


class TestToReadableText:
    """Convert graph results to human-readable strings."""

    def test_exact_fuzzy_result_format(self):
        from app.clients.neo4j_client import Neo4jClient

        results = [
            {"name": "EntityA", "item_name": "doc_1", "type": "Concept"},
        ]
        text = Neo4jClient.to_readable_text(results)
        assert "EntityA" in text
        assert "doc_1" in text
        assert "type=Concept" in text

    def test_one_hop_result_format(self):
        from app.clients.neo4j_client import Neo4jClient

        results = [
            {
                "neighbor": {"name": "EntityB", "type": "Topic"},
                "relation": {"type": "RELATES_TO", "weight": 0.9},
            }
        ]
        text = Neo4jClient.to_readable_text(results)
        assert "EntityB" in text
        assert "RELATES_TO" in text

    def test_empty_results(self):
        from app.clients.neo4j_client import Neo4jClient

        text = Neo4jClient.to_readable_text([])
        assert "No related entities found." in text

    def test_multiple_results_numbering(self):
        from app.clients.neo4j_client import Neo4jClient

        results = [
            {"name": "EntityA", "item_name": "d1"},
            {"name": "EntityB", "item_name": "d2"},
        ]
        text = Neo4jClient.to_readable_text(results)
        assert "1." in text
        assert "2." in text
