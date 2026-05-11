from datetime import datetime

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.minio_client import minio_client, RAW_BUCKET
from app.core.exceptions import UnsupportedFileTypeError, FileTooLargeError, TooManyFilesError
from app.models.document import Document, ParseStatus
from app.models.task import IngestionTask, TaskStatus
from app.services.format_validator import FormatValidator


class UploadService:
    @staticmethod
    async def _validate_files(files: list[UploadFile]):
        valid, error = FormatValidator.validate_batch(files)
        if not valid:
            raise TooManyFilesError(len(files))

        for file in files:
            content = await file.read()
            await file.seek(0)

            valid, error = FormatValidator.validate(
                file.filename or "", file.content_type, len(content),
            )
            if not valid:
                ext = (file.filename or "").split(".")[-1] if file.filename else ""
                raise UnsupportedFileTypeError(file.filename or "unknown", f".{ext}")

    @staticmethod
    async def _get_file_type(filename: str) -> str:
        ext = filename.lower().split(".")[-1] if "." in filename else ""
        mapping = {
            "pdf": "pdf",
            "docx": "word",
            "pptx": "ppt",
            "md": "markdown",
        }
        return mapping.get(ext, "markdown")

    @staticmethod
    async def receive(
        db: AsyncSession, files: list[UploadFile], metadata: dict, user_id: int,
    ):
        await UploadService._validate_files(files)

        task = IngestionTask(
            task_name=metadata.get("task_name", "未命名任务"),
            created_by=user_id,
            status=TaskStatus.processing,
            total_files=len(files),
            started_at=datetime.utcnow(),
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)

        uploaded_files = []
        for file in files:
            content = await file.read()
            file_type = await UploadService._get_file_type(file.filename or "")

            document = Document(
                task_id=task.id,
                file_name=file.filename or "unknown",
                file_type=file_type,
                file_size=len(content),
                minio_path=f"{RAW_BUCKET}/{task.id}/tmp",
                content_type=metadata.get("content_type", "doc_fragment"),
                course_id=metadata.get("course_id"),
                project_id=metadata.get("project_id"),
                chapter_name=metadata.get("chapter_name"),
                question_bank_name=metadata.get("question_bank_name"),
            )
            db.add(document)
            await db.commit()
            await db.refresh(document)

            object_path = f"{task.id}/{document.id}_{file.filename}"
            await minio_client.upload_file(
                RAW_BUCKET, object_path, content,
                file.content_type or "application/octet-stream",
            )
            document.minio_path = f"{RAW_BUCKET}/{object_path}"
            await db.commit()

            from app.workers.celery_tasks import run_ingestion_workflow
            run_ingestion_workflow.delay(document.id)

            uploaded_files.append({
                "id": document.id,
                "file_name": document.file_name,
                "file_type": document.file_type.value,
                "parse_status": "pending",
            })

        return {
            "task_id": task.id,
            "uploaded_files": uploaded_files,
            "message": "文件上传成功，正在处理中",
        }

    @staticmethod
    async def receive_batch(
        db: AsyncSession, files: list[dict], metadata: dict, task_name: str, user_id: int,
    ):
        valid_types = {"pdf", "word", "ppt", "markdown"}
        for f in files:
            if f.get("file_type") not in valid_types:
                raise UnsupportedFileTypeError(
                    f.get("file_name", "unknown"),
                    f".{f.get('file_type', '')}",
                )

        task = IngestionTask(
            task_name=task_name,
            created_by=user_id,
            status=TaskStatus.processing,
            total_files=len(files),
            started_at=datetime.utcnow(),
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)

        uploaded_files = []
        for f_item in files:
            document = Document(
                task_id=task.id,
                file_name=f_item.get("file_name", "unknown"),
                file_type=f_item.get("file_type", "markdown"),
                file_size=0,
                minio_path=f_item.get("file_url", ""),
                content_type=metadata.get("content_type", "doc_fragment"),
                course_id=metadata.get("course_id"),
                chapter_name=metadata.get("chapter_name"),
            )
            db.add(document)
            await db.commit()
            await db.refresh(document)

            from app.workers.celery_tasks import run_ingestion_workflow
            run_ingestion_workflow.delay(document.id)

            uploaded_files.append({
                "id": document.id,
                "file_name": document.file_name,
                "file_type": document.file_type.value,
                "parse_status": "pending",
            })

        return {
            "task_id": task.id,
            "uploaded_files": uploaded_files,
            "message": "文件上传成功，正在处理中",
        }
