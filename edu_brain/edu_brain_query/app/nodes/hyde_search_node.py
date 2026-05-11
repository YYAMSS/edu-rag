"""
Hypothetical Document Embedding (HyDE) retrieval node.

Generates a hypothetical answer via LLM, concatenates it with the original
query, encodes the combined text, and performs hybrid search.
"""

from typing import Any

import httpx

from app.config import settings
from app.core.exceptions import InvalidQueryError, LLMCallError, RetrievalError
from app.nodes.base import BaseRetrievalNode, RetrievalResult

# ── HyDE prompt templates ──────────────────────────────────────────────────

HYDE_SYSTEM_PROMPT = (
    "You are a helpful educational assistant. Given a question, "
    "write a detailed hypothetical document passage that could answer "
    "the question. Write in Chinese if the question is in Chinese, "
    "otherwise write in English."
)

HYDE_USER_TEMPLATE = (
    "Question: {question}\n\n"
    "Please write a passage that answers this question:"
)


class HydeSearchNode(BaseRetrievalNode):
    """HyDE (Hypothetical Document Embedding) retrieval node.

    Six-step process:
    1. Validate parameters
    2. Generate hypothetical document via LLM (HYDE prompt)
    3. Concatenate rewritten_query + hypothetical_answer -> BGE-M3 encode
    4. Get valid item names from filters
    5. Build hybrid search request
    6. Execute Milvus hybrid_search -> return RetrievalResult list
    """

    async def execute(self, state: dict[str, Any]) -> list[RetrievalResult]:
        # ── Step 1: Validate parameters ──────────────────────────────────
        rewritten_query: str = state.get("rewritten_query", "")
        if not rewritten_query or not rewritten_query.strip():
            raise InvalidQueryError("rewritten_query must not be empty")

        filters: dict[str, Any] = state.get("filters", {})
        item_names: list[str] = filters.get("item_names", [])
        top_k: int = state.get("top_k", settings.HYBRID_SEARCH_TOP_K)

        # ── Step 2: Generate hypothetical document via LLM ───────────────
        hypothetical_answer = await self._generate_hypothetical_document(
            rewritten_query
        )

        # ── Step 3: Concatenate & encode ────────────────────────────────
        combined_query = f"{rewritten_query}\n{hypothetical_answer}"

        from app.clients.embedding_client import EmbeddingClient
        from app.clients.milvus_client import MilvusClient

        emb_client = EmbeddingClient()
        model = await emb_client.get_model()
        dense_vec, sparse_vec = await emb_client.encode_query(model, combined_query)

        milvus_client = MilvusClient()
        await milvus_client.get_client()

        # ── Step 4: Build filter ────────────────────────────────────────
        filter_expr: str | None = None
        if item_names:
            filter_expr = MilvusClient._build_item_filter(item_names)

        # ── Steps 5 & 6: Execute hybrid search ──────────────────────────
        try:
            results = await milvus_client.hybrid_search(
                collection_name="chunks",
                dense_vector=dense_vec,
                sparse_vector=sparse_vec,
                filter_expr=filter_expr,
                limit=top_k,
            )
        except Exception as exc:
            raise RetrievalError(f"HyDE search failed: {exc}") from exc

        # ── Convert to RetrievalResult list ─────────────────────────────
        return [
            RetrievalResult(
                chunk_id=(
                    r.get("chunk_id")
                    or r.get("milvus_id")
                    or r.get("id", "")
                ),
                content=r.get("chunk_text") or r.get("content", ""),
                item_name=r.get("item_name", ""),
                score=r.get("score", 0.0),
            )
            for r in results
        ]

    async def _generate_hypothetical_document(self, query: str) -> str:
        """Call the LLM (Moonshot / Anthropic-compatible API) to produce
        a hypothetical answer document for the given query."""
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
                        "max_tokens": settings.LLM_MAX_TOKENS,
                        "temperature": settings.LLM_TEMPERATURE,
                        "system": HYDE_SYSTEM_PROMPT,
                        "messages": [
                            {
                                "role": "user",
                                "content": HYDE_USER_TEMPLATE.format(
                                    question=query
                                ),
                            }
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data["content"][0]["text"]
        except httpx.HTTPError as exc:
            raise LLMCallError(
                f"LLM call failed during HyDE generation: {exc}"
            ) from exc
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMCallError(
                f"Unexpected LLM response format: {exc}"
            ) from exc
