from app.core.exceptions import (
    UnsupportedFileTypeError, FileTooLargeError, TooManyFilesError,
    DocumentNotFoundError, TaskNotFoundError, ConversionError,
    EmbeddingError, EntityExtractionError,
)


class TestExceptions:
    def test_unsupported_file_type_status_code(self):
        exc = UnsupportedFileTypeError("test.xlsx", ".xlsx")
        assert exc.status_code == 415

    def test_file_too_large_status_code(self):
        exc = FileTooLargeError("big.pdf")
        assert exc.status_code == 413

    def test_too_many_files_status_code(self):
        exc = TooManyFilesError(25)
        assert exc.status_code == 400

    def test_document_not_found_status_code(self):
        exc = DocumentNotFoundError(999)
        assert exc.status_code == 404

    def test_task_not_found_status_code(self):
        exc = TaskNotFoundError(999)
        assert exc.status_code == 404

    def test_conversion_error_status_code(self):
        exc = ConversionError("test.pdf", "parser crashed")
        assert exc.status_code == 500

    def test_embedding_error_status_code(self):
        exc = EmbeddingError()
        assert exc.status_code == 500

    def test_entity_extraction_error_status_code(self):
        exc = EntityExtractionError()
        assert exc.status_code == 500

    def test_error_messages_contain_detail(self):
        exc = UnsupportedFileTypeError("bad.bin", ".bin")
        assert ".bin" in exc.detail
        assert "不支持" in exc.detail
