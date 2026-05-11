from pydantic import BaseModel, Field


# ── Course Search ──────────────────────────────────────────────────────────────

class CourseSearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=10, ge=1, le=100)
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)


class CourseItem(BaseModel):
    course_id: int
    course_name: str
    course_code: str | None = None
    description: str | None = None
    score: float


class CourseSearchResponse(BaseModel):
    query: str
    results: list[CourseItem]
    total: int


# ── Document Search ────────────────────────────────────────────────────────────

class DocSearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=10, ge=1, le=100)
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    course_id: int | None = None
    content_type: list[str] | None = None


class DocItem(BaseModel):
    chunk_id: str
    file_name: str
    item_name: str
    course_name: str
    chapter_name: str
    text: str
    score: float


class DocSearchResponse(BaseModel):
    query: str
    results: list[DocItem]
    total: int


# ── Question Search ────────────────────────────────────────────────────────────

class QuestionSearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=10, ge=1, le=100)
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    course_id: int | None = None
    question_type: str | None = None
    difficulty: int | None = None


class QuestionItem(BaseModel):
    question_id: int
    content: str
    question_type: str | None = None
    options: str | None = None
    answer: str | None = None
    explanation: str | None = None
    knowledge_points: str | None = None
    difficulty: int | None = None
    course_name: str | None = None
    question_bank_name: str | None = None
    score: float


class QuestionSearchResponse(BaseModel):
    query: str
    results: list[QuestionItem]
    total: int
