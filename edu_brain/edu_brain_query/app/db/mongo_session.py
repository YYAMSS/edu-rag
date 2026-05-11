from motor.motor_asyncio import AsyncIOMotorClient

from app.config import settings

_mongo_client: AsyncIOMotorClient | None = None


async def get_mongo_client() -> AsyncIOMotorClient:
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = AsyncIOMotorClient(settings.MONGO_URL)
    return _mongo_client


async def get_mongo_db():
    client = await get_mongo_client()
    return client.get_database("edu_rag_chat")


async def close_mongo():
    global _mongo_client
    if _mongo_client:
        _mongo_client.close()
        _mongo_client = None
