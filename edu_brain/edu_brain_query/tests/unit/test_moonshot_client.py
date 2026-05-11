"""
Unit tests for MoonshotChatClient — Anthropic Messages API format (DeepSeek).
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


async def _async_iter(items):
    for item in items:
        yield item


@pytest.fixture
def mock_httpx_client():
    """Mock httpx.AsyncClient with stream() and post()."""
    client = MagicMock(name="httpx_async_client")
    # post (non-streaming) — Anthropic format
    resp = MagicMock()
    resp.json.return_value = {
        "content": [{"type": "text", "text": "Hello from DeepSeek"}]
    }
    resp.raise_for_status = MagicMock()
    client.post = AsyncMock(return_value=resp)
    # stream
    client.stream = MagicMock()
    client.aclose = AsyncMock()
    return client


@pytest.fixture
def client(mock_httpx_client):
    """MoonshotChatClient with httpx.AsyncClient patched."""
    with patch(
        "app.clients.moonshot_client.httpx.AsyncClient",
        return_value=mock_httpx_client,
    ):
        from app.clients.moonshot_client import MoonshotChatClient

        c = MoonshotChatClient()
        yield c


class TestStreamChat:
    """Tests for the stream_chat SSE generator (Anthropic format)."""

    @pytest.mark.asyncio
    async def test_stream_yields_content_tokens(self, client, mock_httpx_client):
        """Each Anthropic content_block_delta.text should be yielded."""
        sse_lines = [
            "event: message_start",
            "data: {\"type\": \"message_start\"}",
            "event: content_block_start",
            "data: {\"type\": \"content_block_start\"}",
            "event: content_block_delta",
            f"data: {json.dumps({'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'Hello'}})}",
            "event: content_block_delta",
            f"data: {json.dumps({'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': ' world'}})}",
            "event: content_block_delta",
            f"data: {json.dumps({'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': '!'}})}",
            "event: content_block_stop",
            "data: {\"type\": \"content_block_stop\"}",
            "event: message_stop",
            "data: {\"type\": \"message_stop\"}",
        ]

        stream_response = MagicMock()
        stream_response.raise_for_status = MagicMock()
        stream_response.aiter_lines = MagicMock(return_value=_async_iter(sse_lines))

        stream_ctx = MagicMock()
        stream_ctx.__aenter__ = AsyncMock(return_value=stream_response)
        stream_ctx.__aexit__ = AsyncMock(return_value=None)
        mock_httpx_client.stream.return_value = stream_ctx

        tokens = []
        async for token in client.stream_chat(
            messages=[{"role": "user", "content": "Hi"}],
            system="You are helpful.",
        ):
            tokens.append(token)

        assert tokens == ["Hello", " world", "!"]

    @pytest.mark.asyncio
    async def test_stream_stops_at_message_stop(self, client, mock_httpx_client):
        """Stream should stop when message_stop event is received."""
        sse_lines = [
            "event: content_block_delta",
            f"data: {json.dumps({'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'X'}})}",
            "event: message_stop",
            "data: {\"type\": \"message_stop\"}",
        ]

        stream_response = MagicMock()
        stream_response.raise_for_status = MagicMock()
        stream_response.aiter_lines = MagicMock(return_value=_async_iter(sse_lines))

        stream_ctx = MagicMock()
        stream_ctx.__aenter__ = AsyncMock(return_value=stream_response)
        stream_ctx.__aexit__ = AsyncMock(return_value=None)
        mock_httpx_client.stream.return_value = stream_ctx

        tokens = [t async for t in client.stream_chat([{"role": "user", "content": "Q"}])]
        assert tokens == ["X"]

    @pytest.mark.asyncio
    async def test_stream_passes_system(self, client, mock_httpx_client):
        """system prompt should be in payload."""
        sse_lines = [
            "event: message_stop",
            "data: {\"type\": \"message_stop\"}",
        ]
        stream_response = MagicMock()
        stream_response.raise_for_status = MagicMock()
        stream_response.aiter_lines = MagicMock(return_value=_async_iter(sse_lines))
        stream_ctx = MagicMock()
        stream_ctx.__aenter__ = AsyncMock(return_value=stream_response)
        stream_ctx.__aexit__ = AsyncMock(return_value=None)
        mock_httpx_client.stream.return_value = stream_ctx

        async for _ in client.stream_chat(
            [{"role": "user", "content": "Q"}],
            system="You are a helpful assistant",
        ):
            pass

        payload = mock_httpx_client.stream.call_args[1]["json"]
        assert payload["system"] == "You are a helpful assistant"

    @pytest.mark.asyncio
    async def test_stream_filters_system_messages(self, client, mock_httpx_client):
        """OpenAI-style system messages should be filtered from messages list."""
        sse_lines = [
            "event: message_stop",
            "data: {\"type\": \"message_stop\"}",
        ]
        stream_response = MagicMock()
        stream_response.raise_for_status = MagicMock()
        stream_response.aiter_lines = MagicMock(return_value=_async_iter(sse_lines))
        stream_ctx = MagicMock()
        stream_ctx.__aenter__ = AsyncMock(return_value=stream_response)
        stream_ctx.__aexit__ = AsyncMock(return_value=None)
        mock_httpx_client.stream.return_value = stream_ctx

        async for _ in client.stream_chat([
            {"role": "system", "content": "Old-style"},
            {"role": "user", "content": "Q"},
        ]):
            pass

        payload = mock_httpx_client.stream.call_args[1]["json"]
        assert len(payload["messages"]) == 1
        assert payload["messages"][0]["role"] == "user"


class TestGenerate:
    """Tests for the non-streaming generate method."""

    @pytest.mark.asyncio
    async def test_generate_returns_full_response(self, client, mock_httpx_client):
        result = await client.generate("What is AI?")
        assert result == "Hello from DeepSeek"

    @pytest.mark.asyncio
    async def test_generate_uses_anthropic_url(self, client, mock_httpx_client):
        await client.generate("Hi")
        url = mock_httpx_client.post.call_args[0][0]
        assert "/v1/messages" in url
