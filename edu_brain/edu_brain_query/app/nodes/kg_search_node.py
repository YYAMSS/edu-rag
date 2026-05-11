"""
Knowledge Graph (KG) search node.

Orchestrates the full KG retrieval pipeline:
  1. Validate inputs
  2. Extract entities from the rewritten query
  3. Align colloquial entities to graph entity names
  4. For each (item_name, entity) pair:
     a. Exact search; on miss -> fuzzy fallback (up to 3 results)
     b. For each seed result, fetch one-hop neighbours
     c. Weight seeds at 2.0, neighbours at 1.0
  5. Backfill chunk text from MySQL
  6. Return as a list of RetrievalResult objects
"""

from __future__ import annotations

from typing import Any

from app.core.exceptions import InvalidQueryError, RetrievalError
from app.nodes.base import BaseRetrievalNode, RetrievalResult
from app.nodes.kg_aligner import EntityAligner
from app.nodes.kg_backfiller import Backfiller
from app.nodes.kg_extractor import EntityExtractor
from app.nodes.kg_graph_reader import GraphReader


class KgSearchNode(BaseRetrievalNode):
    """KG retrieval node that combines entity extraction, alignment,
    exact->fuzzy Neo4j lookup, one-hop expansion, and chunk backfilling."""

    def __init__(self) -> None:
        super().__init__()
        self._extractor = EntityExtractor()
        self._aligner = EntityAligner()
        self._graph_reader = GraphReader()
        self._backfiller = Backfiller()

    # ── Main entry point ────────────────────────────────────────────────

    async def execute(self, state: dict[str, Any]) -> list[RetrievalResult]:
        # ── Step 1: Validate ────────────────────────────────────────────
        rewritten_query: str = state.get("rewritten_query", "")
        if not rewritten_query or not rewritten_query.strip():
            raise InvalidQueryError("rewritten_query must not be empty")

        filters: dict[str, Any] = state.get("filters", {})
        item_names: list[str] = filters.get("item_names", [])
        if not item_names:
            raise InvalidQueryError(
                "filters.item_names must not be empty for KG search"
            )

        # ── Step 2: Extract entities ────────────────────────────────────
        entities = await self._extractor.extract(rewritten_query)
        if not entities:
            raise RetrievalError("No entities extracted from query")

        # ── Step 3: Align entities ──────────────────────────────────────
        aligned_entities = await self._aligner.align(entities)

        # ── Step 4.1: Form (item_name, entity) pairs -> Neo4j queries ───
        seed_results: list[dict[str, Any]] = []

        for item_name in item_names:
            for entity in aligned_entities:
                # 4.1a: Exact search
                exact = await self._graph_reader.exact_search(
                    item_name, entity
                )
                if exact:
                    for r in exact:
                        r["_source"] = "exact"
                        r["_item_name"] = item_name
                        r["_entity"] = entity
                        r["_seed_weight"] = 2.0
                    seed_results.extend(exact)
                else:
                    # 4.1b: Fuzzy fallback (3 results)
                    fuzzy = await self._graph_reader.fuzzy_search(
                        item_name, entity, top_k=3
                    )
                    for r in fuzzy:
                        r["_source"] = "fuzzy"
                        r["_item_name"] = item_name
                        r["_entity"] = entity
                        r["_seed_weight"] = 2.0
                    seed_results.extend(fuzzy)

        # ── Step 4.2: One-hop expansion ─────────────────────────────────
        seen_entity_names: set[str] = set()
        one_hop_results: list[dict[str, Any]] = []

        for seed in seed_results:
            entity_name = seed.get("name", "")
            if entity_name and entity_name not in seen_entity_names:
                seen_entity_names.add(entity_name)
                neighbors = await self._graph_reader.get_one_hop(entity_name)
                for neighbor in neighbors:
                    neighbor["_source"] = "one_hop"
                    neighbor["_neighbor_weight"] = 1.0
                    neighbor["_seed_entity"] = entity_name
                one_hop_results.extend(neighbors)

        # ── Combine with weights ───────────────────────────────────────
        combined: list[dict[str, Any]] = []
        for r in seed_results:
            r["total_score"] = r.get("_seed_weight", 2.0)
            combined.append(r)
        for r in one_hop_results:
            r["total_score"] = r.get("_neighbor_weight", 1.0)
            combined.append(r)

        # ── Step 4.3: Backfill chunks ──────────────────────────────────
        backfilled = await self._backfiller.lookup_chunks(combined)

        # ── Step 5: Convert to RetrievalResult ─────────────────────────
        retrieval_results: list[RetrievalResult] = []
        for r in backfilled:
            chunk_id = r.get("chunk_id", r.get("id", ""))
            content = r.get("content", r.get("chunk_text", ""))
            item_name = r.get("item_name", r.get("_item_name", ""))
            score = r.get("total_score", 0.0)

            retrieval_results.append(
                RetrievalResult(
                    chunk_id=str(chunk_id),
                    content=str(content),
                    item_name=str(item_name),
                    score=float(score),
                )
            )

        return retrieval_results
