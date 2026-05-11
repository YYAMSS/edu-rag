import httpx

from app.config import settings

DEV_USER = {"id": 1, "username": "dev_admin", "email": "dev@localhost", "role": "admin", "is_active": True}


async def verify_token(token: str) -> dict:
    """验证 JWT token，返回用户信息"""
    if settings.DEV_BYPASS_AUTH:
        return DEV_USER

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{settings.AUTH_SERVICE_URL}/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
        response.raise_for_status()
        return response.json()


async def get_current_user(token: str) -> int:
    """从 JWT token 提取 user_id"""
    user_info = await verify_token(token)
    return user_info["id"]
