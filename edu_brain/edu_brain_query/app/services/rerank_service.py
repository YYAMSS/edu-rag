from dataclasses import dataclass

from app.config import settings


@dataclass
class RerankResult:
    index: int
    text: str
    score: float


class RerankService:
    """Re-rank candidates using bge-reranker-large after RRF fusion."""

    def __init__(self):
        self._tokenizer = None
        self._model = None

    def _load_model(self):
        if self._model is not None:
            return
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        model_path = settings.RERANKER_MODEL_PATH
        self._tokenizer = AutoTokenizer.from_pretrained(model_path)
        self._model = AutoModelForSequenceClassification.from_pretrained(model_path)
        self._model.eval()

    def rerank(
        self,
        query: str,
        candidates: list[str],
        top_k: int | None = None,
    ) -> list[RerankResult]:
        """Re-rank candidates against query.

        Args:
            query: The user query
            candidates: List of candidate text strings
            top_k: Number of top results to return (default: settings.RERANK_TOP_K = 5)

        Returns:
            Sorted list of RerankResult by relevance score descending
        """
        if top_k is None:
            top_k = settings.RERANK_TOP_K

        if not candidates:
            return []

        self._load_model()

        import torch

        pairs = [[query, cand] for cand in candidates]

        with torch.no_grad():
            inputs = self._tokenizer(
                pairs,
                padding=True,
                truncation=True,
                return_tensors="pt",
                max_length=512,
            )
            scores = self._model(**inputs).logits.squeeze(-1)

        indexed_scores = list(enumerate(scores.tolist()))
        indexed_scores.sort(key=lambda x: x[1], reverse=True)

        top_n = min(top_k, len(candidates))
        return [
            RerankResult(index=idx, text=candidates[idx], score=float(score))
            for idx, score in indexed_scores[:top_n]
        ]
