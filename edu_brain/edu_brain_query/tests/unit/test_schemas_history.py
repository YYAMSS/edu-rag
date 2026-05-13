import pytest
from pydantic import ValidationError

from app.schemas.history import (
    HistorySessionItem,
    HistoryListResponse,
    HistoryMessage,
    SessionDetailResponse,
)


class TestHistoryMessage:
    def test_valid_message(self):
        msg = HistoryMessage(
            role="user",
            content="test",
            timestamp="2025-06-01T12:00:00",
        )
        assert msg.role == "user"
        assert msg.content == "test"

    def test_message_with_citations(self):
        msg = HistoryMessage(
            role="assistant",
            content="answer",
            timestamp="2025-06-01T12:00:00",
            source_type="knowledge_base",
            citations=[{"chunk_id": "c1", "file_name": "f.pdf"}],
        )
        assert len(msg.citations) == 1

    def test_defaults(self):
        msg = HistoryMessage(role="user", content="hi", timestamp="2025-01-01T00:00:00")
        assert msg.source_type is None
        assert msg.citations is None


class TestHistorySessionItem:
    def test_valid_item(self):
        item = HistorySessionItem(
            session_id="sess-1",
            first_message="What is ML?",
            last_message_time="2025-06-01T12:00:00",
            message_count=5,
        )
        assert item.session_id == "sess-1"
        assert item.message_count == 5

    def test_missing_fields(self):
        with pytest.raises(ValidationError):
            HistorySessionItem(session_id="sess-1")


class TestHistoryListResponse:
    def test_with_items(self):
        items = [
            HistorySessionItem(session_id="s1", first_message="Q1", last_message_time="t", message_count=1),
        ]
        resp = HistoryListResponse(total=1, items=items)
        assert resp.total == 1
        assert len(resp.items) == 1

    def test_empty(self):
        resp = HistoryListResponse(total=0, items=[])
        assert resp.items == []


class TestSessionDetailResponse:
    def test_valid(self):
        msgs = [HistoryMessage(role="user", content="Hello", timestamp="2025-06-01T12:00:00")]
        resp = SessionDetailResponse(
            session_id="sess-1",
            messages=msgs,
            created_at="2025-06-01T12:00:00",
        )
        assert resp.session_id == "sess-1"
        assert len(resp.messages) == 1
