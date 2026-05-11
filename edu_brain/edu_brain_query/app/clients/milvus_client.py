"""
Milvus vector database client — read-only hybrid search (dense + sparse).
"""

from typing import Any

from pymilvus import (
    AnnSearchRequest,
    Collection,
    WeightedRanker,
    connections,
)

from app.config import settings


class MilvusClient:
    """Async wrapper around pymilvus for read‑only hybrid vector search."""

    def __init__(self):
        self._connected = False

    async def get_client(self) -> "MilvusClient":
        """Ensure a connection to Milvus is established (lazy singleton)."""
        if not self._connected:
            connections.connect(
                alias="default",
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT,
            )
            self._connected = True
        return self

    async def hybrid_search(
        self,
        collection_name: str,
        dense_vector: list[float],
        sparse_vector: dict[int, float],
        filter_expr: str | None = None,
        limit: int = 5,
        rank_params: dict[str, Any] | None = None,
        normalize_scores: bool = True,
        output_fields: list[str] | None = None,
    ) -> list[dict]:
        """Execute a hybrid search combining dense and sparse vector retrieval.

        Returns a list of result dicts with keys matching *output_fields*
        plus ``score`` (the weighted‑ranker score) and ``id``.
        """
        await self.get_client()

        collection = Collection(name=collection_name)
        collection.load()

        # Build the dense AnnSearchRequest
        dense_req = AnnSearchRequest(
            data=[dense_vector],
            anns_field="dense_vector",
            param={"metric_type": "IP", "params": {"nprobe": 16}},
            limit=limit,
            expr=filter_expr,
        )

        # Build the sparse AnnSearchRequest
        sparse_req = AnnSearchRequest(
            data=[sparse_vector],
            anns_field="sparse_vector",
            param={"metric_type": "IP", "params": {"drop_ratio_search": 0.2}},
            limit=limit,
            expr=filter_expr,
        )

        # WeightedRanker takes positional float weights
        if rank_params is None:
            weights = [0.5, 0.5]
        else:
            weights = rank_params.get("weights", [0.5, 0.5])
        ranker = WeightedRanker(*weights)

        search_params = {
            "metric_type": "IP",
            "params": {"nprobe": 16},
        }

        if output_fields is None:
            output_fields = ["*"]

        results = collection.hybrid_search(
            reqs=[dense_req, sparse_req],
            rerank=ranker,
            limit=limit,
            search_params=search_params,
            output_fields=output_fields,
        )

        # Normalise to list of dicts
        hits: list[dict] = []
        for result_set in results:
            for hit in result_set:
                item: dict[str, Any] = {"id": str(hit.id), "score": float(hit.score)}
                for field_name in output_fields:
                    try:
                        item[field_name] = hit.entity.get(field_name)
                    except Exception:
                        item[field_name] = None
                hits.append(item)

        if normalize_scores and hits:
            max_score = max(h["score"] for h in hits)
            if max_score > 0:
                for h in hits:
                    h["score"] = h["score"] / max_score

        return hits

    @staticmethod
    def _build_item_filter(item_names: list[str]) -> str:
        """Build a Milvus filter expression for item_name membership.

        Example: ``item_name in ["doc_a","doc_b"]``
        """
        escaped = []
        for name in item_names:
            escaped_name = name.replace('"', '\\"')
            escaped.append(f'"{escaped_name}"')
        in_clause = ", ".join(escaped)
        return f"item_name in [{in_clause}]"
