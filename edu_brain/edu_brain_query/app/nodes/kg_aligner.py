"""
Entity aligner — maps colloquial entity names to standard graph entity names.

Uses an LLM to normalise user-facing terms (e.g. “ML” → “Machine Learning”)
so they match the canonical entity names stored in the knowledge graph.
"""

import httpx

from app.config import settings
from app.core.exceptions import LLMCallError

# ── Alignment prompts ───────────────────────────────────────────────────────

ENTITY_ALIGNMENT_SYSTEM = (
    "You are an entity alignment system. "
    "Given a list of colloquial entity names, map each to its most likely "
    "standard entity name as it would appear in a knowledge graph. "
    "If an entity is already standard, keep it unchanged. "
    "Return ONLY a comma-separated list of aligned entity names, "
    "in the same order as the input, nothing else."
)

ENTITY_ALIGNMENT_TEMPLATE = (
    "Align these entities to standard knowledge graph names: {entities}"
)


class EntityAligner:
    """Aligns colloquial / abbreviated entity names to canonical graph names
    using an LLM."""

    async def align(self, entities: list[str]) -> list[str]:
        """Return aligned entity names in the same order as *entities*.

        When *entities* is empty, returns an empty list immediately without
        calling the LLM.
        """
        if not entities:
            return []

        entities_str = ", ".join(entities)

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
                        "system": ENTITY_ALIGNMENT_SYSTEM,
                        "messages": [
                            {
                                "role": "user",
                                "content": ENTITY_ALIGNMENT_TEMPLATE.format(
                                    entities=entities_str
                                ),
                            }
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                text: str = data["content"][0]["text"].strip()

                aligned = [
                    e.strip() for e in text.split(",") if e.strip()
                ]

                # Guard: fill missing slots with originals, trim extras
                while len(aligned) < len(entities):
                    aligned.append(entities[len(aligned)])
                return aligned[: len(entities)]

        except httpx.HTTPError as exc:
            raise LLMCallError(
                f"Entity alignment failed: {exc}"
            ) from exc
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMCallError(
                f"Unexpected LLM response format during alignment: {exc}"
            ) from exc
