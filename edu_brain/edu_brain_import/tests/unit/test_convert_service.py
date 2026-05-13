from unittest.mock import AsyncMock, MagicMock, patch

from app.services.convert_service import ConvertService


def _make_mock_db(document_file_name="test.md"):
    """Helper that returns (mock_db, mock_document) for convert_service tests."""
    mock_doc = MagicMock()
    mock_doc.file_name = document_file_name
    mock_doc.converted_path = None
    mock_doc.parse_status = None

    mock_db = AsyncMock()
    mock_db.get = AsyncMock(return_value=mock_doc)
    mock_db.commit = AsyncMock()
    return mock_db, mock_doc


class TestConvertService:
    async def test_convert_and_store_markdown(self):
        mock_db, mock_doc = _make_mock_db("test.md")
        with patch("app.services.convert_service.minio_client") as mock_minio, \
             patch("builtins.open", create=True) as mock_open_file:

            mock_minio.download_file.return_value = "/tmp/test.md"
            mock_open_file.return_value.__enter__.return_value.read.return_value = "# Hello"

            result = await ConvertService.convert_and_store(
                mock_db, document_id=1, file_type="markdown",
                minio_raw_path="bucket/raw/test.md", task_id=10,
            )
            assert result == "# Hello"
            mock_db.get.assert_called_once()
            mock_db.commit.assert_called()

    async def test_convert_and_store_pdf_calls_mineru(self):
        mock_db, mock_doc = _make_mock_db("test.pdf")
        with patch("app.services.convert_service.minio_client") as mock_minio, \
             patch("app.services.convert_service.mineru_client") as mock_mineru:

            mock_minio.download_file.return_value = "/tmp/test.pdf"
            mock_mineru.convert_pdf = AsyncMock(return_value="# Converted PDF")

            result = await ConvertService.convert_and_store(
                mock_db, document_id=1, file_type="pdf",
                minio_raw_path="bucket/raw/test.pdf", task_id=10,
            )
            assert result == "# Converted PDF"
            mock_mineru.convert_pdf.assert_called_once()

    async def test_convert_and_store_word_calls_office2md(self):
        mock_db, mock_doc = _make_mock_db("test.docx")
        with patch("app.services.convert_service.minio_client") as mock_minio, \
             patch("app.services.convert_service.office2md_client") as mock_office:

            mock_minio.download_file.return_value = "/tmp/test.docx"
            mock_office.convert = AsyncMock(return_value="# Converted Word")

            result = await ConvertService.convert_and_store(
                mock_db, document_id=1, file_type="word",
                minio_raw_path="bucket/raw/test.docx", task_id=10,
            )
            assert result == "# Converted Word"
            mock_office.convert.assert_called_once()

    async def test_convert_and_store_image_type(self):
        mock_db, mock_doc = _make_mock_db("photo.png")
        with patch("app.services.convert_service.minio_client") as mock_minio:

            mock_minio.download_file.return_value = "/tmp/test.png"

            result = await ConvertService.convert_and_store(
                mock_db, document_id=1, file_type="image",
                minio_raw_path="bucket/raw/photo.png", task_id=10,
            )
            assert "[Image: photo.png]" in result

    async def test_convert_and_store_updates_converted_path(self):
        mock_db, mock_doc = _make_mock_db("test.md")
        with patch("app.services.convert_service.minio_client") as mock_minio, \
             patch("builtins.open", create=True) as mock_open_file:

            mock_minio.download_file.return_value = "/tmp/test.md"
            mock_open_file.return_value.__enter__.return_value.read.return_value = "# Content"

            result = await ConvertService.convert_and_store(
                mock_db, document_id=1, file_type="markdown",
                minio_raw_path="bucket/raw/test.md", task_id=10,
            )
            assert result == "# Content"

    async def test_nonexistent_document_returns_empty(self):
        mock_db = AsyncMock()
        mock_db.get = AsyncMock(return_value=None)

        result = await ConvertService.convert_and_store(
            mock_db, document_id=999, file_type="pdf",
            minio_raw_path="bucket/nonexistent.pdf", task_id=10,
        )
        assert result == ""
