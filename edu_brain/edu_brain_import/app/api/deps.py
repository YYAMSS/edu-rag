from fastapi import Depends, Header
from app.config import settings


async def get_current_user_dep(
    authorization: str | None = Header(default=None),
) -> int:
    if settings.DEV_BYPASS_AUTH:
        return 1  # Dev bypass: always return user_id=1
    if not authorization:
        return 0
    # TODO: Validate JWT token against auth service
    return 1
