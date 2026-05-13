from app.db.neo4j_session import get_neo4j_driver, close_neo4j


class Neo4jClient:
    """Thin wrapper around Neo4j driver for KG read operations."""

    async def exact_search(self, item_name: str, entity_name: str) -> list[dict]:
        """Exact entity lookup by item_name and entity_name."""
        try:
            driver = get_neo4j_driver()
            async with driver.session() as session:
                result = await session.run(
                    "MATCH (e:Entity {name: $entity_name})-[r:BELONGS_TO]->(i:Item {name: $item_name}) "
                    "RETURN e, r, i LIMIT 10",
                    entity_name=entity_name, item_name=item_name,
                )
                records = await result.data()
                return records
        except Exception:
            return []

    async def fuzzy_search(self, item_name: str, entity_name: str, top_k: int = 3) -> list[dict]:
        """Fuzzy entity lookup (fallback when exact search returns empty)."""
        try:
            driver = get_neo4j_driver()
            async with driver.session() as session:
                result = await session.run(
                    "MATCH (e:Entity)-[r:BELONGS_TO]->(i:Item {name: $item_name}) "
                    "WHERE e.name CONTAINS $entity_name "
                    "RETURN e, r, i LIMIT $top_k",
                    entity_name=entity_name, item_name=item_name, top_k=top_k,
                )
                records = await result.data()
                return records
        except Exception:
            return []

    async def get_one_hop(self, entity_name: str) -> list[dict]:
        """Retrieve one-hop neighbours for an entity."""
        try:
            driver = get_neo4j_driver()
            async with driver.session() as session:
                result = await session.run(
                    "MATCH (e:Entity {name: $entity_name})-[r]-(neighbor) "
                    "RETURN neighbor, type(r) as relationship LIMIT 20",
                    entity_name=entity_name,
                )
                records = await result.data()
                return records
        except Exception:
            return []

    @staticmethod
    def to_readable_text(results: list[dict]) -> str:
        """Render graph results as human-readable text for an LLM."""
        if not results:
            return ""
        lines = []
        for r in results:
            entity = r.get("e", r.get("entity", {}))
            name = entity.get("name", "") if isinstance(entity, dict) else str(entity)
            lines.append(f"- {name}")
        return "\n".join(lines)


__all__ = ["Neo4jClient", "get_neo4j_driver", "close_neo4j"]
