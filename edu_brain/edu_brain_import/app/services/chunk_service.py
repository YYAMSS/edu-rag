from sqlalchemy.ext.asyncio import AsyncSession
from app.models.chunk import Chunk
from app.models.document import Document


class DocumentChunker:
    CHUNK_SIZE = 512
    OVERLAP = 50

    @staticmethod
    async def chunk_and_store(
        db: AsyncSession,
        document_id: int,
        text: str,
        item_name: str,
    ) -> list[dict]:
        document = await db.get(Document, document_id)
        content_type = document.content_type.value if document else ""
        course_id = document.course_id if document else None

        words = text.split()
        chunks_data = []
        i = 0
        chunk_index = 0

        while i < len(words):
            chunk_words = words[i:i + DocumentChunker.CHUNK_SIZE]
            chunk_text = " ".join(chunk_words)
            char_start = len(" ".join(words[:i])) if i > 0 else 0
            char_end = char_start + len(chunk_text)

            contextual_header = f"[知识点:{item_name}]"
            if document and document.chapter_name:
                contextual_header = f"[课程:{document.chapter_name}][知识点:{item_name}]"

            chunk = Chunk(
                document_id=document_id,
                chunk_index=chunk_index,
                item_name=item_name,
                chunk_text=chunk_text,
                contextual_header=contextual_header,
                content_type=content_type,
                course_id=course_id,
                char_start=char_start,
                char_end=char_end,
            )
            db.add(chunk)
            chunks_data.append({
                "index": chunk_index,
                "text": chunk_text,
                "item_name": item_name,
                "contextual_header": contextual_header,
            })

            i += DocumentChunker.CHUNK_SIZE - DocumentChunker.OVERLAP
            chunk_index += 1

        await db.commit()
        return chunks_data
