from app.graph.retrieval_graph import retrieval_graph
from app.graph.fusion import RetrievalState


class RetrievalService:
    @staticmethod
    async def retrieve(query: str, mode: str = "knowledge_qa", filters: dict | None = None, session_id: str | None = None) -> RetrievalState:
        state: RetrievalState = {
            "query": query,
            "mode": mode,
            "session_id": session_id,
            "filters": filters,
            "fusion_inputs": [],
            "fused_results": [],
            "reranked_results": [],
            "source_type": "",
            "citations": [],
            "error": "",
        }
        result = await retrieval_graph.ainvoke(state)
        return result
