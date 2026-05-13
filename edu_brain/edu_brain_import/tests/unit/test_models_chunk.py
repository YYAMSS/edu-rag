import pytest
from app.models.chunk import Chunk, EmbeddingStatus


def test_chunk_defaults():
    chunk = Chunk(
        document_id=1, chunk_index=0, item_name="test",
        chunk_text="test text",
    )
    assert chunk.embedding_status == EmbeddingStatus.pending
    assert chunk.contextual_header is None
