from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db.mysql_session import get_db
from app.auth.service import AuthService


async def get_current_user_dep(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> int:
    if settings.DEV_BYPASS_AUTH:
        return 1
    if not authorization or not authorization.startswith("Bearer "):
        return 0
    token = authorization[7:]
    user = await AuthService.get_current_user(db, token)
    return user.id if user else 0
