"""
Graph reader — thin wrapper around Neo4jClient for the KG search node.

Provides exact search + fuzzy fallback, one-hop neighbour traversal,
and result-to-text formatting.
"""

from app.clients.neo4j_client import Neo4jClient


class GraphReader:
    """Wraps Neo4jClient with the interface expected by ``KgSearchNode``."""

    def __init__(self) -> None:
        self._client = Neo4jClient()

    # ── Delegating read methods ──────────────────────────────────────────

    async def exact_search(
        self, item_name: str, entity_name: str
    ) -> list[dict]:
        """Exact entity lookup by *item_name* and *entity_name*."""
        return await self._client.exact_search(item_name, entity_name)

    async def fuzzy_search(
        self, item_name: str, entity_name: str, top_k: int = 3
    ) -> list[dict]:
        """Fuzzy entity lookup (fallback when exact search returns empty)."""
        return await self._client.fuzzy_search(item_name, entity_name, top_k)

    async def get_one_hop(self, entity_name: str) -> list[dict]:
        """Retrieve one-hop neighbours for *entity_name*."""
        return await self._client.get_one_hop(entity_name)

    @staticmethod
    def to_readable_text(results: list[dict]) -> str:
        """Render graph results as human-readable text for an LLM."""
        return Neo4jClient.to_readable_text(results)
