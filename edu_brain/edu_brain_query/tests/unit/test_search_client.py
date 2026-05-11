"""
Unit tests for SearchClient — web search result parsing and format.
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


DUCKDUCKGO_HTML = """<!DOCTYPE html>
<html>
<head><title>DuckDuckGo</title></head>
<body>
<div class="results">
  <div class="result results_links results_links_deep web-result">
    <div class="result__body">
      <a class="result__a" href="https://example.com/page1">Example Page One</a>
      <div class="result__snippet">
        <a class="result__snippet" href="https://example.com/page1">This is snippet text for <b>example</b> one.</a>
      </div>
      <a class="result__url" href="https://example.com/page1">example.com/page1</a>
    </div>
  </div>
  <div class="result results_links results_links_deep web-result">
    <div class="result__body">
      <a class="result__a" href="https://example.com/page2">Example Page Two</a>
      <div class="result__snippet">
        <a class="result__snippet" href="https://example.com/page2">Another snippet for example two.</a>
      </div>
      <a class="result__url" href="https://example.com/page2">example.com/page2</a>
    </div>
  </div>
</div>
</body>
</html>"""


@pytest.fixture
def mock_httpx_client():
    """Mock httpx.AsyncClient returning DuckDuckGo HTML."""
    client = MagicMock(name="httpx_async_client")

    response = MagicMock()
    response.text = DUCKDUCKGO_HTML
    response.raise_for_status = MagicMock()
    client.post = AsyncMock(return_value=response)

    return client


@pytest.fixture
def client(mock_httpx_client):
    """SearchClient with httpx.AsyncClient patched."""
    with patch(
        "app.clients.search_client.httpx.AsyncClient",
        return_value=mock_httpx_client,
    ):
        from app.clients.search_client import SearchClient

        c = SearchClient()
        yield c


class TestWebSearch:
    """Tests for web_search."""

    @pytest.mark.asyncio
    async def test_web_search_returns_list_of_dicts(self, client, mock_httpx_client):
        results = await client.web_search("test query")
        assert isinstance(results, list)
        for r in results:
            assert "title" in r
            assert "snippet" in r
            assert "url" in r

    @pytest.mark.asyncio
    async def test_web_search_top_n_limits_results(self, client, mock_httpx_client):
        results = await client.web_search("test query", top_n=1)
        assert len(results) <= 1

    @pytest.mark.asyncio
    async def test_web_search_result_keys_have_correct_types(self, client, mock_httpx_client):
        results = await client.web_search("test query")
        for r in results:
            assert isinstance(r["title"], str)
            assert isinstance(r["snippet"], str)
            assert isinstance(r["url"], str)
            assert len(r["title"]) > 0
            assert len(r["url"]) > 0

    @pytest.mark.asyncio
    async def test_web_search_sends_query_in_form_data(self, client, mock_httpx_client):
        await client.web_search("machine learning tutorial")
        call_args = mock_httpx_client.post.call_args
        assert call_args[1]["data"]["q"] == "machine learning tutorial"

    @pytest.mark.asyncio
    async def test_web_search_empty_html_returns_empty_list(self, client, mock_httpx_client):
        mock_httpx_client.post.return_value.text = "<html></html>"
        results = await client.web_search("nothing")
        assert results == []

    @pytest.mark.asyncio
    async def test_web_search_urls_non_empty(self, client, mock_httpx_client):
        results = await client.web_search("test")
        for r in results:
            assert len(r["url"]) > 0
            assert "." in r["url"]  # URLs should contain at least a domain


class TestParseResults:
    """Tests for the static _parse_results helper."""

    def test_parse_extracts_titles_and_snippets(self):
        from app.clients.search_client import SearchClient

        results = SearchClient._parse_results(DUCKDUCKGO_HTML, top_n=5)
        assert len(results) == 2
        assert results[0]["title"] == "Example Page One"
        assert "example" in results[0]["snippet"].lower()
        assert results[0]["url"] == "example.com/page1"

    def test_parse_respects_top_n(self):
        from app.clients.search_client import SearchClient

        results = SearchClient._parse_results(DUCKDUCKGO_HTML, top_n=1)
        assert len(results) == 1

    def test_parse_empty_html(self):
        from app.clients.search_client import SearchClient

        results = SearchClient._parse_results("<html></html>", top_n=5)
        assert results == []
