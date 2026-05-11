import httpx
from app.config import settings
from app.core.exceptions import AuthenticationError

DEV_USER = {"user_id": 1, "username": "dev_admin", "email": "dev@localhost", "role": "admin", "is_active": True}


async def verify_token(token: str) -> dict:
    """Send request to settings.AUTH_SERVICE_URL/verify to validate JWT.

    Returns the decoded token dict with user_id.
    Raises AuthenticationError if the token is invalid.
    """
    if settings.DEV_BYPASS_AUTH:
        return DEV_USER

    url = f"{settings.AUTH_SERVICE_URL}/verify"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                json={"token": token},
            )
            if response.status_code != 200:
                raise AuthenticationError(detail="Token 验证失败")

            data = response.json()
            if "user_id" not in data:
                raise AuthenticationError(detail="Token 中缺少 user_id")
            return data
    except httpx.TimeoutException:
        raise AuthenticationError(detail="认证服务请求超时")
    except httpx.RequestError:
        raise AuthenticationError(detail="无法连接认证服务")
    except AuthenticationError:
        raise
    except Exception as e:
        raise AuthenticationError(detail=f"Token 验证异常: {str(e)}")


async def get_current_user(authorization: str | None) -> int:
    """Extract Bearer token from the Authorization header, verify it,
    and return the authenticated user_id.

    Raises AuthenticationError if the header is missing, malformed,
    or the token is invalid.
    """
    if not authorization:
        raise AuthenticationError(detail="缺少 Authorization 头")

    if not authorization.startswith("Bearer "):
        raise AuthenticationError(detail="Authorization 头格式错误，应为 Bearer <token>")

    token = authorization[len("Bearer "):].strip()
    if not token:
        raise AuthenticationError(detail="Token 为空")

    token_data = await verify_token(token)
    return int(token_data["user_id"])
