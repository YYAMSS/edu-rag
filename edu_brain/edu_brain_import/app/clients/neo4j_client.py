from neo4j import AsyncGraphDatabase, AsyncDriver

from app.config import settings


class Neo4jClient:
    def __init__(self):
        self._driver: AsyncDriver | None = None

    @property
    def driver(self) -> AsyncDriver:
        if self._driver is None:
            self._driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
            )
        return self._driver

    async def ensure_constraints(self):
        async with self.driver.session() as session:
            await session.run(
                "CREATE CONSTRAINT entity_name_unique IF NOT EXISTS "
                "FOR (e:Entity) REQUIRE e.name IS UNIQUE"
            )

    async def upsert_entity(self, entity_id: str, name: str, etype: str,
                            chunk_id: str, doc_id: str, item_name: str):
        async with self.driver.session() as session:
            await session.run("""
                MERGE (e:Entity {name: $name})
                ON CREATE SET
                    e.entity_id = $entity_id,
                    e.type = $type,
                    e.chunk_ids = [$chunk_id],
                    e.doc_id = $doc_id,
                    e.item_name = $item_name
                ON MATCH SET
                    e.chunk_ids = CASE
                        WHEN $chunk_id IN e.chunk_ids THEN e.chunk_ids
                        ELSE e.chunk_ids + $chunk_id
                    END
            """, entity_id=entity_id, name=name, type=etype,
                 chunk_id=chunk_id, doc_id=doc_id, item_name=item_name)

    async def create_relation(self, from_name: str, to_name: str,
                              rel_type: str, description: str = ""):
        async with self.driver.session() as session:
            await session.run("""
                MATCH (a:Entity {name: $from_name})
                MATCH (b:Entity {name: $to_name})
                MERGE (a)-[r:RELATES_TO {relation_type: $rel_type}]->(b)
                ON CREATE SET r.description = $description
            """, from_name=from_name, to_name=to_name,
                 rel_type=rel_type, description=description)

    async def execute_write_batch(self, queries: list[tuple[str, dict]]):
        async with self.driver.session() as session:
            for query, params in queries:
                await session.run(query, **params)

    async def close(self):
        if self._driver:
            await self._driver.close()


neo4j_client = Neo4jClient()
