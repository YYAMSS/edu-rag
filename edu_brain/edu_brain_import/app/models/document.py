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
    uploaded = "uploaded"
    converting = "converting"
    converted = "converted"
    chunking = "chunking"
    chunked = "chunked"
    extracting_entities = "extracting_entities"
    extracted_entities = "extracted_entities"
    embedding = "embedding"
    embedded = "embedded"
    storing_milvus = "storing_milvus"
    storing_neo4j = "storing_neo4j"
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
        Enum(ParseStatus), default=ParseStatus.uploaded, nullable=False, index=True
    )
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    version: Mapped[int] = mapped_column(Integer, default=1)
    doc_status: Mapped[DocStatus] = mapped_column(
        Enum(DocStatus), default=DocStatus.active, nullable=False, index=True
    )

    task: Mapped["IngestionTask"] = relationship("IngestionTask", backref="documents")
