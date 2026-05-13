import pytest
from unittest.mock import MagicMock, patch


def test_ensure_buckets():
    from app.clients.minio_client import MinioClient
    with patch("app.clients.minio_client.Minio") as mock_minio:
        client = MinioClient()
        client._client = mock_minio.return_value
        mock_minio.return_value.bucket_exists.side_effect = [False, False]
        client.ensure_buckets()
        assert mock_minio.return_value.make_bucket.call_count == 2
