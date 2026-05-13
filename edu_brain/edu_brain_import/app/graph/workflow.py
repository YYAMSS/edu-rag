from langgraph.graph import StateGraph, END
from app.graph.state import IngestionState
from app.graph.nodes import (
    validate_and_store_node,
    convert_format_node,
    chunk_and_extract_item_name_node,
    extract_entities_node,
    embed_and_store_node,
)


def should_continue(state: IngestionState) -> str:
    if state.get("error"):
        return "error"
    if not state.get("format_valid"):
        return "error"
    return "continue"


def build_ingestion_graph() -> StateGraph:
    workflow = StateGraph(IngestionState)

    workflow.add_node("validate", validate_and_store_node)
    workflow.add_node("convert", convert_format_node)
    workflow.add_node("chunk", chunk_and_extract_item_name_node)
    workflow.add_node("extract_entities", extract_entities_node)
    workflow.add_node("embed", embed_and_store_node)

    workflow.set_entry_point("validate")
    workflow.add_edge("validate", "convert")
    workflow.add_conditional_edges("convert", should_continue, {"continue": "chunk", "error": END})
    workflow.add_conditional_edges("chunk", should_continue, {"continue": "extract_entities", "error": END})
    workflow.add_conditional_edges("extract_entities", should_continue, {"continue": "embed", "error": END})
    workflow.add_edge("embed", END)

    return workflow.compile()


ingestion_graph = build_ingestion_graph()
