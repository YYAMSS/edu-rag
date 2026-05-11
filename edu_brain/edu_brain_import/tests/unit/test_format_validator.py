import pytest

from app.services.format_validator import FormatValidator


class TestFormatValidator:
    def test_pdf_passes(self):
        valid, error = FormatValidator.validate("test.pdf", "application/pdf", 1024)
        assert valid is True
        assert error is None

    def test_docx_passes(self):
        valid, error = FormatValidator.validate(
            "doc.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            1024,
        )
        assert valid is True

    def test_xlsx_rejected(self):
        valid, error = FormatValidator.validate("file.xlsx", None, 1024)
        assert valid is False
        assert "不支持的文件格式" in error
        assert ".xlsx" in error

    def test_markdown_passes(self):
        valid, error = FormatValidator.validate("readme.md", "text/markdown", 1024)
        assert valid is True

    def test_mime_mismatch_rejected(self):
        valid, error = FormatValidator.validate(
            "test.pdf", "text/plain", 1024,
        )
        assert valid is False
        assert "不匹配" in error

    def test_file_size_over_50mb_rejected(self):
        valid, error = FormatValidator.validate("large.pdf", "application/pdf", 60 * 1024 * 1024)
        assert valid is False
        assert "超过限制" in error

    def test_file_size_within_limit_passes(self):
        valid, error = FormatValidator.validate("ok.pdf", "application/pdf", 49 * 1024 * 1024)
        assert valid is True

    def test_batch_within_limit_passes(self):
        files = list(range(20))
        valid, error = FormatValidator.validate_batch(files)
        assert valid is True

    def test_batch_over_limit_rejected(self):
        files = list(range(21))
        valid, error = FormatValidator.validate_batch(files)
        assert valid is False
        assert "超过限制" in error
