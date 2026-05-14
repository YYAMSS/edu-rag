from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session_factory
from app.models.task import IngestionTask, TaskStatus
from app.models.document import Document, ParseStatus
from app.core.exceptions import TaskNotFoundError

RETRY_DELAYS = [30, 120, 300]
MAX_RETRIES = 3


class TaskService:
    @staticmethod
    async def get_task(db: AsyncSession, task_id: int) -> dict:
        task = await db.get(IngestionTask, task_id)
        if not task:
            raise TaskNotFoundError(task_id)

        docs_result = await db.execute(
            select(Document).where(Document.task_id == task_id)
        )
        docs = docs_result.scalars().all()

        _order = [
            "uploaded", "converting", "converted", "chunking", "chunked",
            "extracting_entities", "extracted_entities", "storing_neo4j",
            "embedding", "embedded", "storing_milvus", "success",
        ]
        file_details = []
        for doc in docs:
            st = doc.parse_status.value
            if st == "failed":
                progress = 0
            elif st in _order:
                progress = int((_order.index(st) + 1) / len(_order) * 100)
            else:
                progress = 0
            file_details.append({
                "document_id": doc.id,
                "file_name": doc.file_name,
                "status": doc.parse_status.value,
                "stage": doc.parse_status.value,
                "progress": progress,
                "error": doc.parse_error,
            })

        return {
            "task_id": task.id,
            "task_name": task.task_name,
            "status": task.status.value,
            "total_files": task.total_files,
            "success_files": task.success_files,
            "failed_files": task.failed_files,
            "retry_files": task.retry_files,
            "file_details": file_details,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "started_at": task.started_at.isoformat() if task.started_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        }

    @staticmethod
    async def get_tasks(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 10,
        status: str | None = None,
    ) -> dict:
        query = select(IngestionTask)
        count_query = select(func.count(IngestionTask.id))

        if status:
            query = query.where(IngestionTask.status == status)
            count_query = count_query.where(IngestionTask.status == status)

        total = (await db.execute(count_query)).scalar() or 0
        tasks = (await db.execute(
            query.order_by(desc(IngestionTask.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )).scalars().all()

        items = []
        for t in tasks:
            items.append({
                "task_id": t.id,
                "task_name": t.task_name,
                "status": t.status.value,
                "total_files": t.total_files,
                "success_files": t.success_files,
                "failed_files": t.failed_files,
                "retry_files": t.retry_files,
                "file_details": [],
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "started_at": t.started_at.isoformat() if t.started_at else None,
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
            })

        return {"total": total, "items": items}

    @staticmethod
    async def update_task_progress(db: AsyncSession, task_id: int):
        # 使用独立 session 确保读取最新数据
        _db = async_session_factory()
        try:
            task = await _db.get(IngestionTask, task_id)
            if not task:
                return

            result = await _db.execute(
                select(Document).where(Document.task_id == task_id)
            )
            docs = result.scalars().all()

            task.success_files = sum(1 for d in docs if d.parse_status.value == ParseStatus.success.value)
            task.failed_files = sum(1 for d in docs if d.parse_status.value == ParseStatus.failed.value)

            if task.success_files == task.total_files:
                task.status = TaskStatus.success
            elif task.failed_files == task.total_files:
                task.status = TaskStatus.failed
            elif task.success_files > 0:
                task.status = TaskStatus.partial_success

            await _db.commit()
        finally:
            await _db.close()

    @staticmethod
    async def scan_and_retry(db: AsyncSession, task_id: int):
        result = await db.execute(
            select(Document).where(
                Document.task_id == task_id,
                Document.parse_status == ParseStatus.failed,
                Document.retry_count < MAX_RETRIES,
            )
        )
        failed_docs = result.scalars().all()

        for doc in failed_docs:
            from app.workers.celery_tasks import run_ingestion_workflow
            doc.parse_status = ParseStatus.retrying
            doc.retry_count += 1
            delay = RETRY_DELAYS[min(doc.retry_count - 1, len(RETRY_DELAYS) - 1)]
            run_ingestion_workflow.apply_async(args=[doc.id], countdown=delay)

        await db.commit()
