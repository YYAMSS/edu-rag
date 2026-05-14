# EduRAG Services Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build import service (edu_brain_import) and query service (edu_brain_query) with TDD, aligned to 技术问答交互.md Parts 4/5/6. Services run directly in conda env `RAG` on WSL, connecting to Docker containers via localhost.

**Architecture:** Import service uses FastAPI + LangGraph 5-node pipeline + Celery workers for async document processing. Query service uses FastAPI + LangGraph retrieval graph (vector/HyDE/KG/web nodes → RRF fusion → BGE reranker → DeepSeek LLM) + integrated JWT auth. Frontend is already generated — only API alignment needed.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.0 async, aiomysql, Celery + Redis, Milvus (pymilvus), Neo4j 5.x, MinIO, MongoDB (motor), LangGraph, BGE-M3, httpx

**Exec Environment:** conda env `RAG`, services started via `uvicorn` from `edu_brain/edu_brain_import` and `edu_brain/edu_brain_query`, all Docker containers on `edu-rag-net` accessed via `localhost` port mappings.

**Config (.env at repo root):**
```
MYSQL_ROOT_PASSWORD=RootPass2024!
MYSQL_PASSWORD=EduPass2024!
NEO4J_PASSWORD=Neo4jPass2024!
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
MONGO_INITDB_ROOT_USERNAME=mongo_admin
MONGO_INITDB_ROOT_PASSWORD=MongoPass2024!
LLM_API_KEY=sk-2ed62896ac234f5493b37c156025ce16
LLM_BASE_URL=https://api.deepseek.com
DEV_BYPASS_AUTH=true
JWT_SECRET=edu-rag-jwt-secret-dev
```

---

## Phase 0: Environment Setup

### Task 0: Install missing packages

- [ ] Install all missing packages into conda RAG env

Run: `conda run -n RAG pip install sqlalchemy[asyncio] aiomysql celery redis alembic motor passlib[bcrypt] python-jose[cryptography] email-validator httpx pydantic-settings python-multipart`

- [ ] Verify all packages import correctly

Run: `conda run -n RAG python -c "import sqlalchemy, aiomysql, celery, redis, alembic, motor, passlib, jose, email_validator; print('All packages OK')"`

- [ ] Write .env at repo root

---
## Phase 1: Import Service — Config + DB Models

### Task 1: Config (config.py)

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/config.py`
- Create: `edu_brain/edu_brain_import/tests/unit/test_config.py`

- [ ] **Step 1: Write config test**

Create `tests/unit/test_config.py`:

```python
import os

def test_settings_defaults():
    from app.config import Settings
    s = Settings()
    assert s.MILVUS_HOST == "localhost"
    assert s.MILVUS_PORT == 19530
    assert s.MAX_FILE_SIZE == 50 * 1024 * 1024
    assert s.MAX_FILE_COUNT == 20
    assert s.DEV_BYPASS_AUTH is True
    assert s.LLM_BASE_URL == "https://api.deepseek.com"
    assert s.LLM_MODEL == "deepseek-v4-pro"

def test_mysql_database_url():
    from app.config import Settings
    s = Settings()
    assert "mysql+aiomysql" in s.DATABASE_URL
    assert "edu_rag" in s.DATABASE_URL
```

- [ ] **Step 2: Run tests → FAIL**

Run: `cd edu_brain/edu_brain_import && conda run -n RAG python -m pytest tests/unit/test_config.py -v`
Expected: FAIL (old config has different defaults)

- [ ] **Step 3: Overwrite config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "mysql+aiomysql://edu_user:EduPass2024!@localhost:3306/edu_rag"

    # Milvus
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_RAW: str = "edu-rag-raw"
    MINIO_BUCKET_CONVERTED: str = "edu-rag-converted"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "Neo4jPass2024!"

    # BGE-M3
    BGE_M3_MODEL_PATH: str = "BAAI/bge-m3"

    # MinerU / Office2MD
    MINERU_ENDPOINT: str = "http://localhost:8080"
    OFFICE2MD_ENDPOINT: str = "http://localhost:8080"

    # Auth service URL (for cross-service JWT verification)
    AUTH_SERVICE_URL: str = "http://localhost:8002"

    # Dev mode
    DEV_BYPASS_AUTH: bool = True

    # LLM
    LLM_API_KEY: str = "sk-2ed62896ac234f5493b37c156025ce16"
    LLM_BASE_URL: str = "https://api.deepseek.com"
    LLM_MODEL: str = "deepseek-v4-pro"

    # File limits
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    MAX_FILE_COUNT: int = 20

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
```

- [ ] **Step 4: Run tests → PASS**

Run: `cd edu_brain/edu_brain_import && conda run -n RAG python -m pytest tests/unit/test_config.py -v`

- [ ] **Step 5: Commit**

```bash
git add edu_brain/edu_brain_import/app/config.py edu_brain/edu_brain_import/tests/unit/test_config.py
git commit -m "feat(import): update config with local dev settings"
```

### Task 2: Models — base, task, document, chunk, question

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/models/base.py`
- Overwrite: `edu_brain/edu_brain_import/app/models/task.py`
- Overwrite: `edu_brain/edu_brain_import/app/models/document.py`
- Overwrite: `edu_brain/edu_brain_import/app/models/chunk.py`
- Overwrite: `edu_brain/edu_brain_import/app/models/question.py`
- Overwrite: `edu_brain/edu_brain_import/app/models/__init__.py`
- Overwrite: `edu_brain/edu_brain_import/tests/unit/test_models_task.py`
- Overwrite: `edu_brain/edu_brain_import/tests/unit/test_models_document.py`
- Overwrite: `edu_brain/edu_brain_import/tests/unit/test_models_chunk.py`
- Overwrite: `edu_brain/edu_brain_import/tests/unit/test_models_question.py`

- [ ] **Step 1: Update base.py with naming convention and UUID PK generation**

```python
from datetime import datetime
from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 2: Update task.py — add task_type column**

The model adds `task_type` ENUM('single','batch') and uses `TimestampMixin`:

```python
import enum
from datetime import datetime
from sqlalchemy import BigInteger, Integer, String, DateTime, Enum, JSON, func
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class TaskStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    partial_success = "partial_success"
    success = "success"
    failed = "failed"


class TaskType(str, enum.Enum):
    single = "single"
    batch = "batch"


class IngestionTask(Base, TimestampMixin):
    __tablename__ = "ingestion_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_name: Mapped[str] = mapped_column(String(255), nullable=False)
    task_type: Mapped[TaskType] = mapped_column(
        Enum(TaskType), default=TaskType.single, nullable=False, index=True
    )
    created_by: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.pending, nullable=False, index=True
    )
    total_files: Mapped[int] = mapped_column(Integer, default=0)
    success_files: Mapped[int] = mapped_column(Integer, default=0)
    failed_files: Mapped[int] = mapped_column(Integer, default=0)
    retry_files: Mapped[int] = mapped_column(Integer, default=0)
    error_log: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
```

- [ ] **Step 3: Update document.py — add source_hash, version, expand file_type enum**

```python
import enum
from datetime import datetime
from sqlalchemy import BigInteger, Integer, String, DateTime, Enum, Text, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class FileType(str, enum.Enum):
    pdf = "pdf"
    word = "word"
    ppt = "ppt"
    markdown = "markdown"
    excel = "excel"
    html = "html"
    image = "image"


class ContentType(str, enum.Enum):
    course_intro = "course_intro"
    doc_fragment = "doc_fragment"
    project_material = "project_material"
    question = "question"


class ParseStatus(str, enum.Enum):
    pending = "pending"
    converting = "converting"
    chunking = "chunking"
    extracting = "extracting"
    embedding = "embedding"
    success = "success"
    failed = "failed"
    retrying = "retrying"


class DocStatus(str, enum.Enum):
    active = "active"
    deprecated = "deprecated"
    archived = "archived"


class Document(Base, TimestampMixin):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("ingestion_tasks.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[FileType] = mapped_column(Enum(FileType), nullable=False, index=True)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    source_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    minio_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    minio_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    converted_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    content_type: Mapped[ContentType] = mapped_column(Enum(ContentType), nullable=False, index=True)
    course_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    project_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    chapter_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    question_bank_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    parse_status: Mapped[ParseStatus] = mapped_column(
        Enum(ParseStatus), default=ParseStatus.pending, nullable=False, index=True
    )
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    version: Mapped[int] = mapped_column(Integer, default=1)
    doc_status: Mapped[DocStatus] = mapped_column(
        Enum(DocStatus), default=DocStatus.active, nullable=False, index=True
    )

    task: Mapped["IngestionTask"] = relationship("IngestionTask", backref="documents")
```

- [ ] **Step 4: Update chunk.py — add contextual_header, content_type, course_id**

```python
import enum
from sqlalchemy import BigInteger, Integer, String, Text, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class EmbeddingStatus(str, enum.Enum):
    pending = "pending"
    success = "success"
    failed = "failed"


class Chunk(Base, TimestampMixin):
    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    item_name: Mapped[str] = mapped_column(String(255), nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    contextual_header: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    course_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    milvus_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    embedding_status: Mapped[EmbeddingStatus] = mapped_column(
        Enum(EmbeddingStatus), default=EmbeddingStatus.pending, nullable=False
    )

    document: Mapped["Document"] = relationship("Document", backref="chunks")
```

- [ ] **Step 5: Update question.py — add programming type, normalize options JSON**

```python
import enum
from sqlalchemy import BigInteger, Integer, String, Text, Enum, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class QuestionType(str, enum.Enum):
    single_choice = "single_choice"
    multiple_choice = "multiple_choice"
    true_false = "true_false"
    fill_blank = "fill_blank"
    short_answer = "short_answer"
    programming = "programming"


class Question(Base, TimestampMixin):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_code: Mapped[str] = mapped_column(String(128), nullable=False)
    question_type: Mapped[QuestionType] = mapped_column(Enum(QuestionType), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    course_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    question_bank_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    difficulty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    knowledge_points: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    milvus_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    document: Mapped["Document"] = relationship("Document", backref="questions")
```

- [ ] **Step 6: Update __init__.py**

```python
from app.models.base import Base, TimestampMixin
from app.models.task import IngestionTask, TaskStatus, TaskType
from app.models.document import Document, FileType, ContentType, ParseStatus, DocStatus
from app.models.chunk import Chunk, EmbeddingStatus
from app.models.question import Question, QuestionType

__all__ = [
    "Base", "TimestampMixin",
    "IngestionTask", "TaskStatus", "TaskType",
    "Document", "FileType", "ContentType", "ParseStatus", "DocStatus",
    "Chunk", "EmbeddingStatus",
    "Question", "QuestionType",
]
```

- [ ] **Step 7: Update model tests**

Update `tests/unit/test_models_task.py`:
```python
import pytest
from app.models.task import IngestionTask, TaskStatus, TaskType


def test_task_defaults():
    task = IngestionTask(task_name="test", created_by=1)
    assert task.status == TaskStatus.pending
    assert task.task_type == TaskType.single
    assert task.total_files == 0
    assert task.success_files == 0
    assert task.failed_files == 0


def test_task_status_enum():
    assert TaskStatus.pending.value == "pending"
    assert TaskStatus.success.value == "success"
    assert TaskStatus.failed.value == "failed"


def test_task_type_enum():
    assert TaskType.single.value == "single"
    assert TaskType.batch.value == "batch"
```

Update `tests/unit/test_models_document.py`:
```python
import pytest
from app.models.document import Document, FileType, ContentType, ParseStatus, DocStatus


def test_document_defaults():
    doc = Document(
        task_id=1, file_name="test.pdf", file_type=FileType.pdf,
        file_size=1024, source_hash="abc123", minio_path="raw/test.pdf",
        content_type=ContentType.course_intro,
    )
    assert doc.parse_status == ParseStatus.pending
    assert doc.doc_status == DocStatus.active
    assert doc.version == 1
    assert doc.retry_count == 0


def test_file_type_enum():
    assert FileType.pdf.value == "pdf"
    assert FileType.excel.value == "excel"
    assert FileType.html.value == "html"
    assert FileType.image.value == "image"
```

Update `tests/unit/test_models_chunk.py`:
```python
import pytest
from app.models.chunk import Chunk, EmbeddingStatus


def test_chunk_defaults():
    chunk = Chunk(
        document_id=1, chunk_index=0, item_name="导数定义",
        chunk_text="导数是微积分的基本概念...",
    )
    assert chunk.embedding_status == EmbeddingStatus.pending
    assert chunk.contextual_header is None
```

Update `tests/unit/test_models_question.py`:
```python
import pytest
from app.models.question import Question, QuestionType


def test_question_types():
    assert QuestionType.single_choice.value == "single_choice"
    assert QuestionType.programming.value == "programming"


def test_question_options_format():
    q = Question(
        document_id=1, question_code="Q001",
        question_type=QuestionType.single_choice,
        content="What is 2+2?", options={"A": "3", "B": "4", "C": "5", "D": "6"},
        answer="B", difficulty=1,
    )
    assert q.options["B"] == "4"
    assert q.difficulty == 1
```

- [ ] **Step 8: Run model tests → PASS**

Run: `cd edu_brain/edu_brain_import && conda run -n RAG python -m pytest tests/unit/test_models_*.py -v`

- [ ] **Step 9: Commit**

### Task 3: Database session + Alembic migration

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/db/session.py`
- Overwrite: `edu_brain/edu_brain_import/app/db/__init__.py`

- [ ] **Step 1: Write session.py**

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False, pool_size=10, max_overflow=20)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()
```

- [ ] **Step 2: Add DB tables columns (Alembic migration)**

The MySQL tables already exist from init-scripts. New columns needed on `ingestion_tasks`: `task_type`. On `documents`: `source_hash`, `version`, `doc_status`. On `chunks`: `contextual_header`, `content_type`, `course_id`, `source_hash`.

Run migration SQL:
```sql
ALTER TABLE ingestion_tasks ADD COLUMN task_type ENUM('single','batch') DEFAULT 'single' AFTER task_name;
ALTER TABLE documents ADD COLUMN source_hash VARCHAR(64) AFTER file_size;
ALTER TABLE documents ADD COLUMN version INT DEFAULT 1 AFTER retry_count;
ALTER TABLE documents ADD COLUMN doc_status ENUM('active','deprecated','archived') DEFAULT 'active' AFTER version;
ALTER TABLE chunks ADD COLUMN contextual_header VARCHAR(500) AFTER chunk_text;
ALTER TABLE chunks ADD COLUMN content_type VARCHAR(32) AFTER contextual_header;
ALTER TABLE chunks ADD COLUMN course_id BIGINT UNSIGNED AFTER content_type;
ALTER TABLE chunks ADD COLUMN source_hash VARCHAR(64) AFTER milvus_id;
ALTER TABLE documents MODIFY COLUMN file_type ENUM('pdf','word','ppt','markdown','excel','html','image') NOT NULL;
ALTER TABLE questions MODIFY COLUMN question_type ENUM('single_choice','multiple_choice','true_false','fill_blank','short_answer','programming') NOT NULL;
```

Run: `docker exec edu-rag-mysql mysql -u edu_user -pEduPass2024! edu_rag -e "..."` for each ALTER.

- [ ] **Step 3: Verify schema updated**

Run: `docker exec edu-rag-mysql mysql -u edu_user -pEduPass2024! edu_rag -e "DESCRIBE documents;"` and check `source_hash`, `version`, `doc_status` columns exist.

- [ ] **Step 4: Commit**

---

## Phase 2: Import Service — Clients

### Task 4: MinIO Client

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/clients/minio_client.py`
- Create: `edu_brain/edu_brain_import/tests/unit/test_minio_client.py`

- [ ] **Step 1: Write test**

```python
import pytest
from unittest.mock import MagicMock, patch

def test_ensure_buckets_creates_raw_and_converted():
    from app.clients.minio_client import MinioClient
    with patch("app.clients.minio_client.Minio") as mock_minio:
        client = MinioClient()
        client._client = mock_minio.return_value
        mock_minio.return_value.bucket_exists.side_effect = [False, False]
        client.ensure_buckets()
        assert mock_minio.return_value.make_bucket.call_count == 2

def test_upload_file_returns_path():
    from app.clients.minio_client import MinioClient
    with patch("app.clients.minio_client.Minio") as mock_minio:
        client = MinioClient()
        client._client = mock_minio.return_value
        mock_minio.return_value.fput_object.return_value = None
        path = client.upload_file("bucket", "test.pdf", "/tmp/test.pdf", "application/pdf")
        assert "test.pdf" in path
```

- [ ] **Step 2: Write client**

```python
import os
from minio import Minio
from minio.error import S3Error
from app.config import settings


class MinioClient:
    def __init__(self):
        self.endpoint = settings.MINIO_ENDPOINT
        self.access_key = settings.MINIO_ACCESS_KEY
        self.secret_key = settings.MINIO_SECRET_KEY
        self._client: Minio | None = None

    @property
    def client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=False,
            )
        return self._client

    def ensure_buckets(self):
        for bucket in [settings.MINIO_BUCKET_RAW, settings.MINIO_BUCKET_CONVERTED]:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)

    def upload_file(self, bucket: str, object_name: str, file_path: str, content_type: str) -> str:
        self.client.fput_object(bucket, object_name, file_path, content_type)
        return f"{bucket}/{object_name}"

    def download_file(self, bucket: str, object_name: str, local_path: str) -> str:
        self.client.fget_object(bucket, object_name, local_path)
        return local_path

    def get_presigned_url(self, bucket: str, object_name: str, expires: int = 3600) -> str:
        return self.client.presigned_get_object(bucket, object_name, expires=expires)


minio_client = MinioClient()
```

- [ ] **Step 3: Run tests → PASS**
- [ ] **Step 4: Commit**

### Task 5: Milvus Client

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/clients/milvus_client.py`
- Create: `edu_brain/edu_brain_import/tests/unit/test_milvus_client.py`

- [ ] **Step 1: Write test**

```python
import pytest
from unittest.mock import MagicMock, patch

def test_milvus_client_has_collection():
    from app.clients.milvus_client import MilvusClient
    client = MilvusClient()
    assert client.collection_name == "edu_rag_chunks"

def test_ensure_collection_creates_if_missing():
    from app.clients.milvus_client import MilvusClient
    with patch("app.clients.milvus_client.connections") as mc, \
         patch("app.clients.milvus_client.Collection") as mc2, \
         patch("app.clients.milvus_client.utility") as mu:
        mu.has_collection.return_value = False
        client = MilvusClient()
        client.ensure_collection()
        assert mu.has_collection.called
```

- [ ] **Step 2: Write Milvus client with dense+sparse vector schema**

```python
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility
from app.config import settings


class MilvusClient:
    def __init__(self):
        self.host = settings.MILVUS_HOST
        self.port = settings.MILVUS_PORT
        self.collection_name = "edu_rag_chunks"

    def _connect(self):
        connections.connect("default", host=self.host, port=self.port)

    def ensure_collection(self):
        self._connect()
        if not utility.has_collection(self.collection_name):
            fields = [
                FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=128),
                FieldSchema(name="chunk_id", dtype=DataType.INT64),
                FieldSchema(name="document_id", dtype=DataType.INT64),
                FieldSchema(name="item_name", dtype=DataType.VARCHAR, max_length=255),
                FieldSchema(name="content_type", dtype=DataType.VARCHAR, max_length=32),
                FieldSchema(name="course_id", dtype=DataType.VARCHAR, max_length=64),
                FieldSchema(name="dense_vector", dtype=DataType.FLOAT_VECTOR, dim=1024),
                FieldSchema(name="sparse_vector", dtype=DataType.SPARSE_FLOAT_VECTOR),
                FieldSchema(name="chunk_text", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="file_name", dtype=DataType.VARCHAR, max_length=500),
            ]
            schema = CollectionSchema(fields, description="EduRAG chunks")
            Collection(self.collection_name, schema)

    def create_indexes(self):
        self._connect()
        col = Collection(self.collection_name)
        dense_index = {"index_type": "IVF_FLAT", "metric_type": "IP", "params": {"nlist": 128}}
        col.create_index("dense_vector", dense_index)
        sparse_index = {"index_type": "SPARSE_INVERTED_INDEX", "metric_type": "IP"}
        col.create_index("sparse_vector", sparse_index)

    def insert(self, data: list[dict]) -> list[str]:
        self._connect()
        col = Collection(self.collection_name)
        return col.insert(data).primary_keys

    def search(self, dense_vector, sparse_vector, top_k=20, expr=None):
        self._connect()
        col = Collection(self.collection_name)
        col.load()
        results = col.hybrid_search(
            reqs=[
                {"vector": dense_vector, "anns_field": "dense_vector", "params": {"nprobe": 16}, "limit": top_k},
                {"vector": sparse_vector, "anns_field": "sparse_vector", "params": {"drop_ratio_search": 0.2}, "limit": top_k},
            ],
            rerank={"strategy": "rrf", "params": {"k": 60}},
            expr=expr,
            output_fields=["chunk_id", "document_id", "item_name", "content_type", "chunk_text", "file_name"],
            limit=top_k,
        )
        return results


milvus_client = MilvusClient()
```

- [ ] **Step 3: Run tests → PASS**
- [ ] **Step 4: Commit**

### Task 6: Neo4j, BGE-M3, MinerU, Office2MD Clients

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/clients/neo4j_client.py`
- Overwrite: `edu_brain/edu_brain_import/app/clients/bge_m3_client.py`
- Overwrite: `edu_brain/edu_brain_import/app/clients/mineru_client.py`
- Overwrite: `edu_brain/edu_brain_import/app/clients/office2md_client.py`

These clients follow the existing skeleton pattern with corrected config values and proper error handling.

**neo4j_client.py:**
```python
from neo4j import AsyncGraphDatabase
from app.config import settings


class Neo4jClient:
    def __init__(self):
        self.driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )

    async def ensure_constraints(self):
        async with self.driver.session() as session:
            await session.run(
                "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Course) REQUIRE c.name IS UNIQUE"
            )
            await session.run(
                "CREATE CONSTRAINT IF NOT EXISTS FOR (k:KnowledgePoint) REQUIRE k.name IS UNIQUE"
            )

    async def create_entities(self, entities: list[dict]):
        async with self.driver.session() as session:
            for entity in entities:
                await session.run(
                    """
                    MERGE (k:KnowledgePoint {name: $name})
                    MERGE (c:Course {name: $course_name})
                    MERGE (k)-[:BELONGS_TO]->(c)
                    """,
                    name=entity["name"],
                    course_name=entity.get("course_name", "Unknown"),
                )

    async def close(self):
        await self.driver.close()


neo4j_client = Neo4jClient()
```

**bge_m3_client.py** — embeds text into dense (1024d) and sparse vectors:
```python
from FlagEmbedding import BGEM3FlagModel
from app.config import settings


class BGEM3Client:
    def __init__(self):
        self._model: BGEM3FlagModel | None = None

    @property
    def model(self) -> BGEM3FlagModel:
        if self._model is None:
            self._model = BGEM3FlagModel(
                settings.BGE_M3_MODEL_PATH,
                use_fp16=True,
            )
        return self._model

    def embed(self, texts: list[str]) -> list[dict]:
        output = self.model.encode(texts, return_dense=True, return_sparse=True)
        results = []
        for i, text in enumerate(texts):
            results.append({
                "dense": output["dense_vecs"][i].tolist(),
                "sparse": dict(output["lexical_weights"][i]) if output.get("lexical_weights") else {},
            })
        return results


bge_m3_client = BGEM3Client()
```

**mineru_client.py** and **office2md_client.py** — HTTP clients calling external services for document conversion. In dev mode where MinerU/Office2MD may not be running, these fall back gracefully.

- [ ] **Step 1: Write & run tests for each client → PASS**
- [ ] **Step 2: Commit**

---

## Phase 3: Import Service — Core Services

### Task 7: UploadService + FormatValidator

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/services/upload_service.py`
- Overwrite: `edu_brain/edu_brain_import/app/services/format_validator.py`
- Create: `edu_brain/edu_brain_import/tests/unit/test_upload_service.py`
- Create: `edu_brain/edu_brain_import/tests/unit/test_format_validator.py`

- [ ] **Step 1: Write format_validator test**

```python
import pytest
from app.services.format_validator import FormatValidator
from app.core.exceptions import UnsupportedFileTypeError, FileTooLargeError, TooManyFilesError

def test_valid_extensions():
    assert FormatValidator.is_supported("pdf") is True
    assert FormatValidator.is_supported("doc") is True
    assert FormatValidator.is_supported("docx") is True
    assert FormatValidator.is_supported("exe") is False

def test_file_size_limit():
    FormatValidator.validate_size(10 * 1024 * 1024)  # 10MB OK
    with pytest.raises(FileTooLargeError):
        FormatValidator.validate_size(51 * 1024 * 1024)  # 51MB too big

def test_file_count_limit():
    FormatValidator.validate_count(15)  # OK
    with pytest.raises(TooManyFilesError):
        FormatValidator.validate_count(25)  # too many
```

- [ ] **Step 2: Write format_validator.py**

```python
from app.core.exceptions import UnsupportedFileTypeError, FileTooLargeError, TooManyFilesError
from app.config import settings

SUPPORTED_EXTENSIONS = [
    "pdf", "doc", "docx", "ppt", "pptx", "md", "txt", "html",
    "png", "jpg", "jpeg", "gif", "bmp", "xlsx", "xls",
]

EXTENSION_TO_FILETYPE = {
    "pdf": "pdf", "doc": "word", "docx": "word",
    "ppt": "ppt", "pptx": "ppt", "md": "markdown", "txt": "markdown",
    "html": "html", "htm": "html",
    "png": "image", "jpg": "image", "jpeg": "image", "gif": "image", "bmp": "image",
    "xlsx": "excel", "xls": "excel",
}


class FormatValidator:
    @staticmethod
    def is_supported(extension: str) -> bool:
        return extension.lower().lstrip(".") in SUPPORTED_EXTENSIONS

    @staticmethod
    def get_file_type(filename: str) -> str:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        return EXTENSION_TO_FILETYPE.get(ext, "markdown")

    @staticmethod
    def validate_size(file_size: int):
        if file_size > settings.MAX_FILE_SIZE:
            raise FileTooLargeError(
                f"File size {file_size} exceeds limit {settings.MAX_FILE_SIZE}"
            )

    @staticmethod
    def validate_count(count: int):
        if count > settings.MAX_FILE_COUNT:
            raise TooManyFilesError(
                f"File count {count} exceeds limit {settings.MAX_FILE_COUNT}"
            )
```

- [ ] **Step 3: Write upload_service test** — mock MinIO, DB session, verify task/document creation

- [ ] **Step 4: Write upload_service.py** — handles file receive, MinIO upload, task/document creation, Celery dispatch

```python
import hashlib
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.task import IngestionTask, TaskType
from app.models.document import Document
from app.config import settings
from app.clients.minio_client import minio_client
from app.services.format_validator import FormatValidator
from app.core.exceptions import UnsupportedFileTypeError


class UploadService:
    @staticmethod
    async def receive(
        db: AsyncSession,
        files: list[UploadFile],
        metadata: dict,
        user_id: int,
    ) -> dict:
        n = len(files)
        FormatValidator.validate_count(n)

        task = IngestionTask(
            task_name=metadata["task_name"],
            task_type=TaskType.batch if n > 1 else TaskType.single,
            created_by=user_id,
            total_files=n,
            status="processing",
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)

        file_details = []
        for f in files:
            content = await f.read()
            file_size = len(content)
            FormatValidator.validate_size(file_size)

            ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
            if not FormatValidator.is_supported(ext):
                raise UnsupportedFileTypeError(
                    f"Unsupported file type: {ext}",
                    file_name=f.filename,
                )

            source_hash = hashlib.sha256(content).hexdigest()
            file_type = FormatValidator.get_file_type(f.filename)
            object_name = f"{task.id}/{f.filename}"

            import tempfile, os
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            minio_client.upload_file(
                settings.MINIO_BUCKET_RAW, object_name, tmp_path,
                f"application/octet-stream",
            )
            os.unlink(tmp_path)

            doc = Document(
                task_id=task.id,
                file_name=f.filename,
                file_type=file_type,
                file_size=file_size,
                source_hash=source_hash,
                minio_path=f"{settings.MINIO_BUCKET_RAW}/{object_name}",
                content_type=metadata.get("content_type", "doc_fragment"),
                course_id=metadata.get("course_id"),
                project_id=metadata.get("project_id"),
                chapter_name=metadata.get("chapter_name"),
                question_bank_name=metadata.get("question_bank_name"),
            )
            db.add(doc)
            file_details.append({"file_name": f.filename, "file_id": None, "status": "pending"})

        await db.commit()

        # Dispatch Celery task for each document
        from app.workers.celery_tasks import process_document
        for doc in task.documents:
            process_document.delay(doc.id)

        return {
            "task_id": task.id,
            "task_name": task.task_name,
            "total_files": task.total_files,
            "file_details": file_details,
        }

    @staticmethod
    async def receive_batch(db, files, metadata, task_name, user_id):
        # Similar to receive but files are dicts with file_url, file_name, file_type
        n = len(files)
        FormatValidator.validate_count(n)
        task = IngestionTask(
            task_name=task_name,
            task_type=TaskType.batch,
            created_by=user_id,
            total_files=n,
            status="processing",
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)

        for f in files:
            doc = Document(
                task_id=task.id,
                file_name=f["file_name"],
                file_type=FormatValidator.get_file_type(f["file_name"]),
                file_size=0,
                source_hash=hashlib.sha256(f["file_url"].encode()).hexdigest(),
                minio_path=f["file_url"],
                content_type=metadata.get("content_type", "doc_fragment"),
                course_id=metadata.get("course_id"),
                chapter_name=metadata.get("chapter_name"),
            )
            db.add(doc)

        await db.commit()

        from app.workers.celery_tasks import process_document
        for doc in task.documents:
            process_document.delay(doc.id)

        return {"task_id": task.id, "task_name": task.task_name, "total_files": task.total_files, "file_details": []}
```

- [ ] **Step 5: Run tests → PASS**
- [ ] **Step 6: Commit**

### Task 8: ConvertService, ChunkService, ItemNameService

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/services/convert_service.py`
- Overwrite: `edu_brain/edu_brain_import/app/services/chunk_service.py`
- Overwrite: `edu_brain/edu_brain_import/app/services/item_name_service.py`
- Create tests for each

- [ ] **Step 1: convert_service.py** — routes by file_type, calls MinerU/Office2MD/reads directly, stores converted markdown to MinIO

- [ ] **Step 2: chunk_service.py** — splits text with chunk_size=512, overlap=50, injects item_name + contextual_header into each chunk, stores to MySQL

- [ ] **Step 3: item_name_service.py** — calls LLM to extract knowledge point name from filename

- [ ] **Step 4: Run tests → PASS**
- [ ] **Step 5: Commit**

### Task 9: EmbedService, EntityService, TaskService

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/services/embed_service.py`
- Overwrite: `edu_brain/edu_brain_import/app/services/entity_service.py`
- Overwrite: `edu_brain/edu_brain_import/app/services/task_service.py`
- Create tests for each

- [ ] **Step 1: embed_service.py** — generates BGE-M3 dense+sparse vectors for each chunk, inserts to Milvus

- [ ] **Step 2: entity_service.py** — extracts entities and relations from chunks via LLM, writes to Neo4j

- [ ] **Step 3: task_service.py** — queries task status, updates progress, lists tasks with pagination

- [ ] **Step 4: Run tests → PASS**
- [ ] **Step 5: Commit**

---

## Phase 4: Import Service — Graph Pipeline + API + Workers

### Task 10: LangGraph Pipeline (state, nodes, workflow)

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/graph/state.py`
- Overwrite: `edu_brain/edu_brain_import/app/graph/nodes.py`
- Overwrite: `edu_brain/edu_brain_import/app/graph/workflow.py`
- Overwrite: `edu_brain/edu_brain_import/tests/unit/test_graph_state.py`

- [ ] **Step 1: state.py** — IngestionState TypedDict with all pipeline fields

- [ ] **Step 2: nodes.py** — 5 nodes (validate, convert, chunk+item_name, extract_entities, embed+store) with proper error isolation

- [ ] **Step 3: workflow.py** — LangGraph StateGraph with 5 nodes connected linearly, conditional edge from each node to handle errors

- [ ] **Step 4: Run tests → PASS**
- [ ] **Step 5: Commit**

### Task 11: Celery Workers + API Endpoints

**Files:**
- Overwrite: `edu_brain/edu_brain_import/app/workers/celery_app.py`
- Overwrite: `edu_brain/edu_brain_import/app/workers/celery_tasks.py`
- Overwrite: `edu_brain/edu_brain_import/app/api/deps.py`
- Overwrite: `edu_brain/edu_brain_import/app/api/v1/upload.py`
- Overwrite: `edu_brain/edu_brain_import/app/api/v1/tasks.py`
- Overwrite: `edu_brain/edu_brain_import/app/core/exceptions.py`
- Overwrite: `edu_brain/edu_brain_import/app/main.py`

- [ ] **Step 1: celery_app.py** — Celery app configured with Redis broker

- [ ] **Step 2: celery_tasks.py** — `process_document(document_id)` task that runs the LangGraph workflow

- [ ] **Step 3: deps.py** — `get_current_user_dep` with dev bypass (returns user_id=1 when DEV_BYPASS_AUTH=true)

- [ ] **Step 4: upload.py** and **tasks.py** — API routers (keep existing if correct)

- [ ] **Step 5: main.py** — FastAPI app with lifespan (ensure MinIO buckets + Milvus collections + Neo4j constraints on startup)

- [ ] **Step 6: Run API integration tests → PASS**
- [ ] **Step 7: Commit**

---

## Phase 5: Query Service — Auth Module

### Task 12: Auth — models, service, router

**Files:**
- Create: `edu_brain/edu_brain_query/app/auth/__init__.py`
- Create: `edu_brain/edu_brain_query/app/auth/models.py`
- Create: `edu_brain/edu_brain_query/app/auth/schemas.py`
- Create: `edu_brain/edu_brain_query/app/auth/service.py`
- Create: `edu_brain/edu_brain_query/app/auth/router.py`
- Create: `edu_brain/edu_brain_query/tests/unit/test_auth_service.py`
- Create: `edu_brain/edu_brain_query/tests/api/test_auth.py`

- [ ] **Step 1: auth/models.py** — Users table SQLAlchemy model

```python
from sqlalchemy import BigInteger, String, Boolean, Enum, func
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase
import enum


class UserRole(str, enum.Enum):
    admin = "admin"
    teacher = "teacher"
    student = "student"
    assistant = "assistant"


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.student, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
```

- [ ] **Step 2: auth/schemas.py** — Pydantic schemas for register, login, refresh, user info

```python
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    password: str = Field(min_length=6)

class RegisterResponse(BaseModel):
    user_id: int
    username: str
    message: str

class LoginRequest(BaseModel):
    username: str
    password: str

class UserInfo(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool

class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserInfo

class RefreshRequest(BaseModel):
    refresh_token: str

class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
```

- [ ] **Step 3: auth/service.py** — JWT creation, password hashing, user CRUD

```python
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.models import User
from app.auth.schemas import RegisterRequest, LoginRequest

SECRET_KEY = "edu-rag-jwt-secret-dev"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain: str, hashed: str) -> bool:
        return pwd_context.verify(plain, hashed)

    @staticmethod
    def create_access_token(data: dict) -> str:
        to_encode = data.copy()
        to_encode["exp"] = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        return jwt.encode(to_encode, SECRET_KEY, ALGORITHM)

    @staticmethod
    def create_refresh_token(data: dict) -> str:
        to_encode = data.copy()
        to_encode["exp"] = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode["type"] = "refresh"
        return jwt.encode(to_encode, SECRET_KEY, ALGORITHM)

    @staticmethod
    def decode_token(token: str) -> dict | None:
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except JWTError:
            return None

    @staticmethod
    async def register(db: AsyncSession, req: RegisterRequest):
        result = await db.execute(select(User).where(User.username == req.username))
        if result.scalar_one_or_none():
            raise ValueError("Username already exists")

        user = User(
            username=req.username,
            email=req.email,
            hashed_password=AuthService.hash_password(req.password),
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return {"user_id": user.id, "username": user.username, "message": "Registration successful"}

    @staticmethod
    async def login(db: AsyncSession, req: LoginRequest):
        result = await db.execute(select(User).where(User.username == req.username))
        user = result.scalar_one_or_none()
        if not user or not AuthService.verify_password(req.password, user.hashed_password):
            raise ValueError("Invalid username or password")

        access_token = AuthService.create_access_token(
            {"sub": str(user.id), "username": user.username, "email": user.email, "role": user.role.value}
        )
        refresh_token = AuthService.create_refresh_token({"sub": str(user.id)})
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {"id": user.id, "username": user.username, "email": user.email, "role": user.role.value, "is_active": user.is_active},
        }

    @staticmethod
    async def refresh(refresh_token: str):
        payload = AuthService.decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise ValueError("Invalid refresh token")
        access_token = AuthService.create_access_token(
            {"sub": payload["sub"], "username": "", "email": "", "role": ""}
        )
        return {"access_token": access_token, "token_type": "bearer"}

    @staticmethod
    async def get_current_user(db: AsyncSession, token: str):
        payload = AuthService.decode_token(token)
        if not payload:
            return None
        result = await db.execute(select(User).where(User.id == int(payload["sub"])))
        return result.scalar_one_or_none()
```

- [ ] **Step 4: auth/router.py** — FastAPI router with /register, /login, /refresh, /me endpoints

- [ ] **Step 5: Create users table** in MySQL

Run: `docker exec edu-rag-mysql mysql -u edu_user -pEduPass2024! edu_rag -e "CREATE TABLE IF NOT EXISTS users (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, username VARCHAR(64) UNIQUE NOT NULL, email VARCHAR(255) UNIQUE NOT NULL, hashed_password VARCHAR(255) NOT NULL, role ENUM('admin','teacher','student','assistant') DEFAULT 'student', is_active BOOLEAN DEFAULT TRUE, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP);"`

- [ ] **Step 6: Write and run auth tests → PASS**
- [ ] **Step 7: Commit**

---

## Phase 6: Query Service — Config + Models + Clients

### Task 13: Config (config.py)

**Files:**
- Overwrite: `edu_brain/edu_brain_query/app/config.py`
- Create: `edu_brain/edu_brain_query/tests/unit/test_config.py`

Same pattern as import service config — update all localhost defaults, add auth config, DeepSeek LLM settings.

- [ ] **Step 1: Write test → FAIL**
- [ ] **Step 2: Write config → PASS**
- [ ] **Step 3: Commit**

### Task 14: Query Models + DB sessions

**Files:**
- Overwrite: `edu_brain/edu_brain_query/app/models/__init__.py`
- Overwrite: `edu_brain/edu_brain_query/app/models/chunk.py`
- Overwrite: `edu_brain/edu_brain_query/app/models/course.py`
- Overwrite: `edu_brain/edu_brain_query/app/models/project.py`
- Overwrite: `edu_brain/edu_brain_query/app/models/question.py`
- Overwrite: `edu_brain/edu_brain_query/app/models/chat_history.py`
- Overwrite: `edu_brain/edu_brain_query/app/db/mysql_session.py`
- Overwrite: `edu_brain/edu_brain_query/app/db/mongo_session.py`
- Overwrite: `edu_brain/edu_brain_query/app/db/neo4j_session.py`

- [ ] **Step 1: Read-only MySQL models** (chunk, course, project, question — mirror import service models but without relationships that require write access)

- [ ] **Step 2: MongoDB chat_history model** — motor async collection with session_id, messages, created_at, TTL index

- [ ] **Step 3: DB session modules** — MySQL async session, MongoDB motor client, Neo4j async driver

- [ ] **Step 4: Write and run tests → PASS**
- [ ] **Step 5: Commit**

### Task 15: Query Clients

**Files:**
- Overwrite: `edu_brain/edu_brain_query/app/clients/milvus_client.py`
- Overwrite: `edu_brain/edu_brain_query/app/clients/mongo_client.py`
- Overwrite: `edu_brain/edu_brain_query/app/clients/neo4j_client.py`
- Overwrite: `edu_brain/edu_brain_query/app/clients/embedding_client.py`
- Create: `edu_brain/edu_brain_query/app/clients/llm_client.py`
- Overwrite: `edu_brain/edu_brain_query/app/clients/search_client.py`
- Create tests for each client

- [ ] **Step 1: milvus_client.py** — search with hybrid (dense+sparse) and RRF rerank

- [ ] **Step 2: embedding_client.py** — BGE-M3 encode for query text, BGE reranker

- [ ] **Step 3: llm_client.py** — DeepSeek API client with chat completions, SSE streaming support

```python
import httpx
from app.config import settings


class LLMClient:
    def __init__(self):
        self.api_key = settings.LLM_API_KEY
        self.base_url = settings.LLM_BASE_URL
        self.model = settings.LLM_MODEL

    async def chat(self, messages: list[dict], temperature=0.3, max_tokens=4096, stream=False):
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": stream,
                },
            )
            response.raise_for_status()
            return response.json()

    async def stream_chat(self, messages: list[dict], temperature=0.3, max_tokens=4096):
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": True,
                },
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        yield data


llm_client = LLMClient()
```

- [ ] **Step 4: mongo_client.py** — motor async client for chat history

- [ ] **Step 5: neo4j_client.py** — graph queries for KG retrieval

- [ ] **Step 6: search_client.py** — external web search fallback

- [ ] **Step 7: Run tests → PASS**
- [ ] **Step 8: Commit**

---

## Phase 7: Query Service — Retrieval Nodes + Graph

### Task 16: Retrieval Nodes (9 nodes)

**Files:**
- Overwrite: `edu_brain/edu_brain_query/app/nodes/base.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/vector_search_node.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/hyde_search_node.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/kg_search_node.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/kg_extractor.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/kg_aligner.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/kg_backfiller.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/kg_graph_reader.py`
- Overwrite: `edu_brain/edu_brain_query/app/nodes/web_search_node.py`
- Create tests for each node

- [ ] **Step 1: base.py** — RetrievalNode base class with common interface

```python
from abc import ABC, abstractmethod
from typing import Any
from app.graph.fusion import RetrievalState


class RetrievalNode(ABC):
    @abstractmethod
    async def execute(self, state: RetrievalState) -> RetrievalState:
        ...
```

- [ ] **Step 2: vector_search_node.py** — hybrid dense+sparse vector search via Milvus

- [ ] **Step 3: hyde_search_node.py** — LLM generates hypothetical document, then vector search

- [ ] **Step 4: kg_search_node.py** — Neo4j Cypher query for related knowledge points

- [ ] **Step 5: kg_extractor.py** — extract KG entities from query (LLM)

- [ ] **Step 6: kg_aligner.py** — align extracted entities to existing KG nodes

- [ ] **Step 7: kg_backfiller.py** — backfill missing KG data from chunks

- [ ] **Step 8: kg_graph_reader.py** — read subgraph around matched entities

- [ ] **Step 9: web_search_node.py** — external search API as fallback

- [ ] **Step 10: Run tests → PASS**
- [ ] **Step 11: Commit**

### Task 17: Fusion + RetrievalGraph

**Files:**
- Overwrite: `edu_brain/edu_brain_query/app/graph/fusion.py`
- Overwrite: `edu_brain/edu_brain_query/app/graph/retrieval_graph.py`
- Create tests

- [ ] **Step 1: fusion.py** — RRF (Reciprocal Rank Fusion) implementation

```python
from typing import TypedDict


class RetrievalState(TypedDict):
    query: str
    mode: str
    session_id: str | None
    filters: dict | None
    results: list[dict]
    source_type: str
    citations: list[dict]


def reciprocal_rank_fusion(result_sets: list[list[dict]], k: int = 60, top_n: int = 20) -> list[dict]:
    scores: dict[str, tuple[float, dict]] = {}
    for results in result_sets:
        for rank, item in enumerate(results):
            doc_id = item.get("chunk_id") or item.get("id", str(rank))
            rrf_score = 1.0 / (k + rank + 1)
            if doc_id in scores:
                scores[doc_id] = (scores[doc_id][0] + rrf_score, scores[doc_id][1])
            else:
                scores[doc_id] = (rrf_score, item)

    sorted_items = sorted(scores.values(), key=lambda x: x[0], reverse=True)
    return [item for _, item in sorted_items[:top_n]]
```

- [ ] **Step 2: retrieval_graph.py** — LangGraph StateGraph connecting all retrieval nodes

The graph runs vector_search → (HyDE + KG + Web in parallel) → RRF fusion → reranker.

- [ ] **Step 3: Run tests → PASS**
- [ ] **Step 4: Commit**

---

## Phase 8: Query Service — Services + API

### Task 18: LLM, Retrieval, Rerank, Query, History, Web Search Services

**Files:**
- Overwrite: `edu_brain/edu_brain_query/app/services/llm_service.py`
- Overwrite: `edu_brain/edu_brain_query/app/services/retrieval_service.py`
- Overwrite: `edu_brain/edu_brain_query/app/services/rerank_service.py`
- Overwrite: `edu_brain/edu_brain_query/app/services/query_service.py`
- Overwrite: `edu_brain/edu_brain_query/app/services/history_service.py`
- Overwrite: `edu_brain/edu_brain_query/app/services/web_search_service.py`
- Overwrite: `edu_brain/edu_brain_query/app/core/prompts.py`
- Create tests for each service

- [ ] **Step 1: prompts.py** — SYSTEM_PROMPT_KNOWLEDGE_QA, SYSTEM_PROMPT_WEB_SEARCH, SYSTEM_PROMPT_HYDE_GENERATION with the confirmed rules from the doc (N3.1–N3.6)

- [ ] **Step 2: llm_service.py** — wraps LLMClient, formats prompts, handles streaming SSE output

Key: `stream_to_sse(request)` method that:
1. Runs retrieval graph → gets context
2. Builds messages with system prompt + context + history + user query
3. Streams from DeepSeek, yielding SSE events: start → retrieval → delta* → done

- [ ] **Step 3: retrieval_service.py** — orchestrates retrieval graph execution

- [ ] **Step 4: rerank_service.py** — BGE reranker scoring, threshold filtering (0.5)

- [ ] **Step 5: query_service.py** — search orchestration for courses/documents/questions

- [ ] **Step 6: history_service.py** — MongoDB CRUD for chat sessions

- [ ] **Step 7: web_search_service.py** — external search API calls

- [ ] **Step 8: Run tests → PASS**
- [ ] **Step 9: Commit**

### Task 19: API Endpoints + Main App

**Files:**
- Overwrite: `edu_brain/edu_brain_query/app/api/deps.py`
- Overwrite: `edu_brain/edu_brain_query/app/api/v1/query.py`
- Overwrite: `edu_brain/edu_brain_query/app/api/v1/search.py`
- Overwrite: `edu_brain/edu_brain_query/app/api/v1/history.py`
- Overwrite: `edu_brain/edu_brain_query/app/main.py`
- Overwrite: `edu_brain/edu_brain_query/app/schemas/query.py`
- Overwrite: `edu_brain/edu_brain_query/app/schemas/search.py`
- Overwrite: `edu_brain/edu_brain_query/app/schemas/history.py`
- Overwrite: `edu_brain/edu_brain_query/app/core/exceptions.py`
- Create: `edu_brain/edu_brain_query/tests/api/test_query.py`
- Create: `edu_brain/edu_brain_query/tests/api/test_search.py`
- Create: `edu_brain/edu_brain_query/tests/api/test_history.py`

- [ ] **Step 1: deps.py** — JWT auth dependency, same dev bypass pattern as import service

- [ ] **Step 2: schemas** — Pydantic models aligned with the doc's confirmed types

query.py schemas:
```python
from pydantic import BaseModel
from typing import Literal

RetrievalMode = Literal["course_search", "doc_search", "question_search", "knowledge_qa"]

class ChatFilters(BaseModel):
    course_id: int | None = None
    project_id: int | None = None
    chapter_name: str | None = None
    question_bank_name: str | None = None
    content_type: list[str] | None = None

class ChatRequest(BaseModel):
    query: str
    mode: RetrievalMode = "knowledge_qa"
    session_id: str | None = None
    filters: ChatFilters | None = None
    stream: bool = True
```

search.py schemas — aligned to D5 mapping table:
```python
from pydantic import BaseModel

class CourseSearchRequest(BaseModel):
    query: str
    top_k: int = 10
    threshold: float | None = 0.5

class DocSearchRequest(BaseModel):
    query: str
    top_k: int = 10
    threshold: float | None = 0.5
    course_id: int | None = None
    content_type: str | None = None

class QuestionSearchRequest(BaseModel):
    query: str
    top_k: int = 10
    threshold: float | None = 0.5
    course_id: int | None = None
    question_type: str | None = None
    difficulty: int | None = None
    question_bank_name: str | None = None
```

- [ ] **Step 3: query.py** — POST /query/chat with SSE streaming

- [ ] **Step 4: search.py** — GET /search/courses, GET /search/documents, GET /search/questions

- [ ] **Step 5: history.py** — GET /history, GET /history/{session_id}, DELETE /history/{session_id}

- [ ] **Step 6: main.py** — create_app() with all routers + auth router + health endpoint

- [ ] **Step 7: Run API integration tests → PASS**
- [ ] **Step 8: Commit**

---

## Phase 9: Frontend Alignment

### Task 20: Align Frontend Search API + MetadataForm

**Files:**
- Modify: `edu_brain/edu_brain_frontend/src/api/query.ts`
- Modify: `edu_brain/edu_brain_frontend/src/components/ingest/MetadataForm.vue`

- [ ] **Step 1: Update query.ts search functions**

Update search API calls to match backend schemas:
- `searchCourses` → `POST /api/v1/search/courses` body: `{query, top_k, threshold?}`
- `searchDocuments` → `POST /api/v1/search/documents` body: `{query, top_k, threshold?, course_id?, content_type?}`
- `searchQuestions` → `POST /api/v1/search/questions` body: `{query, top_k, threshold?, course_id?, question_type?, difficulty?, question_bank_name?}`

- [ ] **Step 2: Connect MetadataForm remote search** to actual course/project search APIs

- [ ] **Step 3: Verify TypeScript compilation → PASS**

Run: `cd edu_brain/edu_brain_frontend && npm run type-check 2>/dev/null || npx vue-tsc --noEmit`

- [ ] **Step 4: Commit**

---

## Phase 10: Integration Testing + Verification

### Task 21: End-to-end verification

- [ ] **Step 1: Verify MySQL connectivity**

Run: `docker exec edu-rag-mysql mysql -u edu_user -pEduPass2024! edu_rag -e "SHOW TABLES;"`

- [ ] **Step 2: Verify Milvus connectivity**

Run: `conda run -n RAG python -c "from pymilvus import connections; connections.connect('default', host='localhost', port=19530); from pymilvus import utility; print('Collections:', utility.list_collections())"`

- [ ] **Step 3: Verify MinIO connectivity**

Run: `conda run -n RAG python -c "from minio import Minio; c=Minio('localhost:9000','minioadmin','minioadmin',secure=False); print('Buckets:', [b.name for b in c.list_buckets()])"`

- [ ] **Step 4: Verify Neo4j connectivity**

Run: `conda run -n RAG python -c "from neo4j import GraphDatabase; d=GraphDatabase.driver('bolt://localhost:7687',auth=('neo4j','Neo4jPass2024!')); d.verify_connectivity(); print('Neo4j OK')"`

- [ ] **Step 5: Start import service**

Run: `cd edu_brain/edu_brain_import && conda run -n RAG uvicorn app.main:app --host 0.0.0.0 --port 8001 &`
Verify: `curl http://localhost:8001/health`

- [ ] **Step 6: Start query service**

Run: `cd edu_brain/edu_brain_query && conda run -n RAG uvicorn app.main:app --host 0.0.0.0 --port 8002 &`
Verify: `curl http://localhost:8002/health`

- [ ] **Step 7: Test auth endpoints**

```bash
curl -X POST http://localhost:8002/api/v1/auth/register -H "Content-Type: application/json" -d '{"username":"testuser","email":"test@test.com","password":"test123"}'
curl -X POST http://localhost:8002/api/v1/auth/login -H "Content-Type: application/json" -d '{"username":"testuser","password":"test123"}'
```

- [ ] **Step 8: Run full test suite**

```bash
cd edu_brain/edu_brain_import && conda run -n RAG python -m pytest tests/ -v
cd edu_brain/edu_brain_query && conda run -n RAG python -m pytest tests/ -v
```

---

