"""
Entity extractor -- uses LLM to extract key entities / concepts from a query.
"""

import httpx
from app.config import settings

ENTITY_EXTRACTION_SYSTEM = (
    "You are an entity extraction system. "
    "Extract key entities, concepts, and technical terms from the user's query. "
    "Return ONLY a comma-separated list of entities, nothing else."
)

ENTITY_EXTRACTION_TEMPLATE = "Extract the key entities from this query: {query}"


class EntityExtractor:
    """Uses an LLM to extract named entities / concepts from a natural-language query."""

    async def extract(self, query: str) -> list[str]:
        if not query or not query.strip():
            return []

        try:
            async with httpx.AsyncClient(timeout=float(settings.LLM_TIMEOUT)) as client:
                response = await client.post(
                    f"{settings.LLM_BASE_URL}/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.LLM_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.LLM_MODEL,
                        "max_tokens": 512,
                        "temperature": 0.1,
                        "messages": [
                            {"role": "system", "content": ENTITY_EXTRACTION_SYSTEM},
                            {"role": "user", "content": ENTITY_EXTRACTION_TEMPLATE.format(query=query)},
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                text = data["choices"][0]["message"]["content"].strip()
                entities = [e.strip() for e in text.split(",") if e.strip()]
                return entities
        except Exception:
            return []
