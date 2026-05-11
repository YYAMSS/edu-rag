"""
Basic vector retrieval node — 6-step hybrid dense+sparse search via Milvus.
"""

from typing import Any

from app.config import settings
from app.core.exceptions import InvalidQueryError, RetrievalError
from app.nodes.base import BaseRetrievalNode, RetrievalResult


class VectorSearchNode(BaseRetrievalNode):
    """Encodes rewritten_query with BGE-M3 and executes Milvus hybrid search.

    Six-step process:
    1. Validate parameters (rewritten_query not empty)
    2. Get BGE-M3 model & Milvus client
    3. Encode rewritten_query -> dense + sparse vectors
    4. Build filter expression for item names (prevent cross-product interference)
    5. Build hybrid search request (dense, sparse, filter_expr, top_k)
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

        # ── Step 2: Get BGE-M3 model & Milvus client ────────────────────
        from app.clients.embedding_client import EmbeddingClient
        from app.clients.milvus_client import MilvusClient

        emb_client = EmbeddingClient()
        model = await emb_client.get_model()

        milvus_client = MilvusClient()
        await milvus_client.get_client()

        # ── Step 3: Encode rewritten_query -> dense + sparse ─────────────
        dense_vec, sparse_vec = await emb_client.encode_query(model, rewritten_query)

        # ── Step 4: Build filter expression ──────────────────────────────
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
            raise RetrievalError(f"Vector search failed: {exc}") from exc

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
