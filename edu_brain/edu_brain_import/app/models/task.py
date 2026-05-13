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
