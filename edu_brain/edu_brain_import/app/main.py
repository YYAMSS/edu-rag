from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.upload import router as upload_router
from app.api.v1.tasks import router as tasks_router
from app.clients.minio_client import minio_client
from app.clients.milvus_client import milvus_client
from app.clients.neo4j_client import neo4j_client
from app.core.exceptions import BaseAppException


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    minio_client.ensure_buckets()
    milvus_client.ensure_collection()
    milvus_client.create_indexes()
    await neo4j_client.ensure_constraints()
    yield
    # Shutdown
    await neo4j_client.close()


app = FastAPI(
    title="edu-rag Ingestion Service",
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


@app.exception_handler(BaseAppException)
async def base_app_exception_handler(request: Request, exc: BaseAppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


app.include_router(upload_router)
app.include_router(tasks_router)


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "ingestion-service"}
