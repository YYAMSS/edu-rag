"""
LLM chat client — Anthropic Messages API (DeepSeek-compatible) via httpx.
"""

import json
from typing import AsyncIterator

import httpx

from app.config import settings


class MoonshotChatClient:
    """HTTP client for Anthropic-compatible Messages API (DeepSeek endpoint).

    Uses the /v1/messages endpoint with x-api-key auth header.
    Supports both streaming (SSE) and non-streaming generation.
    """

    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(settings.LLM_TIMEOUT),
            )
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    def _headers(self) -> dict:
        return {
            "x-api-key": settings.LLM_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    async def stream_chat(
        self,
        messages: list[dict],
        system: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Stream completion tokens via Anthropic Messages SSE API.

        Yields individual delta text strings. Stops at message_stop.
        """
        client = await self._get_client()

        payload: dict = {
            "model": model or settings.LLM_MODEL,
            "messages": self._convert_messages(messages),
            "stream": True,
            "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
        }
        if system:
            payload["system"] = system
        if temperature is not None:
            payload["temperature"] = temperature

        url = f"{settings.LLM_BASE_URL}/v1/messages"

        async with client.stream(
            "POST",
            url,
            headers=self._headers(),
            json=payload,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line:
                    continue
                # Anthropic SSE: "event: <type>\ndata: <json>"
                if line.startswith("event:"):
                    continue
                if not line.startswith("data:"):
                    continue
                data_str = line[len("data:"):].strip()
                try:
                    event = json.loads(data_str)
                except json.JSONDecodeError:
                    continue
                if event.get("type") == "content_block_delta":
                    delta = event.get("delta", {})
                    text = delta.get("text", "")
                    if text:
                        yield text
                elif event.get("type") == "message_stop":
                    return

    async def generate(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 500,
        temperature: float = 0.3,
    ) -> str:
        """Non-streaming single-response generation.

        Returns the full text response.
        """
        client = await self._get_client()

        payload: dict = {
            "model": settings.LLM_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system:
            payload["system"] = system

        url = f"{settings.LLM_BASE_URL}/v1/messages"

        response = await client.post(
            url,
            headers=self._headers(),
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
        return data["content"][0]["text"]

    @staticmethod
    def _convert_messages(messages: list[dict]) -> list[dict]:
        """Convert OpenAI-style messages (with role='system') to Anthropic format.

        System messages are stripped — callers should pass system separately.
        """
        return [m for m in messages if m.get("role") != "system"]
