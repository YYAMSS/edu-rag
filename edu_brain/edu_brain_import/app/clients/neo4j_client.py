from neo4j import AsyncGraphDatabase
from app.config import settings


class Neo4jClient:
    def __init__(self):
        self.driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )

    async def ensure_constraints(self):
        async with self.driver.session() as session:
            try:
                await session.run("CREATE CONSTRAINT course_name IF NOT EXISTS FOR (c:Course) REQUIRE c.name IS UNIQUE")
            except Exception:
                pass
            try:
                await session.run("CREATE CONSTRAINT kp_name IF NOT EXISTS FOR (k:KnowledgePoint) REQUIRE k.name IS UNIQUE")
            except Exception:
                pass

    async def create_entities(self, entities: list[dict]):
        async with self.driver.session() as session:
            for entity in entities:
                await session.run(
                    """
                    MERGE (k:KnowledgePoint {name: $name})
                    MERGE (c:Course {name: $course_name})
                    MERGE (k)-[:BELONGS_TO]->(c)
                    """,
                    name=entity["name"],
                    course_name=entity.get("course_name", "Unknown"),
                )

    async def close(self):
        await self.driver.close()


neo4j_client = Neo4jClient()
