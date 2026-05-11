from datetime import datetime, timedelta
from dataclasses import dataclass, field


@dataclass
class Citation:
    chunk_id: str
    file_name: str
    course_name: str
    chapter_name: str = ""


@dataclass
class ChatMessage:
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    retrieval_mode: str | None = None
    source_type: str | None = None
    citations: list[Citation] = field(default_factory=list)


@dataclass
class ChatHistory:
    user_id: int
    session_id: str
    messages: list[ChatMessage] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    ttl: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(hours=24))

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "session_id": self.session_id,
            "messages": [
                {
                    "role": m.role,
                    "content": m.content,
                    "timestamp": m.timestamp,
                    "retrieval_mode": m.retrieval_mode,
                    "source_type": m.source_type,
                    "citations": [
                        {
                            "chunk_id": c.chunk_id,
                            "file_name": c.file_name,
                            "course_name": c.course_name,
                            "chapter_name": c.chapter_name,
                        }
                        for c in m.citations
                    ],
                }
                for m in self.messages
            ],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "ttl": self.ttl,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ChatHistory":
        messages = []
        for m in data.get("messages", []):
            citations = [
                Citation(
                    chunk_id=c.get("chunk_id", ""),
                    file_name=c.get("file_name", ""),
                    course_name=c.get("course_name", ""),
                    chapter_name=c.get("chapter_name", ""),
                )
                for c in m.get("citations", [])
            ]
            messages.append(ChatMessage(
                role=m["role"],
                content=m["content"],
                timestamp=m.get("timestamp", datetime.utcnow()),
                retrieval_mode=m.get("retrieval_mode"),
                source_type=m.get("source_type"),
                citations=citations,
            ))
        return cls(
            user_id=data["user_id"],
            session_id=data["session_id"],
            messages=messages,
            created_at=data.get("created_at", datetime.utcnow()),
            updated_at=data.get("updated_at", datetime.utcnow()),
            ttl=data.get("ttl", datetime.utcnow() + timedelta(hours=24)),
        )
