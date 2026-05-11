import pytest

from app.models.document import Document, FileType, ContentType, ParseStatus


class TestDocumentModel:
    def test_file_type_enum_only_four_values(self):
        valid = {"pdf", "word", "ppt", "markdown"}
        assert {ft.value for ft in FileType} == valid

    def test_content_type_enum(self):
        valid = {"course_intro", "doc_fragment", "project_material", "question"}
        assert {ct.value for ct in ContentType} == valid

    def test_parse_status_default_pending(self):
        doc = Document(
            task_id=1, file_name="test.md",
            file_type=FileType.markdown, file_size=100,
            minio_path="raw/1/test.md",
            content_type=ContentType.doc_fragment,
        )
        assert doc.parse_status == ParseStatus.pending

    def test_parse_status_flow(self):
        doc = Document(
            task_id=1, file_name="test.pdf",
            file_type=FileType.pdf, file_size=100,
            minio_path="raw/1/test.pdf",
            content_type=ContentType.course_intro,
        )
        doc.parse_status = ParseStatus.converting
        assert doc.parse_status == ParseStatus.converting
        doc.parse_status = ParseStatus.success
        assert doc.parse_status == ParseStatus.success
