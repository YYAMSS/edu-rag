from unittest.mock import AsyncMock, patch

import pytest

from app.services.convert_service import ConvertService
from app.core.exceptions import ConversionError


class TestConvertService:
    @pytest.mark.asyncio
    async def test_markdown_direct_read(self):
        with patch("app.services.convert_service.mineru_client") as mock_mineru, \
             patch("app.services.convert_service.office2md_client") as mock_office, \
             patch("app.services.convert_service.minio_client") as mock_minio:
            mock_minio.read_text = AsyncMock(return_value="# Hello Markdown")

            result = await ConvertService.convert("markdown", "raw/1/test.md")
            assert result == "# Hello Markdown"
            mock_mineru.convert.assert_not_called()
            mock_office.convert.assert_not_called()

    @pytest.mark.asyncio
    async def test_pdf_calls_mineru(self):
        with patch("app.services.convert_service.mineru_client") as mock_mineru, \
             patch("app.services.convert_service.minio_client") as mock_minio:
            mock_mineru.convert = AsyncMock(return_value="# Converted PDF")

            result = await ConvertService.convert("pdf", "/tmp/test.pdf")
            assert result == "# Converted PDF"
            mock_mineru.convert.assert_called_once()

    @pytest.mark.asyncio
    async def test_word_calls_office2md(self):
        with patch("app.services.convert_service.office2md_client") as mock_office:
            mock_office.convert = AsyncMock(return_value="# Converted Word")

            result = await ConvertService.convert("word", "/tmp/test.docx")
            assert result == "# Converted Word"
            mock_office.convert.assert_called_once_with("/tmp/test.docx", "word")

    @pytest.mark.asyncio
    async def test_unknown_type_raises_error(self):
        with pytest.raises(ConversionError):
            await ConvertService.convert("unknown", "/tmp/test.xyz")
