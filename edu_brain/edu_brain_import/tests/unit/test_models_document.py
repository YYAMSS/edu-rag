import pytest
from app.models.document import Document, FileType, ContentType, ParseStatus, DocStatus


def test_document_defaults():
    doc = Document(
        task_id=1, file_name="test.pdf", file_type=FileType.pdf,
        file_size=1024, source_hash="abc123", minio_path="raw/test.pdf",
        content_type=ContentType.course_intro,
    )
    assert doc.parse_status == ParseStatus.pending
    assert doc.doc_status == DocStatus.active
    assert doc.version == 1
    assert doc.retry_count == 0


def test_file_type_enum():
    assert FileType.pdf.value == "pdf"
    assert FileType.excel.value == "excel"
    assert FileType.html.value == "html"
    assert FileType.image.value == "image"
