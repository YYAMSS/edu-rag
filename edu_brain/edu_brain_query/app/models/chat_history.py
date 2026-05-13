from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ChatMessage:
    role: str
    content: str
    timestamp: str = ""
    source_type: Optional[str] = None
    citations: list[dict] = field(default_factory=list)


@dataclass
class ChatSession:
    session_id: str
    messages: list[ChatMessage] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
