"""
Neo4j knowledge‑graph client — read‑only entity lookups & graph traversal.
"""

from neo4j import AsyncGraphDatabase

from app.config import settings


class Neo4jClient:
    """Async wrapper around the Neo4j driver for KG retrieval."""

    def __init__(self):
        self._driver = None

    async def _get_driver(self):
        if self._driver is None:
            self._driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
            )
        return self._driver

    async def close(self):
        if self._driver:
            await self._driver.close()
            self._driver = None

    async def exact_search(self, item_name: str, entity_name: str) -> list[dict]:
        """Find an entity by exact *item_name* and *entity_name* match.

        Returns a list of dicts with the entity properties.
        """
        driver = await self._get_driver()
        records, _, _ = await driver.execute_query(
            "MATCH (e:Entity {name: $entity_name}) "
            "WHERE e.item_name = $item_name "
            "RETURN e",
            item_name=item_name,
            entity_name=entity_name,
        )
        return [dict(record["e"]) for record in records]

    async def fuzzy_search(
        self, item_name: str, entity_name: str, top_k: int = 3
    ) -> list[dict]:
        """Fuzzy entity search using CONTAINS on *item_name*.

        Returns up to *top_k* matching entities.
        """
        driver = await self._get_driver()
        records, _, _ = await driver.execute_query(
            "MATCH (e:Entity) "
            "WHERE e.item_name CONTAINS $item_name "
            "AND e.name CONTAINS $entity_name "
            "RETURN e "
            "LIMIT $top_k",
            item_name=item_name,
            entity_name=entity_name,
            top_k=top_k,
        )
        return [dict(record["e"]) for record in records]

    async def get_one_hop(self, entity_name: str) -> list[dict]:
        """Traverse one‑hop neighbours of a given entity.

        Returns a list of dicts with keys ``neighbor`` and ``relation``.
        """
        driver = await self._get_driver()
        records, _, _ = await driver.execute_query(
            "MATCH (e:Entity {name: $name})-[r:RELATES_TO]-(neighbor:Entity) "
            "RETURN neighbor, r",
            name=entity_name,
        )
        results: list[dict] = []
        for record in records:
            neighbor = dict(record["neighbor"])
            rel = dict(record["r"])
            results.append({"neighbor": neighbor, "relation": rel})
        return results

    @staticmethod
    def to_readable_text(results: list[dict]) -> str:
        """Convert graph query results into human‑readable text for an LLM."""
        if not results:
            return "No related entities found."

        lines: list[str] = []
        for i, item in enumerate(results):
            # Exact / fuzzy search results
            if "name" in item:
                name = item.get("name", "N/A")
                item_name = item.get("item_name", "")
                props = ", ".join(
                    f"{k}={v}"
                    for k, v in item.items()
                    if k not in ("name", "item_name")
                )
                line = f"{i + 1}. {name}"
                if item_name:
                    line += f" (source: {item_name})"
                if props:
                    line += f" [{props}]"
                lines.append(line)

            # One‑hop results
            elif "neighbor" in item:
                neighbor = item.get("neighbor", {})
                relation = item.get("relation", {})
                neighbor_name = neighbor.get("name", "N/A")
                rel_type = relation.get("type", relation.get("name", "RELATES_TO"))
                lines.append(
                    f"{i + 1}. {neighbor_name} —[{rel_type}]—> (target entity)"
                )

        return "\n".join(lines)
