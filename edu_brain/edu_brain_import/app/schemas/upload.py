from pydantic import BaseModel, Field


class UploadResponseFile(BaseModel):
    id: int
    file_name: str
    file_type: str
    parse_status: str


class UploadResponse(BaseModel):
    task_id: int
    uploaded_files: list[UploadResponseFile]
    message: str


class FormatErrorResponse(BaseModel):
    error: str
    message: str
    file_name: str
    detail: str


class BatchFileItem(BaseModel):
    file_url: str
    file_name: str
    file_type: str


class BatchMetadata(BaseModel):
    content_type: str
    course_id: int | None = None
    chapter_name: str | None = None


class BatchUploadRequest(BaseModel):
    task_name: str
    files: list[BatchFileItem]
    metadata: BatchMetadata
