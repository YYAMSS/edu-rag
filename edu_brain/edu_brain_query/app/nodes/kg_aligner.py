"""
Entity aligner -- maps colloquial entity names to standard graph entity names.
"""

import httpx
from app.config import settings

ENTITY_ALIGNMENT_SYSTEM = (
    "You are an entity alignment system. "
    "Given a list of colloquial entity names, map each to its most likely "
    "standard entity name as it would appear in a knowledge graph. "
    "If an entity is already standard, keep it unchanged. "
    "Return ONLY a comma-separated list of aligned entity names, "
    "in the same order as the input, nothing else."
)

ENTITY_ALIGNMENT_TEMPLATE = "Align these entities to standard knowledge graph names: {entities}"


class EntityAligner:
    """Aligns colloquial / abbreviated entity names to canonical graph names using an LLM."""

    async def align(self, entities: list[str]) -> list[str]:
        if not entities:
            return []

        entities_str = ", ".join(entities)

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
                            {"role": "system", "content": ENTITY_ALIGNMENT_SYSTEM},
                            {"role": "user", "content": ENTITY_ALIGNMENT_TEMPLATE.format(entities=entities_str)},
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                text = data["choices"][0]["message"]["content"].strip()
                aligned = [e.strip() for e in text.split(",") if e.strip()]
                while len(aligned) < len(entities):
                    aligned.append(entities[len(aligned)])
                return aligned[:len(entities)]
        except Exception:
            return entities
