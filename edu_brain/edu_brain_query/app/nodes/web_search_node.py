from app.nodes.base import RetrievalNode
from app.graph.fusion import RetrievalState
from app.clients.search_client import search_client


class WebSearchNode(RetrievalNode):
    async def execute(self, state: RetrievalState) -> RetrievalState:
        try:
            results = await search_client.web_search(state["query"])
            if results:
                state["fusion_inputs"].append(results)
        except Exception:
            pass
        return state
