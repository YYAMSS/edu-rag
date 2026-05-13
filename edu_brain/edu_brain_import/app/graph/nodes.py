from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session_factory
from app.graph.state import IngestionState
from app.models.document import Document, ParseStatus
from app.services.convert_service import ConvertService
from app.services.item_name_service import ItemNameExtractor
from app.services.chunk_service import DocumentChunker
from app.services.entity_service import EntityExtractor
from app.services.embed_service import EmbedService
from app.services.task_service import TaskService


async def validate_and_store_node(state: IngestionState) -> IngestionState:
    db: AsyncSession = async_session_factory()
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
    if not state.get("format_valid"):
        return state
    db: AsyncSession = async_session_factory()
    try:
        document = await db.get(Document, state["document_id"])
        if document:
            document.parse_status = ParseStatus.converting
            await db.commit()

        converted_text = await ConvertService.convert_and_store(
            db, state["document_id"], state["file_type"],
            state["minio_raw_path"], 0,
        )
        state["converted_text"] = converted_text

        document = await db.get(Document, state["document_id"])
        if document:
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
    if state.get("error"):
        return state
    db: AsyncSession = async_session_factory()
    try:
        item_name = await ItemNameExtractor.extract(state["file_name"])
        state["item_name"] = item_name
        chunks = await DocumentChunker.chunk_and_store(
            db, state["document_id"], state["converted_text"], item_name,
        )
        state["chunks"] = chunks
        document = await db.get(Document, state["document_id"])
        if document:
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
    if state.get("error"):
        return state
    db: AsyncSession = async_session_factory()
    try:
        await EntityExtractor.extract_and_store(db, state["document_id"], state.get("chunks", []))
        document = await db.get(Document, state["document_id"])
        if document:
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
    if state.get("error"):
        return state
    db: AsyncSession = async_session_factory()
    try:
        document = await db.get(Document, state["document_id"])
        await EmbedService.embed_and_store(
            db, state["document_id"],
            content_type=document.content_type.value if document else "",
            course_id=str(document.course_id) if document and document.course_id else "",
            chapter_name=document.chapter_name if document else "",
            file_name=document.file_name if document else "",
        )
        document = await db.get(Document, state["document_id"])
        if document:
            document.parse_status = ParseStatus.success
            await db.commit()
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
