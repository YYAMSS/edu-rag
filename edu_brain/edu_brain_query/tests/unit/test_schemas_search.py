import pytest
from pydantic import ValidationError

from app.schemas.search import (
    CourseSearchRequest,
    CourseItem,
    CourseSearchResponse,
    DocSearchRequest,
    DocItem,
    DocSearchResponse,
    QuestionSearchRequest,
    QuestionItem,
    QuestionSearchResponse,
)


class TestCourseSearch:
    """Tests for course search schemas."""

    def test_course_search_request_defaults(self):
        """Test CourseSearchRequest default values."""
        req = CourseSearchRequest(query="计算机")
        assert req.query == "计算机"
        assert req.top_k == 10
        assert req.threshold == 0.5

    def test_course_search_request_custom(self):
        """Test CourseSearchRequest with custom values."""
        req = CourseSearchRequest(query="数学", top_k=20, threshold=0.7)
        assert req.query == "数学"
        assert req.top_k == 20
        assert req.threshold == 0.7

    def test_course_search_request_top_k_out_of_range(self):
        """Test top_k validation (ge=1, le=100)."""
        with pytest.raises(ValidationError):
            CourseSearchRequest(query="q", top_k=0)
        with pytest.raises(ValidationError):
            CourseSearchRequest(query="q", top_k=101)

    def test_course_search_request_threshold_out_of_range(self):
        """Test threshold validation (ge=0.0, le=1.0)."""
        with pytest.raises(ValidationError):
            CourseSearchRequest(query="q", threshold=-0.1)
        with pytest.raises(ValidationError):
            CourseSearchRequest(query="q", threshold=1.1)

    def test_course_item_full(self):
        """Test CourseItem with all fields."""
        item = CourseItem(
            course_id=1,
            course_name="数据结构",
            course_code="CS201",
            description="数据结构是计算机科学的基础课程",
            score=0.92,
        )
        assert item.course_id == 1
        assert item.course_name == "数据结构"
        assert item.course_code == "CS201"
        assert item.description == "数据结构是计算机科学的基础课程"
        assert item.score == 0.92

    def test_course_item_minimal(self):
        """Test CourseItem with only required fields."""
        item = CourseItem(course_id=2, course_name="线性代数", score=0.85)
        assert item.course_id == 2
        assert item.course_name == "线性代数"
        assert item.score == 0.85
        assert item.course_code is None
        assert item.description is None

    def test_course_search_response(self):
        """Test CourseSearchResponse structure."""
        items = [
            CourseItem(course_id=1, course_name="DS", score=0.9),
            CourseItem(course_id=2, course_name="Algo", score=0.8),
        ]
        resp = CourseSearchResponse(query="search", results=items, total=2)
        assert resp.query == "search"
        assert len(resp.results) == 2
        assert resp.total == 2
        assert resp.results[0].course_name == "DS"

    def test_course_search_response_empty(self):
        """Test CourseSearchResponse with empty results."""
        resp = CourseSearchResponse(query="no_match", results=[], total=0)
        assert resp.results == []
        assert resp.total == 0


class TestDocSearch:
    """Tests for document search schemas."""

    def test_doc_search_request_defaults(self):
        """Test DocSearchRequest default values."""
        req = DocSearchRequest(query="哈希表")
        assert req.query == "哈希表"
        assert req.top_k == 10
        assert req.threshold == 0.5
        assert req.course_id is None
        assert req.content_type is None

    def test_doc_search_request_with_course_filter(self):
        """Test DocSearchRequest with course_id filter."""
        req = DocSearchRequest(query="排序", course_id=10)
        assert req.course_id == 10

    def test_doc_search_request_with_content_type_filter(self):
        """Test DocSearchRequest with content_type filter."""
        req = DocSearchRequest(query="图论", content_type=["pdf", "pptx"])
        assert req.content_type == ["pdf", "pptx"]

    def test_doc_item_full(self):
        """Test DocItem with all fields."""
        item = DocItem(
            chunk_id="chunk-42",
            file_name="chapter1.pdf",
            item_name="1.2 时间复杂度",
            course_name="算法导论",
            chapter_name="第一章 绪论",
            text="时间复杂度是指...",
            score=0.88,
        )
        assert item.chunk_id == "chunk-42"
        assert item.item_name == "1.2 时间复杂度"
        assert item.chapter_name == "第一章 绪论"

    def test_doc_search_response(self):
        """Test DocSearchResponse structure."""
        items = [
            DocItem(
                chunk_id="c1",
                file_name="f1.pdf",
                item_name="it1",
                course_name="c1",
                chapter_name="ch1",
                text="t1",
                score=0.9,
            ),
        ]
        resp = DocSearchResponse(query="q", results=items, total=1)
        assert resp.total == 1
        assert resp.results[0].chunk_id == "c1"


class TestQuestionSearch:
    """Tests for question search schemas."""

    def test_question_search_request_defaults(self):
        """Test QuestionSearchRequest default values."""
        req = QuestionSearchRequest(query="什么是动态规划")
        assert req.query == "什么是动态规划"
        assert req.top_k == 10
        assert req.threshold == 0.5
        assert req.course_id is None
        assert req.question_type is None
        assert req.difficulty is None

    def test_question_search_request_with_filters(self):
        """Test QuestionSearchRequest with all filters."""
        req = QuestionSearchRequest(
            query="排序题",
            course_id=5,
            question_type="选择题",
            difficulty=3,
        )
        assert req.course_id == 5
        assert req.question_type == "选择题"
        assert req.difficulty == 3

    def test_question_item_full(self):
        """Test QuestionItem with all fields."""
        item = QuestionItem(
            question_id=100,
            content="下面哪种排序算法的时间复杂度是O(n log n)?",
            question_type="选择题",
            options="A. 冒泡 B. 快排 C. 插入 D. 选择",
            answer="B",
            explanation="快速排序平均时间复杂度为O(n log n)",
            knowledge_points="排序算法;时间复杂度",
            difficulty=2,
            course_name="数据结构",
            question_bank_name="期末题库",
            score=0.95,
        )
        assert item.question_id == 100
        assert item.content.startswith("下面哪种排序")
        assert item.answer == "B"
        assert item.difficulty == 2
        assert item.course_name == "数据结构"

    def test_question_item_minimal(self):
        """Test QuestionItem with minimal fields."""
        item = QuestionItem(
            question_id=1,
            content="What is 2+2?",
            score=0.99,
        )
        assert item.question_id == 1
        assert item.content == "What is 2+2?"
        assert item.score == 0.99
        assert item.question_type is None
        assert item.answer is None

    def test_question_search_response(self):
        """Test QuestionSearchResponse structure."""
        items = [
            QuestionItem(question_id=1, content="Q1", score=0.9),
            QuestionItem(question_id=2, content="Q2", score=0.8),
        ]
        resp = QuestionSearchResponse(query="搜索", results=items, total=2)
        assert resp.query == "搜索"
        assert len(resp.results) == 2
        assert resp.total == 2
