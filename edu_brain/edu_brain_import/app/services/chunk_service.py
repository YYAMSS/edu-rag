import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import Chunk

MAX_CHUNK_SIZE = 512
OVERLAP_SIZE = 50


class DocumentChunker:
    @staticmethod
    def _estimate_tokens(text: str) -> int:
        return int(len(text) * 1.3)

    @staticmethod
    def _split_by_paragraphs(text: str) -> list[str]:
        parts = re.split(r"\n{2,}", text.strip())
        return [p.strip() for p in parts if p.strip()]

    @staticmethod
    def _semantic_split(text: str) -> list[str]:
        sentences = re.split(r"(?<=[。；!?.])", text)
        chunks = []
        current = ""
        for sent in sentences:
            if DocumentChunker._estimate_tokens(current + sent) <= MAX_CHUNK_SIZE:
                current += sent
            else:
                if current:
                    chunks.append(current)
                current = sent
        if current:
            chunks.append(current)
        return chunks

    @staticmethod
    def _get_tail(text: str, token_count: int) -> str:
        char_count = int(token_count / 1.3)
        return text[-char_count:] if len(text) > char_count else text

    @classmethod
    def _add_overlap(cls, chunks: list[dict]) -> list[dict]:
        for i, chunk in enumerate(chunks):
            if i > 0:
                overlap = cls._get_tail(chunks[i - 1]["chunk_text"], OVERLAP_SIZE)
                chunk["chunk_text"] = overlap + chunk["chunk_text"]
        return chunks

    @classmethod
    def chunk(cls, text: str, item_name: str) -> list[dict]:
        paragraphs = cls._split_by_paragraphs(text)

        chunks = []
        for para in paragraphs:
            if cls._estimate_tokens(para) <= MAX_CHUNK_SIZE:
                chunks.append({"chunk_text": para, "item_name": item_name})
            else:
                sub_texts = cls._semantic_split(para)
                chunks.extend(
                    {"chunk_text": sc, "item_name": item_name}
                    for sc in sub_texts
                )

        return cls._add_overlap(chunks)

    @staticmethod
    async def chunk_and_store(
        db: AsyncSession, document_id: int, converted_text: str, item_name: str
    ) -> list[dict]:
        chunks_data = DocumentChunker.chunk(converted_text, item_name)

        chunk_records = []
        for idx, chunk_data in enumerate(chunks_data):
            chunk = Chunk(
                document_id=document_id,
                chunk_index=idx,
                item_name=item_name,
                chunk_text=chunk_data["chunk_text"],
                char_start=idx * MAX_CHUNK_SIZE,
                char_end=(idx + 1) * MAX_CHUNK_SIZE,
            )
            db.add(chunk)
            chunk_records.append(chunk)

        await db.commit()

        return [
            {
                "id": c.id,
                "chunk_index": c.chunk_index,
                "chunk_text": c.chunk_text,
                "item_name": c.item_name,
                "document_id": c.document_id,
            }
            for c in chunk_records
        ]
