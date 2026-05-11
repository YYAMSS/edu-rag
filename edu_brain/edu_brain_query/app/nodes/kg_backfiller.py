"""
Backfiller — reverse-looks up chunk content from MySQL by chunk IDs.

After the KG search produces results keyed by entity names, the backfiller
enriches each result with the actual text content of its associated chunk.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from app.db.mysql_session import async_session_factory
from app.models.chunk import Chunk


class Backfiller:
    """Resolves chunk IDs to full chunk text via a MySQL read query."""

    async def lookup_chunks(self, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Given a list of result dicts (each expected to have a ``chunk_id``
        key), fetch the corresponding ``Chunk`` rows and enrich each result
        with ``content`` and ``item_name``.

        Results are returned sorted by ``total_score`` descending.
        """
        if not results:
            return []

        # ── Collect unique integer chunk IDs ─────────────────────────────
        chunk_ids: set[int] = set()
        for r in results:
            cid = r.get("chunk_id")
            if cid is not None:
                try:
                    chunk_ids.add(int(cid))
                except (ValueError, TypeError):
                    pass

        # ── Fetch chunks from MySQL ─────────────────────────────────────
        chunks_map: dict[int, Chunk] = {}
        if chunk_ids:
            chunks_map = await self._fetch_chunks(list(chunk_ids))

        # ── Enrich results with chunk content ───────────────────────────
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

        # ── Sort by total_score descending (stable for equal scores) ────
        enriched.sort(
            key=lambda x: float(x.get("total_score", 0)), reverse=True
        )
        return enriched

    async def _fetch_chunks(self, chunk_ids: list[int]) -> dict[int, Chunk]:
        """Run a ``SELECT … WHERE id IN (…)`` query and return a mapping
        from chunk ID to ``Chunk`` ORM instance."""
        async with async_session_factory() as session:
            stmt = select(Chunk).where(Chunk.id.in_(chunk_ids))
            result = await session.execute(stmt)
            chunks = result.scalars().all()
            return {chunk.id: chunk for chunk in chunks}
