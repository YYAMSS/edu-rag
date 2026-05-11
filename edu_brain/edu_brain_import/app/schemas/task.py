from datetime import datetime

from pydantic import BaseModel, Field


class FileDetail(BaseModel):
    document_id: int
    file_name: str
    status: str
    stage: str
    progress: int
    error: str | None = None


class TaskStatusResponse(BaseModel):
    task_id: int
    task_name: str
    status: str
    total_files: int
    success_files: int
    failed_files: int
    retry_files: int
    file_details: list[FileDetail]
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class TaskListQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=50)
    status: str | None = None


class TaskListResponse(BaseModel):
    total: int
    items: list[TaskStatusResponse]
