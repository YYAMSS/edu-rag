"""
Web‑search client — MCP‑style external search integration via httpx.
"""

import json
import re
from html import unescape
from urllib.parse import quote_plus

import httpx

from app.config import settings


class SearchClient:
    """Lightweight web‑search client that scrapes search results.

    Uses DuckDuckGo's HTML (non‑JS) page as the default backend.
    The results are returned as title / snippet / url dicts suitable
    for downstream RAG consumption.
    """

    SEARCH_URL = "https://html.duckduckgo.com/html/"

    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/125.0.0.0 Safari/537.36"
                    )
                },
                timeout=httpx.Timeout(30.0),
            )
        return self._client

    async def web_search(self, query: str, top_n: int = 3) -> list[dict]:
        """Perform a web search and return the top‑*n* results.

        Returns:
            list[dict]: Each dict has keys ``title``, ``snippet``, and ``url``.
        """
        client = await self._get_client()

        response = await client.post(
            self.SEARCH_URL,
            data={"q": query},
        )
        response.raise_for_status()
        html = response.text

        return self._parse_results(html, top_n)

    @staticmethod
    def _parse_results(html: str, top_n: int) -> list[dict]:
        """Extract title / snippet / url from DuckDuckGo's HTML response."""
        results: list[dict] = []

        # Each result sits inside a <a class="result-snippet"> ... </a> block.
        # We use a simple regex‑based extraction.
        result_blocks = re.findall(
            r'<div class="result__body[^"]*">(.*?)</div>\s*<a class="result__snippet',
            html,
            re.DOTALL,
        )

        # Simpler: look for patterns of title + snippet + url
        titles = re.findall(
            r'<a[^>]*class="result__a"[^>]*>(.*?)</a>',
            html,
            re.DOTALL,
        )
        snippets = re.findall(
            r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
            html,
            re.DOTALL,
        )
        urls = re.findall(
            r'<a[^>]*class="result__url"[^>]*>(.*?)</a>',
            html,
            re.DOTALL,
        )

        for i in range(min(len(titles), len(snippets), len(urls), top_n)):
            title = unescape(re.sub(r"<[^>]+>", "", titles[i]).strip())
            snippet = unescape(re.sub(r"<[^>]+>", "", snippets[i]).strip())
            url = unescape(urls[i].strip())
            if title and url:
                results.append(
                    {
                        "title": title,
                        "snippet": snippet,
                        "url": url,
                    }
                )

        # Fallback: if DuckDuckGo regex didn't catch results, try a broader parse
        if not results:
            link_pattern = re.findall(
                r'<a[^>]*class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
                html,
                re.DOTALL,
            )
            snippet_pattern = re.findall(
                r'<a[^>]*class="result__snippet"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
                html,
                re.DOTALL,
            )
            for i in range(min(len(link_pattern), top_n)):
                href, title_text = link_pattern[i]
                title = unescape(re.sub(r"<[^>]+>", "", title_text).strip())
                snippet_text = ""
                if i < len(snippet_pattern):
                    _, raw = snippet_pattern[i]
                    snippet_text = unescape(re.sub(r"<[^>]+>", "", raw).strip())
                results.append(
                    {
                        "title": title,
                        "snippet": snippet_text,
                        "url": unescape(href.strip()),
                    }
                )

        return results[:top_n]
