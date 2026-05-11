from dataclasses import dataclass


@dataclass
class WebSearchResult:
    title: str
    snippet: str
    url: str


class WebSearchService:
    """Fallback web search service using MCP."""

    async def search(self, query: str, item_names: list[str] | None = None) -> list[WebSearchResult]:
        """Execute web search via MCP as fallback when knowledge base retrieval is insufficient."""
        try:
            from app.nodes.web_search_node import WebSearchNode

            node = WebSearchNode()
            state = {
                "rewritten_query": query,
                "filters": {"item_names": item_names or []},
                "top_k": 3,
            }
            results = await node.execute(state)
            return [
                WebSearchResult(
                    title=getattr(r, "item_name", "web_search"),
                    snippet=r.content,
                    url=f"web://{r.chunk_id}",
                )
                for r in results
            ]
        except Exception:
            return []
