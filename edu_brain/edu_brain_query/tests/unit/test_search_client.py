import pytest
from app.clients.search_client import search_client


class TestSearchClient:
    def test_singleton_exists(self):
        assert search_client is not None

    def test_has_web_search_method(self):
        assert hasattr(search_client, "web_search")
