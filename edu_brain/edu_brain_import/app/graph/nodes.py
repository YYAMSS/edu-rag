from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_factory
from app.graph.state import IngestionState
from app.models.document import Document, ParseStatus
from app.models.task import IngestionTask
from app.services.convert_service import ConvertService
from app.services.item_name_service import ItemNameExtractor
from app.services.chunk_service import DocumentChunker
from app.services.entity_service import EntityExtractor
from app.services.embed_service import EmbedService
from app.services.task_service import TaskService


async def _get_db() -> AsyncSession:
    return async_session_factory()


async def validate_and_store_node(state: IngestionState) -> IngestionState:
    """Node 1: Validate format and store raw file (already done in API layer).
    This node confirms the document record exists and sets format_valid=True."""
    db = await _get_db()
    try:
        document = await db.get(Document, state["document_id"])
        if not document:
            state["format_valid"] = False
            state["format_error"] = f"Document not found: {state['document_id']}"
            return state

        state["format_valid"] = True
        state["file_name"] = document.file_name
        state["file_type"] = document.file_type.value
        state["minio_raw_path"] = document.minio_path
        return state
    finally:
        await db.close()


async def convert_format_node(state: IngestionState) -> IngestionState:
    """Node 2: Convert file to markdown based on file_type."""
    db = await _get_db()
    try:
        document = await db.get(Document, state["document_id"])
        document.parse_status = ParseStatus.converting
        await db.commit()

        converted_text = await ConvertService.convert_and_store(
            db, state["document_id"], state["file_type"],
            state["minio_raw_path"], 0,  # task_id from document
        )

        state["converted_text"] = converted_text
        state["minio_converted_path"] = document.converted_path or ""

        document.parse_status = ParseStatus.chunking
        await db.commit()
        return state
    except Exception as e:
        state["error"] = str(e)
        document = await db.get(Document, state["document_id"])
        if document:
            document.parse_status = ParseStatus.failed
            document.parse_error = str(e)
            await db.commit()
        return state
    finally:
        await db.close()


async def chunk_and_extract_item_name_node(state: IngestionState) -> IngestionState:
    """Node 3: Extract item_name via LLM, chunk text, inject item_name into every chunk."""
    db = await _get_db()
    try:
        item_name = await ItemNameExtractor.extract(state["file_name"])
        state["item_name"] = item_name

        chunks = await DocumentChunker.chunk_and_store(
            db, state["document_id"], state["converted_text"], item_name,
        )
        state["chunks"] = chunks

        document = await db.get(Document, state["document_id"])
        document.parse_status = ParseStatus.extracting
        await db.commit()
        return state
    except Exception as e:
        state["error"] = str(e)
        document = await db.get(Document, state["document_id"])
        if document:
            document.parse_status = ParseStatus.failed
            document.parse_error = str(e)
            await db.commit()
        return state
    finally:
        await db.close()


async def extract_entities_node(state: IngestionState) -> IngestionState:
    """Node 4: Extract entities and relations from each chunk, write to Neo4j."""
    db = await _get_db()
    try:
        await EntityExtractor.extract_and_store(
            db, state["document_id"], state["chunks"],
        )
        state["entities"] = []

        document = await db.get(Document, state["document_id"])
        document.parse_status = ParseStatus.embedding
        await db.commit()
        return state
    except Exception as e:
        state["error"] = str(e)
        document = await db.get(Document, state["document_id"])
        if document:
            document.parse_status = ParseStatus.failed
            document.parse_error = str(e)
            await db.commit()
        return state
    finally:
        await db.close()


async def embed_and_store_node(state: IngestionState) -> IngestionState:
    """Node 5: Generate BGE-M3 dense+sparse vectors, write to Milvus."""
    db = await _get_db()
    try:
        document = await db.get(Document, state["document_id"])

        await EmbedService.embed_and_store(
            db, state["document_id"],
            content_type=document.content_type.value if document else "",
            course_id=str(document.course_id) if document and document.course_id else "",
            project_id=str(document.project_id) if document and document.project_id else "",
            chapter_name=document.chapter_name if document else "",
            question_bank_name=document.question_bank_name if document else "",
            file_name=document.file_name if document else "",
        )

        document = await db.get(Document, state["document_id"])
        document.parse_status = ParseStatus.success
        await db.commit()

        if document:
            await TaskService.update_task_progress(db, document.task_id)

        return state
    except Exception as e:
        state["error"] = str(e)
        document = await db.get(Document, state["document_id"])
        if document:
            document.parse_status = ParseStatus.failed
            document.parse_error = str(e)
            await db.commit()
        return state
    finally:
        await db.close()
