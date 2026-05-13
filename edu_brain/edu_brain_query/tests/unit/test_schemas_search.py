import pytest
from pydantic import ValidationError

from app.schemas.search import CourseSearchRequest, DocSearchRequest, QuestionSearchRequest


class TestCourseSearchRequest:
    def test_defaults(self):
        req = CourseSearchRequest(query="test")
        assert req.query == "test"
        assert req.top_k == 10
        assert req.threshold == 0.5

    def test_custom(self):
        req = CourseSearchRequest(query="math", top_k=20, threshold=0.7)
        assert req.top_k == 20
        assert req.threshold == 0.7


class TestDocSearchRequest:
    def test_defaults(self):
        req = DocSearchRequest(query="test")
        assert req.query == "test"
        assert req.course_id is None
        assert req.content_type is None

    def test_with_filters(self):
        req = DocSearchRequest(query="hash", course_id=10, content_type="pdf")
        assert req.course_id == 10
        assert req.content_type == "pdf"


class TestQuestionSearchRequest:
    def test_defaults(self):
        req = QuestionSearchRequest(query="dp")
        assert req.query == "dp"
        assert req.question_type is None
        assert req.difficulty is None

    def test_with_filters(self):
        req = QuestionSearchRequest(
            query="sort",
            course_id=5,
            question_type="single_choice",
            difficulty=3,
            question_bank_name="final",
        )
        assert req.course_id == 5
        assert req.question_type == "single_choice"
        assert req.difficulty == 3
