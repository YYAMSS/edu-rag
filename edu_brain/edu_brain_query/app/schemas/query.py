from pydantic import BaseModel
from typing import Literal

RetrievalMode = Literal["course_search", "doc_search", "question_search", "knowledge_qa"]


class ChatFilters(BaseModel):
    course_id: int | None = None
    project_id: int | None = None
    chapter_name: str | None = None
    question_bank_name: str | None = None
    content_type: list[str] | None = None


class ChatRequest(BaseModel):
    query: str
    mode: RetrievalMode = "knowledge_qa"
    session_id: str | None = None
    filters: ChatFilters | None = None
    stream: bool = True
