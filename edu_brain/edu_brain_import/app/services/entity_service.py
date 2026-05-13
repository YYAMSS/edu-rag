import json
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from app.clients.neo4j_client import neo4j_client
from app.config import settings


class EntityExtractor:
    @staticmethod
    async def extract_and_store(
        db: AsyncSession,
        document_id: int,
        chunks: list[dict],
    ):
        combined_text = " ".join([c["text"] for c in chunks[:5]])
        prompt = (
            f"Extract knowledge points, concepts, and their relationships from this text.\n"
            f"Return a JSON array of objects with 'name' and 'course_name' fields.\n"
            f"Text: {combined_text[:3000]}\n"
            f"JSON:"
        )
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    f"{settings.LLM_BASE_URL}/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                    json={
                        "model": settings.LLM_MODEL,
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 500,
                        "temperature": 0.3,
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"].strip()
                    try:
                        entities = json.loads(content)
                        await neo4j_client.create_entities(entities)
                    except json.JSONDecodeError:
                        pass
        except Exception:
            pass
