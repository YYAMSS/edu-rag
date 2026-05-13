import pytest
from unittest.mock import MagicMock, patch


class TestRerankService:
    @pytest.fixture
    def rerank_service(self):
        with patch("app.clients.embedding_client.EmbeddingClient") as mock_emb_cls:
            mock_instance = MagicMock()
            mock_instance.rerank = MagicMock(return_value=[0.9, 0.5, 0.7])
            mock_emb_cls.return_value = mock_instance

            # Also patch the module-level singleton
            import app.services.rerank_service as mod
            original = getattr(mod, "embedding_client", None)
            fake_emb = MagicMock()
            fake_emb.rerank = MagicMock(return_value=[0.9, 0.5, 0.7])
            mod.embedding_client = fake_emb

            from app.services.rerank_service import RerankService
            svc = RerankService()
            yield svc, fake_emb

            if original is not None:
                mod.embedding_client = original

    def test_rerank_returns_top_k(self, rerank_service):
        svc, mock_emb = rerank_service
        passages = [
            {"chunk_id": "1", "text": "text A"},
            {"chunk_id": "2", "text": "text B"},
            {"chunk_id": "3", "text": "text C"},
        ]
        results = svc.rerank("query", passages, top_k=2, threshold=0.0)
        assert len(results) == 2

    def test_rerank_returns_sorted_by_score(self, rerank_service):
        svc, mock_emb = rerank_service
        mock_emb.rerank.return_value = [0.9, 0.5, 0.7]
        passages = [
            {"chunk_id": "1", "text": "text A"},
            {"chunk_id": "2", "text": "text B"},
            {"chunk_id": "3", "text": "text C"},
        ]
        results = svc.rerank("query", passages, top_k=3, threshold=0.0)
        assert results[0]["rerank_score"] >= results[1]["rerank_score"] >= results[2]["rerank_score"]

    def test_rerank_empty_passages(self, rerank_service):
        svc, mock_emb = rerank_service
        results = svc.rerank("query", [])
        assert results == []

    def test_rerank_threshold_filter(self, rerank_service):
        svc, mock_emb = rerank_service
        mock_emb.rerank.return_value = [0.9, 0.5, 0.3]
        passages = [
            {"chunk_id": "1", "text": "text A"},
            {"chunk_id": "2", "text": "text B"},
            {"chunk_id": "3", "text": "text C"},
        ]
        results = svc.rerank("query", passages, top_k=5, threshold=0.6)
        assert len(results) == 1
        assert results[0]["rerank_score"] == 0.9

    def test_rerank_adds_rerank_score(self, rerank_service):
        svc, mock_emb = rerank_service
        mock_emb.rerank.return_value = [0.88]
        passages = [{"chunk_id": "1", "text": "text X"}]
        results = svc.rerank("query", passages, threshold=0.0)
        assert "rerank_score" in results[0]
        assert results[0]["rerank_score"] == 0.88
