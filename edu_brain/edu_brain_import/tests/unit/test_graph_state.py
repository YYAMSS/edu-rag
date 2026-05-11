from app.graph.state import IngestionState


class TestIngestionState:
    def test_minimal_state_creation(self):
        state: IngestionState = {
            "document_id": 1,
            "file_name": "test.pdf",
            "file_type": "pdf",
            "minio_raw_path": "raw/1/test.pdf",
            "format_valid": False,
        }
        assert state["document_id"] == 1
        assert state["file_name"] == "test.pdf"
        assert state["format_valid"] is False

    def test_full_state(self):
        state: IngestionState = {
            "document_id": 1,
            "file_name": "test.pdf",
            "file_type": "pdf",
            "minio_raw_path": "raw/1/test.pdf",
            "format_valid": True,
            "format_error": "",
            "converted_text": "# Hello",
            "minio_converted_path": "converted/1/test.md",
            "chunks": [{"chunk_index": 0, "chunk_text": "Hello", "item_name": "test"}],
            "item_name": "test",
            "entities": [],
            "milvus_ids": [],
            "error": "",
        }
        assert state["format_valid"] is True
        assert state["converted_text"] == "# Hello"
        assert len(state["chunks"]) == 1
        assert state["chunks"][0]["item_name"] == "test"
