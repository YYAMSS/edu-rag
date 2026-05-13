import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.chunk import Chunk, EmbeddingStatus
from app.models.document import Document
from app.clients.bge_m3_client import bge_m3_client
from app.clients.milvus_client import milvus_client


class EmbedService:
    @staticmethod
    async def embed_and_store(
        db: AsyncSession,
        document_id: int,
        content_type: str = "",
        course_id: str = "",
        project_id: str = "",
        chapter_name: str = "",
        question_bank_name: str = "",
        file_name: str = "",
    ):
        result = await db.execute(
            select(Chunk).where(Chunk.document_id == document_id)
        )
        chunks = result.scalars().all()

        if not chunks:
            return

        chunk_texts = [chunk.chunk_text for chunk in chunks]
        embeddings = bge_m3_client.embed(chunk_texts)

        insert_data = []
        for i, chunk in enumerate(chunks):
            milvus_id = str(uuid.uuid4())
            insert_data.append({
                "id": milvus_id,
                "chunk_id": chunk.id,
                "document_id": document_id,
                "item_name": chunk.item_name,
                "content_type": content_type,
                "course_id": course_id,
                "dense_vector": embeddings[i]["dense"],
                "sparse_vector": embeddings[i]["sparse"],
                "chunk_text": chunk.chunk_text,
                "file_name": file_name,
            })
            chunk.milvus_id = milvus_id
            chunk.embedding_status = EmbeddingStatus.success

        try:
            milvus_client.insert(insert_data)
        except Exception as e:
            for chunk in chunks:
                chunk.embedding_status = EmbeddingStatus.failed
            raise e

        await db.commit()
