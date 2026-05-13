"""
Backfiller -- reverse-looks up chunk content from MySQL by chunk IDs.
"""

from typing import Any
from sqlalchemy import select
from app.db.mysql_session import async_session_factory
from app.models.chunk import Chunk


class Backfiller:
    """Resolves chunk IDs to full chunk text via a MySQL read query."""

    async def lookup_chunks(self, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not results:
            return []

        chunk_ids: set[int] = set()
        for r in results:
            cid = r.get("chunk_id")
            if cid is not None:
                try:
                    chunk_ids.add(int(cid))
                except (ValueError, TypeError):
                    pass

        chunks_map: dict[int, Chunk] = {}
        if chunk_ids:
            chunks_map = await self._fetch_chunks(list(chunk_ids))

        enriched: list[dict[str, Any]] = []
        for r in results:
            cid = r.get("chunk_id")
            try:
                cid_int = int(cid) if cid is not None else None
            except (ValueError, TypeError):
                cid_int = None

            if cid_int is not None and cid_int in chunks_map:
                chunk = chunks_map[cid_int]
                r["content"] = chunk.chunk_text
                r["item_name"] = r.get("item_name") or chunk.item_name
            enriched.append(r)

        enriched.sort(key=lambda x: float(x.get("total_score", 0)), reverse=True)
        return enriched

    async def _fetch_chunks(self, chunk_ids: list[int]) -> dict[int, Chunk]:
        async with async_session_factory() as session:
            stmt = select(Chunk).where(Chunk.id.in_(chunk_ids))
            result = await session.execute(stmt)
            chunks = result.scalars().all()
            return {chunk.id: chunk for chunk in chunks}
