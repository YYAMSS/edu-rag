from fastapi import Request
from fastapi.responses import JSONResponse


class BaseAppException(Exception):
    def __init__(self, detail: str, status_code: int = 500):
        self.detail = detail
        self.status_code = status_code


class AuthenticationError(BaseAppException):
    def __init__(self, detail: str = "认证失败"):
        super().__init__(detail=detail, status_code=401)


class RetrievalError(BaseAppException):
    def __init__(self, detail: str = "检索失败"):
        super().__init__(detail=detail, status_code=500)


class LLMCallError(BaseAppException):
    def __init__(self, detail: str = "LLM 调用失败"):
        super().__init__(detail=detail, status_code=502)


class SessionNotFoundError(BaseAppException):
    def __init__(self, detail: str = "会话不存在"):
        super().__init__(detail=detail, status_code=404)


class InvalidQueryError(BaseAppException):
    def __init__(self, detail: str = "查询参数不合法"):
        super().__init__(detail=detail, status_code=400)


async def base_exception_handler(request: Request, exc: BaseAppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )
