import pytest
from app.graph.state import IngestionState

def test_ingestion_state_defaults():
    state: IngestionState = {
        "document_id": 1,
        "format_valid": False,
        "format_error": "",
        "file_name": "",
        "file_type": "",
        "minio_raw_path": "",
        "converted_text": "",
        "minio_converted_path": "",
        "item_name": "",
        "chunks": [],
        "entities": [],
        "error": "",
    }
    assert state["document_id"] == 1
    assert state["format_valid"] is False
    assert state["chunks"] == []
