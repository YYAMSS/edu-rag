"""
Web search fallback node.

Performs a web search (via MCP or similar external service) when
local knowledge base retrieval is insufficient, and returns results
with a ``web_`` prefixed ID format.
"""

from __future__ import annotations

from typing import Any

from app.config import settings
from app.core.exceptions import InvalidQueryError
from app.nodes.base import BaseRetrievalNode, RetrievalResult


class WebSearchNode(BaseRetrievalNode):
    """Web search node that queries an external search service.

    Results are returned with chunk IDs prefixed by ``web_`` so downstream
    consumers can distinguish them from vector / KG results.
    """

    async def execute(self, state: dict[str, Any]) -> list[RetrievalResult]:
        # ── Step 1: Validate parameters ──────────────────────────────────
        rewritten_query: str = state.get("rewritten_query", "")
        if not rewritten_query or not rewritten_query.strip():
            raise InvalidQueryError("rewritten_query must not be empty")

        filters: dict[str, Any] = state.get("filters", {})
        item_names: list[str] = filters.get("item_names", [])

        # ── Step 2: Search via MCP / external service ────────────────────
        raw_results = await self._search_web(rewritten_query, item_names)

        # ── Step 3: Convert to fixed-format RetrievalResult ──────────────
        retrieval_results: list[RetrievalResult] = []
        for i, r in enumerate(raw_results):
            retrieval_results.append(
                RetrievalResult(
                    chunk_id=f"web_{i}",
                    content=r.get("content", r.get("snippet", "")),
                    item_name=r.get("source", "web_search"),
                    score=float(r.get("score", 0.5)),
                )
            )
        return retrieval_results

    async def _search_web(
        self, query: str, item_names: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Execute a web search.

        In production this would talk to an MCP search tool or a configured
        search API.  When no backend is available it returns an empty list.
        """
        # Default: no-op — returns empty results.
        # Override or mock in tests to supply real results.
        base_url = getattr(settings, "WEB_SEARCH_URL", None)
        if not base_url:
            return []

        import httpx

        try:
            async with httpx.AsyncClient(
                timeout=float(settings.LLM_TIMEOUT)
            ) as client:
                response = await client.get(
                    base_url,
                    params={"q": query},
                )
                response.raise_for_status()
                data = response.json()
                return data.get("results", [])
        except Exception:
            return []
