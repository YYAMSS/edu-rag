from datetime import datetime
from pydantic import BaseModel, Field


class MessageItem(BaseModel):
    role: str
    content: str
    timestamp: datetime
    retrieval_mode: str | None = None
    source_type: str | None = None
    citations: list[dict] = Field(default_factory=list)


class SessionListItem(BaseModel):
    session_id: str
    first_query: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class SessionListResponse(BaseModel):
    sessions: list[SessionListItem]
    total: int


class SessionDetailResponse(BaseModel):
    session_id: str
    user_id: int
    messages: list[MessageItem]
    created_at: datetime
    updated_at: datetime
