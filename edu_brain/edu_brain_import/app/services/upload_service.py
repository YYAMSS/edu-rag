import hashlib
import tempfile
import os
from datetime import datetime

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import IngestionTask, TaskType, TaskStatus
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
            status=TaskStatus.processing,
            started_at=datetime.utcnow(),
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)

        file_details = []
        for f in files:
            content = await f.read()
            file_size = len(content)
            file_name = f.filename or "unknown"
            FormatValidator.validate_size(file_size, file_name)

            ext = f.filename.rsplit(".", 1)[-1].lower() if "." in (f.filename or "") else ""
            if not FormatValidator.is_supported(ext):
                raise UnsupportedFileTypeError(file_name, ext)

            source_hash = hashlib.sha256(content).hexdigest()
            file_type = FormatValidator.get_file_type(f.filename)
            object_name = f"{task.id}/{f.filename}"

            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            try:
                minio_client.upload_file(
                    settings.MINIO_BUCKET_RAW, object_name, tmp_path,
                    "application/octet-stream",
                )
            finally:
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
            file_details.append({"file_name": f.filename, "status": "pending"})

        await db.commit()

        from app.workers.celery_tasks import run_ingestion_workflow
        for doc in task.documents:
            run_ingestion_workflow.delay(doc.id)

        return {
            "task_id": task.id,
            "task_name": task.task_name,
            "total_files": task.total_files,
            "file_details": file_details,
        }

    @staticmethod
    async def receive_batch(
        db: AsyncSession,
        files: list[dict],
        metadata: dict,
        task_name: str,
        user_id: int,
    ) -> dict:
        n = len(files)
        FormatValidator.validate_count(n)

        task = IngestionTask(
            task_name=task_name,
            task_type=TaskType.batch,
            created_by=user_id,
            total_files=n,
            status=TaskStatus.processing,
            started_at=datetime.utcnow(),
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

        from app.workers.celery_tasks import run_ingestion_workflow
        for doc in task.documents:
            run_ingestion_workflow.delay(doc.id)

        return {
            "task_id": task.id,
            "task_name": task.task_name,
            "total_files": task.total_files,
            "file_details": [],
        }
