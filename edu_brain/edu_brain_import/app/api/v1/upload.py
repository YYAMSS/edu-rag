from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_dep
from app.core.exceptions import (
    UnsupportedFileTypeError, FileTooLargeError, TooManyFilesError,
)
from app.db.session import get_db
from app.schemas.upload import (
    UploadResponse, FormatErrorResponse, BatchUploadRequest,
)
from app.services.upload_service import UploadService

router = APIRouter(prefix="/api/v1/upload")


@router.post("", response_model=UploadResponse)
@router.post("/", response_model=UploadResponse)
async def upload_files(
    files: list[UploadFile] = File(...),
    task_name: str = Form(...),
    content_type: str = Form(...),
    course_id: int | None = Form(None),
    project_id: int | None = Form(None),
    chapter_name: str | None = Form(None),
    question_bank_name: str | None = Form(None),
    user_id: int = Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    try:
        metadata = {
            "task_name": task_name,
            "content_type": content_type,
            "course_id": course_id,
            "project_id": project_id,
            "chapter_name": chapter_name,
            "question_bank_name": question_bank_name,
        }
        result = await UploadService.receive(db, files, metadata, user_id)
        return result
    except UnsupportedFileTypeError as e:
        raise HTTPException(
            status_code=415,
            detail={
                "error": "unsupported_file_type",
                "message": e.detail,
                "file_name": e.file_name,
                "detail": "该文件不会被处理，请上传符合格式要求的文件。",
            },
        )
    except FileTooLargeError as e:
        raise HTTPException(status_code=413, detail={"error": "file_too_large", "message": e.detail})
    except TooManyFilesError as e:
        raise HTTPException(status_code=400, detail={"error": "too_many_files", "message": e.detail})


@router.post("/batch", response_model=UploadResponse)
async def batch_upload(
    request: BatchUploadRequest,
    user_id: int = Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    try:
        files = [f.model_dump() for f in request.files]
        result = await UploadService.receive_batch(
            db, files, request.metadata.model_dump(),
            request.task_name, user_id,
        )
        return result
    except UnsupportedFileTypeError as e:
        raise HTTPException(
            status_code=415,
            detail={
                "error": "unsupported_file_type",
                "message": e.detail,
                "file_name": e.file_name,
                "detail": "该文件不会被处理，请上传符合格式要求的文件。",
            },
        )
