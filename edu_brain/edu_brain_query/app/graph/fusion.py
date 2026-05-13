from typing import TypedDict


class RetrievalState(TypedDict):
    query: str
    mode: str
    session_id: str | None
    filters: dict | None
    fusion_inputs: list[list[dict]]
    fused_results: list[dict]
    reranked_results: list[dict]
    source_type: str
    citations: list[dict]
    error: str


def reciprocal_rank_fusion(result_sets: list[list[dict]], k: int = 60, top_n: int = 20) -> list[dict]:
    scores: dict[str, tuple[float, dict]] = {}
    for results in result_sets:
        if not results:
            continue
        for rank, item in enumerate(results):
            doc_id = item.get("chunk_id") or item.get("id", str(rank))
            rrf_score = 1.0 / (k + rank + 1)
            if doc_id in scores:
                scores[doc_id] = (scores[doc_id][0] + rrf_score, scores[doc_id][1])
            else:
                scores[doc_id] = (rrf_score, item)
    sorted_items = sorted(scores.values(), key=lambda x: x[0], reverse=True)
    return [item for _, item in sorted_items[:top_n]]
