import pytest
from pydantic import ValidationError

from app.schemas.query import ChatRequest, ChatFilters


class TestChatFilters:
    def test_defaults(self):
        f = ChatFilters()
        assert f.course_id is None
        assert f.project_id is None
        assert f.chapter_name is None
        assert f.question_bank_name is None
        assert f.content_type is None

    def test_with_course_id(self):
        f = ChatFilters(course_id=42)
        assert f.course_id == 42

    def test_with_content_type(self):
        f = ChatFilters(content_type=["pdf", "docx"])
        assert f.content_type == ["pdf", "docx"]


class TestChatRequest:
    def test_minimal(self):
        req = ChatRequest(query="test")
        assert req.query == "test"
        assert req.mode == "knowledge_qa"
        assert req.session_id is None
        assert req.filters is None
        assert req.stream is True

    def test_full(self):
        req = ChatRequest(
            query="test",
            mode="course_search",
            session_id="sess-1",
            filters=ChatFilters(course_id=5),
            stream=False,
        )
        assert req.mode == "course_search"
        assert req.session_id == "sess-1"
        assert req.filters.course_id == 5
        assert req.stream is False

    def test_invalid_mode(self):
        with pytest.raises(ValidationError):
            ChatRequest(query="test", mode="invalid")

    def test_stream_default(self):
        req = ChatRequest(query="q")
        assert req.stream is True
