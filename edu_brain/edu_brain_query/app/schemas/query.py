from enum import Enum
from pydantic import BaseModel, Field


class RetrievalModeEnum(str, Enum):
    COURSE_SEARCH = "course_search"
    DOC_SEARCH = "doc_search"
    QUESTION_SEARCH = "question_search"
    KNOWLEDGE_QA = "knowledge_qa"


class SearchFilters(BaseModel):
    content_type: list[str] | None = None
    course_id: int | None = None
    item_names: list[str] | None = None


class ChatRequest(BaseModel):
    query: str
    mode: RetrievalModeEnum = RetrievalModeEnum.KNOWLEDGE_QA
    session_id: str | None = None
    filters: SearchFilters | None = None
    stream: bool = True


class SourceItem(BaseModel):
    chunk_id: str
    file_name: str
    course_name: str
    chapter_name: str
    text: str
    score: float


class Citation(BaseModel):
    chunk_id: str
    file_name: str
    course_name: str


class SSEStartEvent(BaseModel):
    session_id: str
    status: str


class SSERetrievalEvent(BaseModel):
    sources: list[SourceItem]
    source_type: str


class SSEDeltaEvent(BaseModel):
    content: str
    finish_reason: str | None = None


class SSEDoneEvent(BaseModel):
    content: str
    finish_reason: str
    citations: list[Citation]


class SSEErrorEvent(BaseModel):
    message: str
