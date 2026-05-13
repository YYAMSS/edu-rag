from fastapi import Request
from fastapi.responses import JSONResponse


class BaseAppException(Exception):
    def __init__(self, detail: str, status_code: int = 500):
        self.detail = detail
        self.status_code = status_code


class TaskNotFoundError(BaseAppException):
    def __init__(self, detail: str):
        super().__init__(detail, status_code=404)


async def base_exception_handler(request: Request, exc: BaseAppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )
