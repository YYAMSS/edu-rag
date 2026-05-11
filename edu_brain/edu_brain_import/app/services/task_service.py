from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import TaskNotFoundError
from app.models.document import Document, ParseStatus
from app.models.task import IngestionTask, TaskStatus

STAGE_MAP = {
    ParseStatus.pending: "待处理",
    ParseStatus.converting: "格式转换",
    ParseStatus.chunking: "分块",
    ParseStatus.extracting: "实体抽取",
    ParseStatus.embedding: "向量化",
    ParseStatus.success: "已完成",
    ParseStatus.failed: "失败",
    ParseStatus.retrying: "重试中",
}

RETRY_DELAYS = [30, 120, 300]
MAX_RETRIES = 3


class TaskService:
    @staticmethod
    def _map_stage(parse_status: ParseStatus) -> str:
        return STAGE_MAP.get(parse_status, "未知")

    @staticmethod
    async def get_task(db: AsyncSession, task_id: int) -> dict:
        task = await db.get(IngestionTask, task_id)
        if not task:
            raise TaskNotFoundError(task_id)

        result = await db.execute(
            select(Document).where(Document.task_id == task_id)
        )
        documents = result.scalars().all()

        file_details = []
        for doc in documents:
            progress = 0
            if doc.parse_status == ParseStatus.success:
                progress = 100
            elif doc.parse_status == ParseStatus.failed:
                progress = 0
            elif doc.parse_status == ParseStatus.pending:
                progress = 0
            elif doc.parse_status == ParseStatus.converting:
                progress = 20
            elif doc.parse_status == ParseStatus.chunking:
                progress = 40
            elif doc.parse_status == ParseStatus.extracting:
                progress = 60
            elif doc.parse_status == ParseStatus.embedding:
                progress = 80

            file_details.append({
                "document_id": doc.id,
                "file_name": doc.file_name,
                "status": doc.parse_status.value,
                "stage": TaskService._map_stage(doc.parse_status),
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
            "created_at": task.created_at,
            "started_at": task.started_at,
            "completed_at": task.completed_at,
        }

    @staticmethod
    async def get_tasks(
        db: AsyncSession, page: int = 1, page_size: int = 10,
        status: str | None = None,
    ) -> dict:
        query = select(IngestionTask)
        count_query = select(func.count(IngestionTask.id))

        if status:
            query = query.where(IngestionTask.status == status)
            count_query = count_query.where(IngestionTask.status == status)

        total_result = await db.execute(count_query)
        total = total_result.scalar()

        query = query.order_by(desc(IngestionTask.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        tasks = result.scalars().all()

        items = []
        for task in tasks:
            items.append({
                "task_id": task.id,
                "task_name": task.task_name,
                "status": task.status.value,
                "total_files": task.total_files,
                "success_files": task.success_files,
                "failed_files": task.failed_files,
                "retry_files": task.retry_files,
                "file_details": [],
                "created_at": task.created_at,
                "started_at": task.started_at,
                "completed_at": task.completed_at,
            })

        return {"total": total, "items": items}

    @staticmethod
    async def update_task_progress(db: AsyncSession, task_id: int):
        task = await db.get(IngestionTask, task_id)
        if not task:
            return

        result = await db.execute(
            select(Document).where(Document.task_id == task_id)
        )
        documents = result.scalars().all()

        task.success_files = sum(1 for d in documents if d.parse_status == ParseStatus.success)
        task.failed_files = sum(1 for d in documents if d.parse_status == ParseStatus.failed)
        task.retry_files = sum(1 for d in documents if d.parse_status == ParseStatus.retrying)
        await db.commit()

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
