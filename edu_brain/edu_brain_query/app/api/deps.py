from fastapi import Header

from app.core.exceptions import AuthenticationError
from app.core.security import get_current_user


async def get_db():
    from app.db.mysql_session import get_db as _get_db

    async for session in _get_db():
        yield session


async def get_current_user_dep(authorization: str = Header(None)) -> int:
    """FastAPI dependency: extract and validate JWT, return user_id."""
    if not authorization:
        raise AuthenticationError("缺少认证信息")
    return await get_current_user(authorization)
