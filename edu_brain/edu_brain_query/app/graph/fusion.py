from collections import defaultdict

from app.config import settings


def reciprocal_rank_fusion(
    vector_results: list,
    hyde_results: list,
    kg_results: list,
    k: int | None = None,
    top_n: int | None = None,
) -> list:
    """RRF: score = Σ 1/(k + rank). Merge and deduplicate across all retrieval paths.

    Args:
        vector_results: Results from vector_search_node
        hyde_results: Results from hyde_search_node
        kg_results: Results from kg_search_node
        k: RRF constant (default from settings.RRF_K = 60)
        top_n: Number of top results to return (default from settings.RRF_TOP_N = 20)

    Returns:
        Fused list of RetrievalResult sorted by RRF score descending
    """
    if k is None:
        k = settings.RRF_K
    if top_n is None:
        top_n = settings.RRF_TOP_N

    scores: dict[str, float] = defaultdict(float)
    result_map: dict[str, object] = {}

    all_result_sets = [vector_results, hyde_results, kg_results]

    for results in all_result_sets:
        if not results:
            continue
        for rank, res in enumerate(results):
            chunk_id = getattr(res, "chunk_id", str(id(res)))
            scores[chunk_id] += 1.0 / (k + rank + 1)
            result_map[chunk_id] = res

    sorted_ids = sorted(scores, key=lambda x: scores[x], reverse=True)
    return [result_map[cid] for cid in sorted_ids[:top_n]]


def join_results(
    vector_results: list,
    hyde_results: list,
    kg_results: list,
) -> list:
    """Join multiple retrieval result lists into a single list without fusion."""
    seen = set()
    merged = []
    for results in [vector_results, hyde_results, kg_results]:
        if not results:
            continue
        for res in results:
            chunk_id = getattr(res, "chunk_id", str(id(res)))
            if chunk_id not in seen:
                seen.add(chunk_id)
                merged.append(res)
    return merged
