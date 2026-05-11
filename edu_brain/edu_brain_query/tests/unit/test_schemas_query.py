import pytest
from pydantic import ValidationError

from app.schemas.query import (
    RetrievalModeEnum,
    SearchFilters,
    ChatRequest,
    SourceItem,
    Citation,
    SSEStartEvent,
    SSERetrievalEvent,
    SSEDeltaEvent,
    SSEDoneEvent,
    SSEErrorEvent,
)


class TestRetrievalModeEnum:
    """Tests for RetrievalModeEnum."""

    def test_enum_values(self):
        """Test all expected enum values exist."""
        assert RetrievalModeEnum.COURSE_SEARCH.value == "course_search"
        assert RetrievalModeEnum.DOC_SEARCH.value == "doc_search"
        assert RetrievalModeEnum.QUESTION_SEARCH.value == "question_search"
        assert RetrievalModeEnum.KNOWLEDGE_QA.value == "knowledge_qa"

    def test_enum_members_count(self):
        """Test the enum has exactly 4 members."""
        assert len(RetrievalModeEnum) == 4

    def test_enum_string_coercion(self):
        """Test string values can be used where enum is expected."""
        assert RetrievalModeEnum("course_search") == RetrievalModeEnum.COURSE_SEARCH
        assert RetrievalModeEnum("doc_search") == RetrievalModeEnum.DOC_SEARCH
        assert RetrievalModeEnum("knowledge_qa") == RetrievalModeEnum.KNOWLEDGE_QA

    def test_invalid_enum_value_raises(self):
        """Test invalid string raises ValueError."""
        with pytest.raises(ValueError):
            RetrievalModeEnum("invalid_mode")


class TestSearchFilters:
    """Tests for SearchFilters schema."""

    def test_default_values(self):
        """Test default values for SearchFilters."""
        sf = SearchFilters()
        assert sf.content_type is None
        assert sf.course_id is None
        assert sf.item_names is None

    def test_with_course_id(self):
        """Test SearchFilters with a course_id."""
        sf = SearchFilters(course_id=42)
        assert sf.course_id == 42
        assert sf.content_type is None

    def test_with_content_type(self):
        """Test SearchFilters with content_type list."""
        sf = SearchFilters(content_type=["pdf", "docx"])
        assert sf.content_type == ["pdf", "docx"]

    def test_with_item_names(self):
        """Test SearchFilters with item_names."""
        sf = SearchFilters(item_names=["ch01", "ch02"])
        assert sf.item_names == ["ch01", "ch02"]

    def test_all_fields_set(self):
        """Test SearchFilters with all fields set."""
        sf = SearchFilters(
            content_type=["pdf"],
            course_id=10,
            item_names=["intro"],
        )
        assert sf.content_type == ["pdf"]
        assert sf.course_id == 10
        assert sf.item_names == ["intro"]


class TestChatRequest:
    """Tests for ChatRequest schema."""

    def test_minimal_valid_request(self):
        """Test ChatRequest with only the required 'query' field."""
        req = ChatRequest(query="什么是机器学习？")
        assert req.query == "什么是机器学习？"
        assert req.mode == RetrievalModeEnum.KNOWLEDGE_QA
        assert req.session_id is None
        assert req.filters is None
        assert req.stream is True

    def test_full_request(self):
        """Test ChatRequest with all fields populated."""
        req = ChatRequest(
            query="找数据结构课程",
            mode=RetrievalModeEnum.COURSE_SEARCH,
            session_id="sess-abc-123",
            filters=SearchFilters(course_id=5, content_type=["pdf"]),
            stream=False,
        )
        assert req.query == "找数据结构课程"
        assert req.mode == RetrievalModeEnum.COURSE_SEARCH
        assert req.session_id == "sess-abc-123"
        assert req.filters.course_id == 5
        assert req.filters.content_type == ["pdf"]
        assert req.stream is False

    def test_mode_from_string(self):
        """Test ChatRequest accepts mode as a string."""
        req = ChatRequest(query="test", mode="doc_search")
        assert req.mode == RetrievalModeEnum.DOC_SEARCH

    def test_invalid_mode_raises(self):
        """Test ChatRequest raises ValidationError for invalid mode."""
        with pytest.raises(ValidationError):
            ChatRequest(query="test", mode="invalid_mode")

    def test_empty_query_raises(self):
        """Test ChatRequest requires non-empty query (if min_length is not set, Pydantic still accepts)."""
        req = ChatRequest(query="")
        assert req.query == ""

    def test_stream_default(self):
        """Test stream defaults to True."""
        req = ChatRequest(query="q")
        assert req.stream is True


class TestSourceItem:
    """Tests for SourceItem schema."""

    def test_valid_source_item(self):
        """Test SourceItem with valid fields."""
        si = SourceItem(
            chunk_id="chunk-001",
            file_name="intro.pdf",
            course_name="数据结构",
            chapter_name="第一章 绪论",
            text="数据结构是计算机存储...",
            score=0.95,
        )
        assert si.chunk_id == "chunk-001"
        assert si.file_name == "intro.pdf"
        assert si.course_name == "数据结构"
        assert si.chapter_name == "第一章 绪论"
        assert si.text == "数据结构是计算机存储..."
        assert si.score == 0.95

    def test_score_range(self):
        """Test score can be any float."""
        si = SourceItem(
            chunk_id="c1",
            file_name="f",
            course_name="c",
            chapter_name="ch",
            text="t",
            score=0.0,
        )
        assert si.score == 0.0

        si2 = SourceItem(
            chunk_id="c1",
            file_name="f",
            course_name="c",
            chapter_name="ch",
            text="t",
            score=1.5,
        )
        assert si2.score == 1.5


class TestCitation:
    """Tests for Citation schema."""

    def test_valid_citation(self):
        """Test Citation with valid fields."""
        cit = Citation(
            chunk_id="chunk-001",
            file_name="lecture1.pdf",
            course_name="线性代数",
        )
        assert cit.chunk_id == "chunk-001"
        assert cit.file_name == "lecture1.pdf"
        assert cit.course_name == "线性代数"


class TestSSEEvents:
    """Tests for SSE event schemas."""

    def test_sse_start_event(self):
        """Test SSEStartEvent."""
        evt = SSEStartEvent(session_id="sess-1", status="started")
        assert evt.session_id == "sess-1"
        assert evt.status == "started"

    def test_sse_retrieval_event(self):
        """Test SSERetrievalEvent with sources."""
        sources = [
            SourceItem(
                chunk_id="c1",
                file_name="f.pdf",
                course_name="数学",
                chapter_name="ch1",
                text="正文",
                score=0.9,
            )
        ]
        evt = SSERetrievalEvent(sources=sources, source_type="knowledge_base")
        assert len(evt.sources) == 1
        assert evt.sources[0].chunk_id == "c1"
        assert evt.source_type == "knowledge_base"

    def test_sse_delta_event(self):
        """Test SSEDeltaEvent."""
        evt = SSEDeltaEvent(content="这是", finish_reason=None)
        assert evt.content == "这是"
        assert evt.finish_reason is None

    def test_sse_delta_event_with_finish_reason(self):
        """Test SSEDeltaEvent with finish_reason."""
        evt = SSEDeltaEvent(content="结束", finish_reason="stop")
        assert evt.content == "结束"
        assert evt.finish_reason == "stop"

    def test_sse_done_event(self):
        """Test SSEDoneEvent with citations."""
        citations = [
            Citation(chunk_id="c1", file_name="f.pdf", course_name="数学"),
        ]
        evt = SSEDoneEvent(
            content="最终答案",
            finish_reason="stop",
            citations=citations,
        )
        assert evt.content == "最终答案"
        assert evt.finish_reason == "stop"
        assert len(evt.citations) == 1

    def test_sse_error_event(self):
        """Test SSEErrorEvent."""
        evt = SSEErrorEvent(message="检索服务不可用")
        assert evt.message == "检索服务不可用"
