class WebSearchService:
    """Fallback web search service stub."""

    async def search(self, query: str, item_names: list[str] | None = None) -> list[dict]:
        """Execute web search as fallback when knowledge base retrieval is insufficient.

        In production, this would call an external search API.
        """
        return []
