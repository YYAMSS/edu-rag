import pytest
from unittest.mock import MagicMock, patch

import numpy as np


class TestRerankService:
    @pytest.fixture
    def rerank_service(self):
        with patch("transformers.AutoTokenizer") as mock_tok_cls, \
             patch("transformers.AutoModelForSequenceClassification") as mock_model_cls:

            mock_tok = MagicMock()
            mock_tok_cls.from_pretrained.return_value = mock_tok
            mock_model = MagicMock()
            mock_model_cls.from_pretrained.return_value = mock_model
            mock_model.eval = MagicMock()

            from app.services.rerank_service import RerankService
            svc = RerankService()

            # Pre-populate the model
            svc._tokenizer = mock_tok
            svc._model = mock_model

            # Setup model to return scores matching input length
            def _squeeze_fn(dim=None):
                # Return scores matching the number of tokenized inputs
                return np.array([0.9, 0.5, 0.7])
            logits = MagicMock()
            logits.squeeze = MagicMock(side_effect=_squeeze_fn)
            mock_model.return_value = MagicMock(logits=logits)

            return svc

    def test_rerank_returns_top_k(self, rerank_service):
        candidates = ["text A", "text B", "text C"]
        results = rerank_service.rerank("query", candidates, top_k=2)
        assert len(results) == 2

    def test_rerank_returns_sorted_by_score(self, rerank_service):
        candidates = ["text A", "text B", "text C"]
        results = rerank_service.rerank("query", candidates, top_k=3)
        assert results[0].score >= results[1].score >= results[2].score

    def test_rerank_empty_candidates(self, rerank_service):
        results = rerank_service.rerank("query", [])
        assert results == []

    def test_rerank_preserves_text(self, rerank_service):
        candidates = ["text X"]
        results = rerank_service.rerank("query", candidates)
        assert results[0].text == "text X"

    def test_rerank_top_k_larger_than_candidates(self, rerank_service):
        candidates = ["a", "b", "c"]  # 3 candidates to match mock's 3 scores
        results = rerank_service.rerank("query", candidates, top_k=10)
        assert len(results) == 3
