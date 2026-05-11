"""
MongoDB client — chat‑history CRUD via Motor (async).
"""

from datetime import datetime, timedelta

from motor.motor_asyncio import AsyncIOMotorClient

from app.config import settings


class MongoClient:
    """Async MongoDB helper for persisting chat histories."""

    DB_NAME = "edu_rag_chat"
    COLLECTION_NAME = "chat_histories"

    def __init__(self):
        self._client: AsyncIOMotorClient | None = None
        self._db = None
        self._collection = None

    async def _get_collection(self):
        """Lazy‑init the Motor client, database, and collection."""
        if self._client is None:
            self._client = AsyncIOMotorClient(settings.MONGO_URL)
            self._db = self._client[self.DB_NAME]
            self._collection = self._db[self.COLLECTION_NAME]
        return self._collection

    async def insert_chat_history(self, history: dict) -> str:
        """Insert a new chat‑history document.  Returns the inserted ID."""
        collection = await self._get_collection()
        history.setdefault("created_at", datetime.utcnow())
        history.setdefault("updated_at", datetime.utcnow())
        history.setdefault(
            "ttl", datetime.utcnow() + timedelta(hours=settings.HISTORY_TTL_HOURS)
        )
        result = await collection.insert_one(history)
        return str(result.inserted_id)

    async def find_history_by_session(self, session_id: str) -> dict | None:
        """Retrieve a chat history by its *session_id*."""
        collection = await self._get_collection()
        return await collection.find_one({"session_id": session_id})

    async def find_sessions_by_user(
        self, user_id: int, page: int = 1, page_size: int = 20
    ) -> list[dict]:
        """Return paginated chat histories for a given *user_id*."""
        collection = await self._get_collection()
        skip = (page - 1) * page_size
        cursor = (
            collection.find({"user_id": user_id})
            .sort("updated_at", -1)
            .skip(skip)
            .limit(page_size)
        )
        return await cursor.to_list(length=page_size)

    async def update_history(self, session_id: str, messages: list) -> int:
        """Replace the messages array for the specified session.

        Returns the number of documents modified.
        """
        collection = await self._get_collection()
        result = await collection.update_one(
            {"session_id": session_id},
            {
                "$set": {
                    "messages": messages,
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        return result.modified_count

    async def delete_history(self, session_id: str) -> int:
        """Remove a chat history by *session_id*.

        Returns the number of documents deleted.
        """
        collection = await self._get_collection()
        result = await collection.delete_one({"session_id": session_id})
        return result.deleted_count

    async def create_ttl_index(self):
        """Create a TTL index on the ``ttl`` field with expireAfterSeconds=0.

        MongoDB will automatically remove documents whose ``ttl`` timestamp
        has passed.
        """
        collection = await self._get_collection()
        await collection.create_index("ttl", expireAfterSeconds=0)
