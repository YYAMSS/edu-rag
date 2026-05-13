from langgraph.graph import StateGraph, END
from app.graph.fusion import RetrievalState, reciprocal_rank_fusion
from app.nodes.vector_search_node import VectorSearchNode
from app.nodes.hyde_search_node import HyDESearchNode
from app.nodes.kg_search_node import KGSearchNode
from app.nodes.web_search_node import WebSearchNode


async def vector_search(state: RetrievalState) -> RetrievalState:
    node = VectorSearchNode()
    return await node.execute(state)


async def hyde_search(state: RetrievalState) -> RetrievalState:
    node = HyDESearchNode()
    return await node.execute(state)


async def kg_search(state: RetrievalState) -> RetrievalState:
    node = KGSearchNode()
    return await node.execute(state)


async def web_search(state: RetrievalState) -> RetrievalState:
    node = WebSearchNode()
    return await node.execute(state)


async def fusion_node(state: RetrievalState) -> RetrievalState:
    fused = reciprocal_rank_fusion(
        state["fusion_inputs"],
        k=60, top_n=20,
    )
    state["fused_results"] = fused
    state["source_type"] = "hybrid"
    return state


def build_retrieval_graph() -> StateGraph:
    workflow = StateGraph(RetrievalState)
    workflow.add_node("vector_search", vector_search)
    workflow.add_node("hyde_search", hyde_search)
    workflow.add_node("kg_search", kg_search)
    workflow.add_node("web_search", web_search)
    workflow.add_node("fusion", fusion_node)

    workflow.set_entry_point("vector_search")
    workflow.add_edge("vector_search", "hyde_search")
    workflow.add_edge("hyde_search", "kg_search")
    workflow.add_edge("kg_search", "web_search")
    workflow.add_edge("web_search", "fusion")
    workflow.add_edge("fusion", END)

    return workflow.compile()


retrieval_graph = build_retrieval_graph()
