from langgraph.graph import StateGraph, END

from app.graph.state import IngestionState
from app.graph.nodes import (
    validate_and_store_node,
    convert_format_node,
    chunk_and_extract_item_name_node,
    extract_entities_node,
    embed_and_store_node,
)


def build_ingestion_workflow():
    workflow = StateGraph(IngestionState)

    workflow.add_node("validate_and_store", validate_and_store_node)
    workflow.add_node("convert_format", convert_format_node)
    workflow.add_node("chunk_and_extract_item_name", chunk_and_extract_item_name_node)
    workflow.add_node("extract_entities", extract_entities_node)
    workflow.add_node("embed_and_store", embed_and_store_node)

    workflow.set_entry_point("validate_and_store")

    workflow.add_conditional_edges(
        "validate_and_store",
        lambda state: "convert_format" if state.get("format_valid") else END,
        {
            "convert_format": "convert_format",
            END: END,
        }
    )

    workflow.add_edge("convert_format", "chunk_and_extract_item_name")
    workflow.add_edge("chunk_and_extract_item_name", "extract_entities")
    workflow.add_edge("extract_entities", "embed_and_store")
    workflow.add_edge("embed_and_store", END)

    return workflow.compile()


ingestion_workflow = build_ingestion_workflow()
