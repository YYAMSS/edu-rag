from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_factory
from app.graph.workflow import ingestion_workflow
from app.graph.state import IngestionState
from app.models.document import Document, ParseStatus
from app.models.task import IngestionTask, TaskStatus
from app.services.task_service import TaskService
from app.workers.celery_app import celery_app


async def _get_db() -> AsyncSession:
    return async_session_factory()


@celery_app.task(bind=True, max_retries=3)
def run_ingestion_workflow(self, document_id: int):
    """Execute the full LangGraph ingestion workflow for a single document."""
    import asyncio

    async def _run():
        db = await _get_db()
        try:
            document = await db.get(Document, document_id)
            if not document:
                return {"status": "error", "message": f"Document not found: {document_id}"}

            initial_state: IngestionState = {
                "document_id": document_id,
                "file_name": document.file_name,
                "file_type": document.file_type.value,
                "minio_raw_path": document.minio_path,
                "format_valid": False,
                "format_error": "",
            }

            result = await ingestion_workflow.ainvoke(initial_state)

            if result.get("error"):
                document.parse_status = ParseStatus.failed
                document.parse_error = result["error"]
                document.retry_count += 1
                await db.commit()

                task = await db.get(IngestionTask, document.task_id)
                if task and document.retry_count < 3:
                    delays = [30, 120, 300]
                    delay = delays[min(document.retry_count - 1, len(delays) - 1)]
                    raise self.retry(countdown=delay)

                return {"status": "failed", "error": result["error"]}

            task = await db.get(IngestionTask, document.task_id)
            if task:
                all_done = all(
                    d.parse_status in (ParseStatus.success, ParseStatus.failed)
                    for d in task.documents
                )
                if all_done:
                    task.status = (
                        TaskStatus.success
                        if task.failed_files == 0
                        else TaskStatus.partial_success
                    )
                    task.completed_at = datetime.utcnow()
                    await db.commit()

                    await TaskService.scan_and_retry(db, task.id)

            return {"status": "success", "document_id": document_id}

        except Exception as e:
            document = await db.get(Document, document_id)
            if document:
                document.parse_status = ParseStatus.failed
                document.parse_error = str(e)
                document.retry_count += 1
                await db.commit()

            if self.request.retries < self.max_retries:
                delays = [30, 120, 300]
                delay = delays[min(self.request.retries, len(delays) - 1)]
                raise self.retry(countdown=delay, exc=e)

            return {"status": "failed", "error": str(e)}
        finally:
            await db.close()

    return asyncio.run(_run())


@celery_app.task
def check_task_completion(task_id: int):
    """Scan completed tasks for failed documents and trigger retries."""
    import asyncio

    async def _run():
        db = await _get_db()
        try:
            await TaskService.scan_and_retry(db, task_id)
        finally:
            await db.close()

    return asyncio.run(_run())
