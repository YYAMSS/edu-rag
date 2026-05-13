from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.exceptions import BaseAppException


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    from app.db.mongo_session import close_mongo
    from app.db.neo4j_session import close_neo4j
    await close_mongo()
    await close_neo4j()


def create_app() -> FastAPI:
    app = FastAPI(
        title="EduRAG Query Service",
        version="2.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from app.core.exceptions import base_exception_handler
    app.add_exception_handler(BaseAppException, base_exception_handler)

    from app.auth.router import router as auth_router
    from app.api.v1.query import router as query_router
    from app.api.v1.search import router as search_router
    from app.api.v1.history import router as history_router

    app.include_router(auth_router)
    app.include_router(query_router, prefix="/api/v1")
    app.include_router(search_router, prefix="/api/v1")
    app.include_router(history_router, prefix="/api/v1")

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "query-service"}

    return app


app = create_app()
