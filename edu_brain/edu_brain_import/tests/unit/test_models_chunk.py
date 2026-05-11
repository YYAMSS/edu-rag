import pytest

from app.models.chunk import Chunk, EmbeddingStatus


class TestChunkModel:
    def test_item_name_required(self):
        chunk = Chunk(
            document_id=1, chunk_index=0,
            item_name="test_item", chunk_text="hello world",
        )
        assert chunk.item_name == "test_item"

    def test_embedding_status_enum(self):
        valid = {"pending", "success", "failed"}
        assert {es.value for es in EmbeddingStatus} == valid

    def test_default_embedding_status_pending(self):
        chunk = Chunk(
            document_id=1, chunk_index=0,
            item_name="test", chunk_text="text",
        )
        assert chunk.embedding_status == EmbeddingStatus.pending

    def test_milvus_id_nullable(self):
        chunk = Chunk(
            document_id=1, chunk_index=0,
            item_name="test", chunk_text="text",
        )
        assert chunk.milvus_id is None
