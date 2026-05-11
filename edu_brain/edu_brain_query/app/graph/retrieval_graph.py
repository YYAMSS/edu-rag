from typing import TypedDict

from langgraph.graph import END, StateGraph


class RetrievalState(TypedDict, total=False):
    """State carried through the multi-path retrieval workflow."""

    rewritten_query: str
    filters: dict
    top_k: int

    # Per-path results
    vector_results: list
    hyde_results: list
    kg_results: list
    web_results: list

    # Post-fusion
    fused_results: list
    reranked_results: list


def _resolve_node(node_name: str):
    """Lazy-import a node class by name to avoid circular imports."""
    if node_name == "vector_search":
        from app.nodes.vector_search_node import VectorSearchNode
        return VectorSearchNode()
    elif node_name == "hyde_search":
        from app.nodes.hyde_search_node import HydeSearchNode
        return HydeSearchNode()
    elif node_name == "kg_search":
        from app.nodes.kg_search_node import KgSearchNode
        return KgSearchNode()
    else:
        raise ValueError(f"Unknown node: {node_name}")


async def _run_vector_search(state: RetrievalState) -> dict:
    node = _resolve_node("vector_search")
    results = await node.execute(state)
    return {"vector_results": results}


async def _run_hyde_search(state: RetrievalState) -> dict:
    node = _resolve_node("hyde_search")
    results = await node.execute(state)
    return {"hyde_results": results}


async def _run_kg_search(state: RetrievalState) -> dict:
    node = _resolve_node("kg_search")
    results = await node.execute(state)
    return {"kg_results": results}


async def _join_and_fuse(state: RetrievalState) -> dict:
    from app.graph.fusion import reciprocal_rank_fusion

    vector_results = state.get("vector_results", [])
    hyde_results = state.get("hyde_results", [])
    kg_results = state.get("kg_results", [])

    fused = reciprocal_rank_fusion(vector_results, hyde_results, kg_results)
    return {"fused_results": fused}


def build_retrieval_graph() -> StateGraph:
    """Build the multi-path retrieval LangGraph workflow.

    Three retrieval nodes run in parallel:
      vector_search ──┐
      hyde_search   ──┼──▶ join_and_fuse ──▶ END
      kg_search     ──┘
    """
    graph = StateGraph(RetrievalState)

    graph.add_node("vector_search", _run_vector_search)
    graph.add_node("hyde_search", _run_hyde_search)
    graph.add_node("kg_search", _run_kg_search)
    graph.add_node("join_and_fuse", _join_and_fuse)

    # Three parallel entry points
    graph.set_entry_point("vector_search")
    graph.set_entry_point("hyde_search")
    graph.set_entry_point("kg_search")

    # All paths converge to join_and_fuse
    graph.add_edge("vector_search", "join_and_fuse")
    graph.add_edge("hyde_search", "join_and_fuse")
    graph.add_edge("kg_search", "join_and_fuse")

    graph.add_edge("join_and_fuse", END)

    return graph.compile()
