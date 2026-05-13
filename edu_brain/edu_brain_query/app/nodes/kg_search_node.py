"""
Knowledge Graph (KG) search node -- orchestrates entity extraction, alignment,
Neo4j lookup, one-hop expansion, and chunk backfilling.
"""

from typing import Any
from app.nodes.base import RetrievalNode
from app.graph.fusion import RetrievalState
from app.nodes.kg_extractor import EntityExtractor
from app.nodes.kg_aligner import EntityAligner
from app.nodes.kg_graph_reader import GraphReader
from app.nodes.kg_backfiller import Backfiller


class KGSearchNode(RetrievalNode):
    """KG retrieval node that combines entity extraction, alignment,
    exact->fuzzy Neo4j lookup, one-hop expansion, and chunk backfilling."""

    def __init__(self) -> None:
        super().__init__()
        self._extractor = EntityExtractor()
        self._aligner = EntityAligner()
        self._graph_reader = GraphReader()
        self._backfiller = Backfiller()

    async def execute(self, state: RetrievalState) -> RetrievalState:
        try:
            query = state.get("query", "")
            if not query or not query.strip():
                return state

            filters = state.get("filters") or {}
            item_names = filters.get("item_names", [])

            # Step 1: Extract entities
            entities = await self._extractor.extract(query)
            if not entities:
                return state

            # Step 2: Align entities
            aligned_entities = await self._aligner.align(entities)

            # Step 3: Search Neo4j (exact then fuzzy) for each (item_name, entity) pair
            seed_results: list[dict[str, Any]] = []
            search_item_names = item_names if item_names else [""]

            for item_name in search_item_names:
                for entity in aligned_entities:
                    if item_name:
                        exact = await self._graph_reader.exact_search(item_name, entity)
                    else:
                        exact = []

                    if exact:
                        for r in exact:
                            r["_source"] = "exact"
                            r["_item_name"] = item_name
                            r["_entity"] = entity
                            r["_seed_weight"] = 2.0
                        seed_results.extend(exact)
                    else:
                        fuzzy = await self._graph_reader.fuzzy_search(item_name, entity, top_k=3) if item_name else []
                        for r in fuzzy:
                            r["_source"] = "fuzzy"
                            r["_item_name"] = item_name
                            r["_entity"] = entity
                            r["_seed_weight"] = 2.0
                        seed_results.extend(fuzzy)

            # Step 4: One-hop expansion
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

            # Step 5: Combine with weights
            combined: list[dict[str, Any]] = []
            for r in seed_results:
                r["total_score"] = r.get("_seed_weight", 2.0)
                combined.append(r)
            for r in one_hop_results:
                r["total_score"] = r.get("_neighbor_weight", 1.0)
                combined.append(r)

            # Step 6: Backfill chunks from MySQL
            backfilled = await self._backfiller.lookup_chunks(combined)

            # Step 7: Convert to uniform hit format and append to fusion_inputs
            hits = []
            for r in backfilled:
                hits.append({
                    "chunk_id": str(r.get("chunk_id", r.get("id", ""))),
                    "text": r.get("content", r.get("chunk_text", "")),
                    "item_name": r.get("item_name", r.get("_item_name", "")),
                    "score": float(r.get("total_score", 0.0)),
                })

            if hits:
                state["fusion_inputs"].append(hits)

        except Exception:
            pass

        return state
