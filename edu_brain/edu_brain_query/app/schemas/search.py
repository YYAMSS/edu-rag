from pydantic import BaseModel


class CourseSearchRequest(BaseModel):
    query: str
    top_k: int = 10
    threshold: float | None = 0.5


class DocSearchRequest(BaseModel):
    query: str
    top_k: int = 10
    threshold: float | None = 0.5
    course_id: int | None = None
    content_type: str | None = None


class QuestionSearchRequest(BaseModel):
    query: str
    top_k: int = 10
    threshold: float | None = 0.5
    course_id: int | None = None
    question_type: str | None = None
    difficulty: int | None = None
    question_bank_name: str | None = None
