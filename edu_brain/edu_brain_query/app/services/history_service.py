from datetime import datetime, timedelta

from app.config import settings
from app.db.mongo_session import get_mongo_db
from app.models.chat_history import ChatHistory, ChatMessage, Citation


class HistoryService:
    """Manage chat history in MongoDB."""

    async def _collection(self):
        db = await get_mongo_db()
        return db.chat_histories

    async def save(
        self,
        session_id: str,
        user_id: int,
        query: str,
        response: str,
        citations: list[Citation] | None = None,
        retrieval_mode: str = "knowledge_qa",
        source_type: str = "system_knowledge",
    ) -> None:
        """Save or update a conversation session."""
        col = await self._collection()
        now = datetime.utcnow()
        ttl = now + timedelta(hours=settings.HISTORY_TTL_HOURS)

        existing = await col.find_one({"session_id": session_id})
        if existing:
            messages = existing.get("messages", [])
            messages.append({
                "role": "user",
                "content": query,
                "timestamp": now,
                "retrieval_mode": retrieval_mode,
                "source_type": None,
                "citations": [],
            })
            messages.append({
                "role": "assistant",
                "content": response,
                "timestamp": datetime.utcnow(),
                "retrieval_mode": None,
                "source_type": source_type,
                "citations": [
                    {"chunk_id": c.chunk_id, "file_name": c.file_name, "course_name": c.course_name}
                    for c in (citations or [])
                ],
            })
            await col.update_one(
                {"session_id": session_id},
                {"$set": {"messages": messages, "updated_at": now, "ttl": ttl}},
            )
        else:
            history = ChatHistory(
                user_id=user_id,
                session_id=session_id,
                messages=[
                    ChatMessage(role="user", content=query, retrieval_mode=retrieval_mode),
                    ChatMessage(role="assistant", content=response, source_type=source_type,
                                citations=citations or []),
                ],
                created_at=now,
                updated_at=now,
                ttl=ttl,
            )
            await col.insert_one(history.to_dict())

    async def get_sessions(self, user_id: int, page: int = 1, page_size: int = 20) -> dict:
        """Get paginated session list for a user."""
        col = await self._collection()
        skip = (page - 1) * page_size
        cursor = (
            col.find({"user_id": user_id})
            .sort("updated_at", -1)
            .skip(skip)
            .limit(page_size)
        )
        total = await col.count_documents({"user_id": user_id})
        sessions = []
        async for doc in cursor:
            msgs = doc.get("messages", [])
            sessions.append({
                "session_id": doc["session_id"],
                "first_message": msgs[0]["content"] if msgs else "",
                "last_message_time": doc.get("updated_at", doc.get("created_at")),
                "message_count": len(msgs),
            })
        return {"total": total, "sessions": sessions}

    async def get_session_detail(self, session_id: str) -> dict | None:
        """Get full detail of a session."""
        col = await self._collection()
        doc = await col.find_one({"session_id": session_id})
        if not doc:
            return None
        return {
            "session_id": doc["session_id"],
            "messages": doc.get("messages", []),
            "created_at": doc.get("created_at"),
        }

    async def delete_session(self, session_id: str) -> bool:
        """Delete a session. Returns True if deleted, False if not found."""
        col = await self._collection()
        result = await col.delete_one({"session_id": session_id})
        return result.deleted_count > 0
