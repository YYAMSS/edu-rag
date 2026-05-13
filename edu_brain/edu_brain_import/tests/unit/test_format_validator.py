import pytest
from app.services.format_validator import (
    FormatValidator,
    SUPPORTED_EXTENSIONS,
    EXTENSION_TO_FILETYPE,
)
from app.core.exceptions import UnsupportedFileTypeError, FileTooLargeError, TooManyFilesError


class TestIsSupported:
    def test_common_document_formats(self):
        assert FormatValidator.is_supported("pdf") is True
        assert FormatValidator.is_supported("docx") is True
        assert FormatValidator.is_supported("pptx") is True
        assert FormatValidator.is_supported("md") is True
        assert FormatValidator.is_supported("txt") is True
        assert FormatValidator.is_supported("html") is True
        assert FormatValidator.is_supported("xlsx") is True

    def test_image_formats(self):
        assert FormatValidator.is_supported("png") is True
        assert FormatValidator.is_supported("jpg") is True
        assert FormatValidator.is_supported("jpeg") is True
        assert FormatValidator.is_supported("gif") is True
        assert FormatValidator.is_supported("bmp") is True

    def test_unsupported_formats(self):
        assert FormatValidator.is_supported("exe") is False
        assert FormatValidator.is_supported("zip") is False
        assert FormatValidator.is_supported("") is False
        assert FormatValidator.is_supported("mp4") is False

    def test_extension_case_insensitive(self):
        assert FormatValidator.is_supported("PDF") is True
        assert FormatValidator.is_supported("DocX") is True
        assert FormatValidator.is_supported("Md") is True

    def test_extension_with_dot_prefix(self):
        assert FormatValidator.is_supported(".pdf") is True
        assert FormatValidator.is_supported(".docx") is True


class TestGetFileType:
    def test_document_types(self):
        assert FormatValidator.get_file_type("test.pdf") == "pdf"
        assert FormatValidator.get_file_type("test.docx") == "word"
        assert FormatValidator.get_file_type("test.doc") == "word"
        assert FormatValidator.get_file_type("test.pptx") == "ppt"
        assert FormatValidator.get_file_type("test.ppt") == "ppt"

    def test_spreadsheet_types(self):
        assert FormatValidator.get_file_type("data.xlsx") == "excel"
        assert FormatValidator.get_file_type("data.xls") == "excel"

    def test_text_types(self):
        assert FormatValidator.get_file_type("readme.md") == "markdown"
        assert FormatValidator.get_file_type("notes.txt") == "markdown"
        assert FormatValidator.get_file_type("page.html") == "html"
        assert FormatValidator.get_file_type("page.htm") == "html"

    def test_image_types(self):
        assert FormatValidator.get_file_type("photo.png") == "image"
        assert FormatValidator.get_file_type("photo.jpg") == "image"

    def test_unknown_extension_defaults_to_markdown(self):
        assert FormatValidator.get_file_type("test.unknown") == "markdown"
        assert FormatValidator.get_file_type("noextension") == "markdown"


class TestValidateSize:
    def test_size_within_limit(self):
        # 10MB is well within 50MB limit
        FormatValidator.validate_size(10 * 1024 * 1024, "test_file.pdf")

    def test_size_with_default_filename(self):
        # Should use default "unknown" filename
        FormatValidator.validate_size(10 * 1024 * 1024)

    def test_size_over_limit_raises(self):
        with pytest.raises(FileTooLargeError):
            FormatValidator.validate_size(51 * 1024 * 1024, "large.pdf")

    def test_size_at_boundary(self):
        # Exactly at the limit
        from app.config import settings
        FormatValidator.validate_size(settings.MAX_FILE_SIZE, "boundary.pdf")

    def test_size_one_byte_over_limit(self):
        from app.config import settings
        with pytest.raises(FileTooLargeError):
            FormatValidator.validate_size(settings.MAX_FILE_SIZE + 1, "over.pdf")


class TestValidateCount:
    def test_count_within_limit(self):
        FormatValidator.validate_count(15)

    def test_count_at_limit(self):
        from app.config import settings
        FormatValidator.validate_count(settings.MAX_FILE_COUNT)

    def test_count_over_limit_raises(self):
        with pytest.raises(TooManyFilesError):
            FormatValidator.validate_count(25)

    def test_count_one_over_limit_raises(self):
        from app.config import settings
        with pytest.raises(TooManyFilesError):
            FormatValidator.validate_count(settings.MAX_FILE_COUNT + 1)

    def test_zero_files(self):
        FormatValidator.validate_count(0)


class TestExtensionMappings:
    def test_all_mapped_extensions_are_supported(self):
        for ext in EXTENSION_TO_FILETYPE:
            assert FormatValidator.is_supported(ext), f"Extension {ext} should be supported"

    def test_all_supported_extensions_have_filetype(self):
        for ext in SUPPORTED_EXTENSIONS:
            file_type = FormatValidator.get_file_type(f"test.{ext}")
            assert file_type in EXTENSION_TO_FILETYPE.values(), (
                f"Extension {ext} maps to unknown file type: {file_type}"
            )
