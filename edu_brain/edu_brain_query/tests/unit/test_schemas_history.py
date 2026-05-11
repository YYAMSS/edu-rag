import pytest
from datetime import datetime, timezone, timedelta
from pydantic import ValidationError

from app.schemas.history import (
    MessageItem,
    SessionListItem,
    SessionListResponse,
    SessionDetailResponse,
)


class TestMessageItem:
    """Tests for MessageItem schema."""

    def test_valid_user_message(self):
        """Test MessageItem for a user message."""
        ts = datetime(2025, 6, 1, 12, 0, 0)
        msg = MessageItem(
            role="user",
            content="什么是机器学习？",
            timestamp=ts,
        )
        assert msg.role == "user"
        assert msg.content == "什么是机器学习？"
        assert msg.timestamp == ts
        assert msg.retrieval_mode is None
        assert msg.source_type is None
        assert msg.citations == []

    def test_valid_assistant_message(self):
        """Test MessageItem for an assistant message with citations."""
        ts = datetime(2025, 6, 1, 12, 0, 5)
        citations = [
            {"chunk_id": "c1", "file_name": "f.pdf", "course_name": "数学"},
        ]
        msg = MessageItem(
            role="assistant",
            content="机器学习是...",
            timestamp=ts,
            retrieval_mode="knowledge_qa",
            source_type="knowledge_base",
            citations=citations,
        )
        assert msg.role == "assistant"
        assert msg.content == "机器学习是..."
        assert msg.retrieval_mode == "knowledge_qa"
        assert msg.source_type == "knowledge_base"
        assert len(msg.citations) == 1
        assert msg.citations[0]["chunk_id"] == "c1"

    def test_invalid_role_still_accepted(self):
        """Test MessageItem accepts any role string (no enum validation)."""
        msg = MessageItem(
            role="system",
            content="System message",
            timestamp=datetime(2025, 1, 1),
        )
        assert msg.role == "system"

    def test_citations_default(self):
        """Test citations default to empty list."""
        msg = MessageItem(
            role="user",
            content="Hello",
            timestamp=datetime.now(timezone.utc),
        )
        assert msg.citations == []

    def test_missing_role_raises(self):
        """Test missing required 'role' field raises ValidationError."""
        with pytest.raises(ValidationError):
            MessageItem(
                content="test",
                timestamp=datetime.now(timezone.utc),
            )

    def test_missing_content_raises(self):
        """Test missing required 'content' field raises ValidationError."""
        with pytest.raises(ValidationError):
            MessageItem(
                role="user",
                timestamp=datetime.now(timezone.utc),
            )

    def test_missing_timestamp_raises(self):
        """Test missing required 'timestamp' field raises ValidationError."""
        with pytest.raises(ValidationError):
            MessageItem(
                role="user",
                content="test",
            )

    def test_timestamp_timezone_aware(self):
        """Test timestamp with timezone info."""
        ts = datetime(2025, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
        msg = MessageItem(role="user", content="tz test", timestamp=ts)
        assert msg.timestamp.tzinfo is not None


class TestSessionListItem:
    """Tests for SessionListItem schema."""

    def test_valid_session_list_item(self):
        """Test SessionListItem with valid data."""
        now = datetime.now(timezone.utc)
        item = SessionListItem(
            session_id="sess-001",
            first_query="什么是机器学习？",
            message_count=5,
            created_at=now,
            updated_at=now,
        )
        assert item.session_id == "sess-001"
        assert item.first_query == "什么是机器学习？"
        assert item.message_count == 5
        assert item.created_at == now
        assert item.updated_at == now

    def test_message_count_zero(self):
        """Test SessionListItem with zero messages."""
        now = datetime.now(timezone.utc)
        item = SessionListItem(
            session_id="sess-empty",
            first_query="",
            message_count=0,
            created_at=now,
            updated_at=now,
        )
        assert item.message_count == 0

    def test_missing_fields_raise_validation_error(self):
        """Test that missing required fields raise ValidationError."""
        with pytest.raises(ValidationError):
            SessionListItem(
                session_id="sess-1",
                # missing first_query, message_count, created_at, updated_at
            )


class TestSessionListResponse:
    """Tests for SessionListResponse schema."""

    def test_with_sessions(self):
        """Test SessionListResponse with sessions."""
        now = datetime.now(timezone.utc)
        items = [
            SessionListItem(
                session_id="s1",
                first_query="Q1",
                message_count=3,
                created_at=now,
                updated_at=now,
            ),
            SessionListItem(
                session_id="s2",
                first_query="Q2",
                message_count=1,
                created_at=now,
                updated_at=now,
            ),
        ]
        resp = SessionListResponse(sessions=items, total=2)
        assert len(resp.sessions) == 2
        assert resp.total == 2
        assert resp.sessions[0].session_id == "s1"
        assert resp.sessions[1].session_id == "s2"

    def test_empty_list(self):
        """Test SessionListResponse with empty sessions list."""
        resp = SessionListResponse(sessions=[], total=0)
        assert resp.sessions == []
        assert resp.total == 0

    def test_missing_total_raises(self):
        """Test missing 'total' field raises ValidationError."""
        with pytest.raises(ValidationError):
            SessionListResponse(sessions=[])


class TestSessionDetailResponse:
    """Tests for SessionDetailResponse schema."""

    def test_valid_session_detail(self):
        """Test SessionDetailResponse with messages."""
        now = datetime.now(timezone.utc)
        msgs = [
            MessageItem(role="user", content="Hello", timestamp=now),
            MessageItem(
                role="assistant",
                content="Hi there!",
                timestamp=now,
                retrieval_mode="knowledge_qa",
                source_type="knowledge_base",
            ),
        ]
        resp = SessionDetailResponse(
            session_id="sess-detail-1",
            user_id=42,
            messages=msgs,
            created_at=now,
            updated_at=now,
        )
        assert resp.session_id == "sess-detail-1"
        assert resp.user_id == 42
        assert len(resp.messages) == 2
        assert resp.messages[0].role == "user"
        assert resp.messages[1].role == "assistant"
        assert resp.messages[1].retrieval_mode == "knowledge_qa"
        assert resp.created_at == now
        assert resp.updated_at == now

    def test_empty_messages(self):
        """Test SessionDetailResponse with no messages."""
        now = datetime.now(timezone.utc)
        resp = SessionDetailResponse(
            session_id="new-session",
            user_id=1,
            messages=[],
            created_at=now,
            updated_at=now,
        )
        assert resp.messages == []

    def test_large_user_id(self):
        """Test SessionDetailResponse with a large user_id."""
        now = datetime.now(timezone.utc)
        resp = SessionDetailResponse(
            session_id="sess-lg",
            user_id=987654321,
            messages=[],
            created_at=now,
            updated_at=now,
        )
        assert resp.user_id == 987654321

    def test_missing_user_id_raises(self):
        """Test missing user_id raises ValidationError."""
        now = datetime.now(timezone.utc)
        with pytest.raises(ValidationError):
            SessionDetailResponse(
                session_id="sess-x",
                messages=[],
                created_at=now,
                updated_at=now,
            )

    def test_citations_in_message(self):
        """Test SessionDetailResponse with messages containing citations."""
        now = datetime.now(timezone.utc)
        citations = [
            {"chunk_id": "c1", "file_name": "math.pdf", "course_name": "数学"},
            {"chunk_id": "c2", "file_name": "cs.pdf", "course_name": "计算机"},
        ]
        msgs = [
            MessageItem(
                role="assistant",
                content="根据材料，答案是...",
                timestamp=now,
                retrieval_mode="knowledge_qa",
                source_type="knowledge_base",
                citations=citations,
            ),
        ]
        resp = SessionDetailResponse(
            session_id="sess-cit",
            user_id=1,
            messages=msgs,
            created_at=now,
            updated_at=now,
        )
        assert len(resp.messages[0].citations) == 2
        assert resp.messages[0].citations[0]["course_name"] == "数学"
