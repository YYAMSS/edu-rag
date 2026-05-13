from pydantic import BaseModel


class HistorySessionItem(BaseModel):
    session_id: str
    first_message: str
    last_message_time: str
    message_count: int


class HistoryListResponse(BaseModel):
    total: int
    items: list[HistorySessionItem]


class HistoryMessage(BaseModel):
    role: str
    content: str
    timestamp: str
    source_type: str | None = None
    citations: list[dict] | None = None


class SessionDetailResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]
    created_at: str
