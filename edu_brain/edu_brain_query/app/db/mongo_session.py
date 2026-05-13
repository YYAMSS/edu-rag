from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

_mongo_client: AsyncIOMotorClient | None = None


def get_mongo_db():
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = AsyncIOMotorClient(settings.MONGO_URL)
    return _mongo_client.edu_rag_chat


async def close_mongo():
    global _mongo_client
    if _mongo_client:
        _mongo_client.close()
        _mongo_client = None
