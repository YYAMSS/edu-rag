import hashlib
import tempfile
import os
from datetime import datetime

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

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

        task_id = task.id
        uploaded_info: list[dict] = []
        docs_added: list[Document] = []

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
            object_name = f"{task_id}/{f.filename}"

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
                task_id=task_id,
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
            docs_added.append(doc)

        try:
            await db.flush()
        except IntegrityError:
            await db.rollback()
            return {
                "task_id": task_id,
                "uploaded_files": [],
                "message": "文件上传失败：文件已存在",
            }

        # flush 后 doc.id 已分配
        for doc in docs_added:
            uploaded_info.append({
                "id": doc.id,
                "file_name": doc.file_name,
                "file_type": doc.file_type.value if hasattr(doc.file_type, 'value') else str(doc.file_type),
                "parse_status": doc.parse_status.value if hasattr(doc.parse_status, 'value') else str(doc.parse_status),
            })

        await db.commit()

        from app.workers.celery_tasks import run_ingestion_workflow
        for info in uploaded_info:
            run_ingestion_workflow.delay(info["id"])

        return {
            "task_id": task_id,
            "uploaded_files": uploaded_info,
            "message": "上传成功，正在处理中",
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

        task_id = task.id
        docs_added: list[Document] = []
        for f in files:
            doc = Document(
                task_id=task_id,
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
            docs_added.append(doc)

        await db.flush()

        uploaded_info = []
        for doc in docs_added:
                uploaded_info.append({
                    "id": doc.id,
                    "file_name": doc.file_name,
                    "file_type": doc.file_type.value if hasattr(doc.file_type, 'value') else str(doc.file_type),
                    "parse_status": doc.parse_status.value if hasattr(doc.parse_status, 'value') else str(doc.parse_status),
                })

        await db.commit()

        from app.workers.celery_tasks import run_ingestion_workflow
        for info in uploaded_info:
            run_ingestion_workflow.delay(info["id"])

        return {
            "task_id": task_id,
            "uploaded_files": uploaded_info,
            "message": "批量上传成功，正在处理中",
        }
