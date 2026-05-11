import enum
from datetime import datetime

from sqlalchemy import BigInteger, Integer, String, DateTime, Enum, Text, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class FileType(str, enum.Enum):
    pdf = "pdf"
    word = "word"
    ppt = "ppt"
    markdown = "markdown"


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


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("ingestion_tasks.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[FileType] = mapped_column(
        Enum(FileType), nullable=False, index=True
    )
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    minio_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    minio_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    converted_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    content_type: Mapped[ContentType] = mapped_column(
        Enum(ContentType), nullable=False, index=True
    )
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
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    task: Mapped["IngestionTask"] = relationship(  # noqa: F821
        "IngestionTask", backref="documents"
    )
