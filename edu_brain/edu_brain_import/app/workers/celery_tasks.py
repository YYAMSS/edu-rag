import asyncio
from app.workers.celery_app import celery_app
from app.graph.workflow import ingestion_graph
from app.graph.state import IngestionState
from app.services.task_service import TaskService


@celery_app.task(name="run_ingestion_workflow")
def run_ingestion_workflow(document_id: int):
    async def _run():
        state: IngestionState = {
            "document_id": document_id,
            "format_valid": False,
            "format_error": "",
            "file_name": "",
            "file_type": "",
            "minio_raw_path": "",
            "converted_text": "",
            "minio_converted_path": "",
            "item_name": "",
            "chunks": [],
            "entities": [],
            "error": "",
        }
        await ingestion_graph.ainvoke(state)
    asyncio.run(_run())


@celery_app.task(name="retry_failed_documents")
def retry_failed_documents(task_id: int):
    async def _retry():
        await TaskService.scan_and_retry(task_id)
    asyncio.run(_retry())
