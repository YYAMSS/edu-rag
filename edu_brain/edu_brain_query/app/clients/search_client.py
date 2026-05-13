"""
Web search client stub — external search fallback placeholder.
"""


class SearchClient:
    """Lightweight web-search client stub."""

    async def web_search(self, query: str, top_n: int = 3) -> list[dict]:
        """Perform a web search and return the top-n results.

        Returns:
            list[dict]: Each dict has keys ``title``, ``snippet``, and ``url``.
        """
        return []


search_client = SearchClient()
