from app.config import settings

EMBED_BATCH_SIZE = 32


class BGEM3EmbedClient:
    def __init__(self):
        self._model = None

    @property
    def model(self):
        if self._model is None:
            from FlagEmbedding import BGEM3FlagModel
            self._model = BGEM3FlagModel(
                settings.BGE_M3_MODEL_PATH, use_fp16=True
            )
        return self._model

    def embed_batch(self, texts: list[str]) -> list[dict]:
        all_embeddings = []
        for i in range(0, len(texts), EMBED_BATCH_SIZE):
            batch = texts[i:i + EMBED_BATCH_SIZE]
            output = self.model.encode(
                batch,
                batch_size=EMBED_BATCH_SIZE,
                return_dense=True,
                return_sparse=True,
            )
            for j in range(len(batch)):
                all_embeddings.append({
                    "dense": output["dense_vecs"][j].tolist(),
                    "sparse": output["lexical_weights"][j],
                })
        return all_embeddings

    def embed_single(self, text: str) -> dict:
        results = self.embed_batch([text])
        return results[0]


bge_m3_client = BGEM3EmbedClient()
