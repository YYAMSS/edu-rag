from unittest.mock import AsyncMock, MagicMock

from app.services.chunk_service import DocumentChunker
from app.models.chunk import Chunk


def _make_mock_db(document_id=1, chapter_name=None, content_type_value="doc_fragment"):
    """Helper that returns (mock_db, mock_document) for chunker tests."""
    mock_doc = MagicMock()
    mock_doc.content_type = MagicMock()
    mock_doc.content_type.value = content_type_value
    mock_doc.course_id = None
    mock_doc.chapter_name = chapter_name

    mock_db = AsyncMock()
    mock_db.get = AsyncMock(return_value=mock_doc)
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    return mock_db, mock_doc


class TestDocumentChunker:
    def test_class_constants(self):
        assert DocumentChunker.CHUNK_SIZE == 512
        assert DocumentChunker.OVERLAP == 50

    async def test_chunk_and_store_creates_chunks(self):
        mock_db, mock_doc = _make_mock_db()
        chunk_data = await DocumentChunker.chunk_and_store(
            mock_db, document_id=1, text="word " * 600, item_name="Test Topic"
        )
        assert len(chunk_data) >= 1
        for c in chunk_data:
            assert "index" in c
            assert "text" in c
            assert "item_name" in c
            assert c["item_name"] == "Test Topic"
            assert "contextual_header" in c
            assert "[知识点:Test Topic]" in c["contextual_header"]

    async def test_chunk_and_store_empty_text(self):
        mock_db, mock_doc = _make_mock_db()
        chunk_data = await DocumentChunker.chunk_and_store(
            mock_db, document_id=1, text="", item_name="Empty"
        )
        assert chunk_data == []

    async def test_chunk_and_store_preserves_item_name(self):
        mock_db, mock_doc = _make_mock_db()
        chunk_data = await DocumentChunker.chunk_and_store(
            mock_db, document_id=1, text="word " * 300, item_name="Python Decorators"
        )
        for c in chunk_data:
            assert c["item_name"] == "Python Decorators"

    async def test_chunk_indices_are_sequential(self):
        mock_db, mock_doc = _make_mock_db()
        text = "word " * 600
        chunk_data = await DocumentChunker.chunk_and_store(
            mock_db, document_id=1, text=text, item_name="Sequential Test"
        )
        indices = [c["index"] for c in chunk_data]
        assert indices == list(range(len(indices)))

    async def test_chunk_text_not_empty(self):
        mock_db, mock_doc = _make_mock_db()
        text = "word " * 200
        chunk_data = await DocumentChunker.chunk_and_store(
            mock_db, document_id=1, text=text, item_name="NonEmpty"
        )
        for c in chunk_data:
            assert len(c["text"]) > 0

    async def test_contextual_header_format(self):
        mock_db, mock_doc = _make_mock_db()
        text = "word " * 200
        chunk_data = await DocumentChunker.chunk_and_store(
            mock_db, document_id=1, text=text, item_name="Knowledge Point"
        )
        for c in chunk_data:
            assert "contextual_header" in c
            assert c["contextual_header"].startswith("[知识点:")

    async def test_contextual_header_with_chapter(self):
        mock_db, mock_doc = _make_mock_db(chapter_name="Math 101")
        text = "word " * 200
        chunk_data = await DocumentChunker.chunk_and_store(
            mock_db, document_id=1, text=text, item_name="Calculus"
        )
        for c in chunk_data:
            assert "[课程:Math 101]" in c["contextual_header"]
            assert "[知识点:Calculus]" in c["contextual_header"]
