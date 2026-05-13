from app.config import settings


class BGEM3Client:
    def __init__(self):
        self._model = None

    @property
    def model(self):
        if self._model is None:
            from FlagEmbedding import BGEM3FlagModel
            self._model = BGEM3FlagModel(
                settings.BGE_M3_MODEL_PATH,
                use_fp16=True,
            )
        return self._model

    def embed(self, texts: list[str]) -> list[dict]:
        output = self.model.encode(texts, return_dense=True, return_sparse=True)
        results = []
        for i in range(len(texts)):
            results.append({
                "dense": output["dense_vecs"][i].tolist(),
                "sparse": dict(output["lexical_weights"][i]) if output.get("lexical_weights") else {},
            })
        return results


bge_m3_client = BGEM3Client()
