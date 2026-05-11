import asyncio
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.bge_m3_client import bge_m3_client, EMBED_BATCH_SIZE
from app.clients.milvus_client import milvus_client
from app.core.exceptions import EmbeddingError
from app.models.chunk import Chunk, EmbeddingStatus


class EmbedService:
    @staticmethod
    def build_embedding_input(chunk: dict) -> str:
        return f"{chunk['item_name']}\n{chunk['chunk_text']}"

    @staticmethod
    def embed_chunks(chunks: list[dict]) -> list[dict]:
        texts = [EmbedService.build_embedding_input(c) for c in chunks]
        return bge_m3_client.embed_batch(texts)

    @staticmethod
    async def embed_and_store(
        db: AsyncSession, document_id: int,
        content_type: str = "", course_id: str = "",
        project_id: str = "", chapter_name: str = "",
        question_bank_name: str = "", question_type: str = "",
        file_name: str = "",
    ):
        result = await db.execute(
            select(Chunk).where(
                Chunk.document_id == document_id,
                Chunk.embedding_status == EmbeddingStatus.pending,
            )
        )
        chunks = result.scalars().all()

        if not chunks:
            return

        chunks_data = [
            {
                "id": c.id,
                "item_name": c.item_name,
                "chunk_text": c.chunk_text,
                "content_type": content_type,
                "course_id": str(course_id) if course_id else "",
                "project_id": str(project_id) if project_id else "",
                "chapter_name": chapter_name or "",
                "question_bank_name": question_bank_name or "",
                "question_type": question_type or "",
                "file_name": file_name,
            }
            for c in chunks
        ]

        for i in range(0, len(chunks_data), EMBED_BATCH_SIZE):
            batch_chunks = chunks_data[i:i + EMBED_BATCH_SIZE]
            batch_models = chunks[i:i + EMBED_BATCH_SIZE]

            for attempt in range(3):
                try:
                    embeddings = EmbedService.embed_chunks(batch_chunks)

                    milvus_data = []
                    for chunk, emb in zip(batch_chunks, embeddings):
                        milvus_id = str(uuid.uuid4())
                        milvus_data.append({
                            "id": milvus_id,
                            "chunk_id": str(chunk["id"]),
                            "item_name": chunk["item_name"],
                            "content_type": chunk["content_type"],
                            "course_id": chunk["course_id"],
                            "project_id": chunk["project_id"],
                            "chapter_name": chunk["chapter_name"],
                            "question_bank_name": chunk["question_bank_name"],
                            "question_type": chunk["question_type"],
                            "file_name": chunk["file_name"],
                            "text": chunk["chunk_text"][:65535],
                            "dense_embedding": emb["dense"],
                            "sparse_embedding": emb["sparse"],
                        })

                    milvus_client.insert_vectors(milvus_data)

                    for model, data in zip(batch_models, milvus_data):
                        model.milvus_id = data["id"]
                        model.embedding_status = EmbeddingStatus.success

                    await db.commit()
                    break

                except Exception:
                    if attempt < 2:
                        await asyncio.sleep(5)
                    else:
                        for model in batch_models:
                            model.embedding_status = EmbeddingStatus.failed
                        await db.commit()
                        raise EmbeddingError(
                            f"Embedding batch failed after 3 attempts "
                            f"(chunks {batch_chunks[0]['id']}-{batch_chunks[-1]['id']})"
                        )
