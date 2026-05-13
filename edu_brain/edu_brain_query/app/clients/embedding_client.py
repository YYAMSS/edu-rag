from app.config import settings


class EmbeddingClient:
    def __init__(self):
        self._bge_model = None
        self._reranker_model = None

    @property
    def bge_model(self):
        if self._bge_model is None:
            from FlagEmbedding import BGEM3FlagModel
            self._bge_model = BGEM3FlagModel(settings.BGE_M3_MODEL_PATH, use_fp16=True)
        return self._bge_model

    @property
    def reranker_model(self):
        if self._reranker_model is None:
            from FlagEmbedding import FlagReranker
            self._reranker_model = FlagReranker(settings.RERANKER_MODEL_PATH, use_fp16=True)
        return self._reranker_model

    def embed_query(self, text: str) -> dict:
        output = self.bge_model.encode([text], return_dense=True, return_sparse=True)
        return {
            "dense": output["dense_vecs"][0].tolist(),
            "sparse": dict(output["lexical_weights"][0]) if output.get("lexical_weights") else {},
        }

    def rerank(self, query: str, passages: list[str]) -> list[float]:
        pairs = [[query, p] for p in passages]
        scores = self.reranker_model.compute_score(pairs)
        if isinstance(scores, float):
            scores = [scores]
        return list(scores)


embedding_client = EmbeddingClient()
