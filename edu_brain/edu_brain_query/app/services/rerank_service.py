from app.clients.embedding_client import embedding_client
from app.config import settings


class RerankService:
    @staticmethod
    def rerank(query: str, passages: list[dict], top_k: int = None, threshold: float = None) -> list[dict]:
        if top_k is None:
            top_k = settings.RERANK_TOP_K
        if threshold is None:
            threshold = settings.RERANK_THRESHOLD

        if not passages:
            return []

        texts = [p.get("text", "") for p in passages]
        scores = embedding_client.rerank(query, texts)

        scored = list(zip(passages, scores))
        scored.sort(key=lambda x: x[1], reverse=True)

        results = []
        for passage, score in scored[:top_k]:
            if score >= threshold:
                passage["rerank_score"] = score
                results.append(passage)

        return results
