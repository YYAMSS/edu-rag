from fastapi import Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_token, get_current_user
from app.db.session import get_db


async def get_current_user_dep(authorization: str = Header(...)) -> int:
    """FastAPI dependency: extract user_id from JWT Bearer token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    token = authorization.replace("Bearer ", "")
    try:
        return await get_current_user(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
