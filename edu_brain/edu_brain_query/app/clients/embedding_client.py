"""
Embedding client — BGE‑M3 dense + sparse vector generation.
"""

from typing import Any

from app.config import settings


class EmbeddingClient:
    """Lazy‑loading wrapper around FlagEmbedding's ``BGEM3FlagModel``.

    Produces both dense (1024‑dim) and lexical (sparse) vectors from
    arbitrary text input.
    """

    def __init__(self, model_path: str | None = None):
        self._model_path = model_path or settings.BGE_M3_MODEL_PATH
        self._model: Any = None

    async def get_model(self):
        """Lazy singleton — load the model on first access."""
        if self._model is None:
            from FlagEmbedding import BGEM3FlagModel

            self._model = BGEM3FlagModel(
                self._model_path,
                use_fp16=True,
            )
        return self._model

    def encode_query(
        self,
        text: str,
        return_dense: bool = True,
        return_sparse: bool = True,
    ) -> dict:
        """Encode a single query string.

        Returns a dict with keys ``dense`` (list[float]) and/or
        ``sparse`` (dict[int, float]) depending on the flags.
        """
        model = self._model  # model must be loaded first via get_model()
        if model is None:
            raise RuntimeError("Model not loaded.  Call await get_model() first.")

        output = model.encode(
            [text],
            return_dense=return_dense,
            return_sparse=return_sparse,
            batch_size=1,
        )

        result: dict = {}
        if return_dense and "dense_vecs" in output:
            result["dense"] = output["dense_vecs"][0].tolist()
        if return_sparse and "lexical_weights" in output:
            sparse_dict = output["lexical_weights"][0]
            # Ensure keys are plain ints
            result["sparse"] = {int(k): float(v) for k, v in sparse_dict.items()}

        return result

    def encode_batch(
        self,
        texts: list[str],
        return_dense: bool = True,
        return_sparse: bool = True,
    ) -> list[dict]:
        """Batch‑encode a list of texts with batch_size=32."""
        model = self._model
        if model is None:
            raise RuntimeError("Model not loaded.  Call await get_model() first.")

        batch_size = 32
        results: list[dict] = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            output = model.encode(
                batch,
                return_dense=return_dense,
                return_sparse=return_sparse,
                batch_size=batch_size,
            )

            for j in range(len(batch)):
                item: dict = {}
                if return_dense and "dense_vecs" in output:
                    item["dense"] = output["dense_vecs"][j].tolist()
                if return_sparse and "lexical_weights" in output:
                    sparse_dict = output["lexical_weights"][j]
                    item["sparse"] = {
                        int(k): float(v) for k, v in sparse_dict.items()
                    }
                results.append(item)

        return results
