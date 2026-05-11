"""
Entity extractor — uses LLM to extract key entities / concepts from a query.
"""

import httpx

from app.config import settings
from app.core.exceptions import LLMCallError

# ── Extraction prompts ──────────────────────────────────────────────────────

ENTITY_EXTRACTION_SYSTEM = (
    "You are an entity extraction system. "
    "Extract key entities, concepts, and technical terms from the user's query. "
    "Return ONLY a comma-separated list of entities, nothing else. "
    "Do not include explanations, numbering, or extra text."
)

ENTITY_EXTRACTION_TEMPLATE = (
    "Extract the key entities from this query: {query}"
)


class EntityExtractor:
    """Uses an LLM to extract named entities / concepts from a natural-language
    query so they can be matched against the knowledge graph."""

    async def extract(self, query: str) -> list[str]:
        """Extract entities from *query*.

        Returns an empty list when *query* is empty or whitespace-only.
        """
        if not query or not query.strip():
            return []

        try:
            async with httpx.AsyncClient(
                timeout=float(settings.LLM_TIMEOUT)
            ) as client:
                response = await client.post(
                    f"{settings.LLM_BASE_URL}/v1/messages",
                    headers={
                        "x-api-key": settings.LLM_API_KEY,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": settings.LLM_MODEL,
                        "max_tokens": 512,
                        "temperature": 0.1,
                        "system": ENTITY_EXTRACTION_SYSTEM,
                        "messages": [
                            {
                                "role": "user",
                                "content": ENTITY_EXTRACTION_TEMPLATE.format(
                                    query=query
                                ),
                            }
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                text: str = data["content"][0]["text"].strip()

                # Parse comma-separated list
                entities = [
                    e.strip() for e in text.split(",") if e.strip()
                ]
                return entities

        except httpx.HTTPError as exc:
            raise LLMCallError(
                f"Entity extraction failed: {exc}"
            ) from exc
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMCallError(
                f"Unexpected LLM response format during extraction: {exc}"
            ) from exc
