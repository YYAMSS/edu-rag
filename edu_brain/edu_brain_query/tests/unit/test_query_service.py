import pytest
from unittest.mock import AsyncMock, MagicMock

from app.models.chat_history import ChatMessage
from app.services.query_service import QueryRewriter


class TestQueryRewriter:
    @pytest.fixture
    def llm_client(self):
        client = MagicMock()
        client.generate = AsyncMock(return_value="Python有哪些入门课程")
        return client

    @pytest.mark.asyncio
    async def test_rewrite_no_history(self, llm_client):
        rewriter = QueryRewriter(llm_client)
        result = await rewriter.rewrite("Python有哪些入门课程?", None)
        assert result == "Python有哪些入门课程?"

    @pytest.mark.asyncio
    async def test_rewrite_empty_history(self, llm_client):
        rewriter = QueryRewriter(llm_client)
        result = await rewriter.rewrite("Python有哪些入门课程?", [])
        assert result == "Python有哪些入门课程?"

    @pytest.mark.asyncio
    async def test_rewrite_with_history(self, llm_client):
        rewriter = QueryRewriter(llm_client)
        history = [
            ChatMessage(role="user", content="RAG是什么?"),
            ChatMessage(role="assistant", content="RAG是检索增强生成..."),
        ]
        result = await rewriter.rewrite("它是什么意思?", history)
        assert result == "Python有哪些入门课程"
        llm_client.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_rewrite_resolves_anaphora(self, llm_client):
        rewriter = QueryRewriter(llm_client)
        llm_client.generate.return_value = "RAG中的Embedding是什么意思"
        history = [
            ChatMessage(role="user", content="RAG是什么?"),
            ChatMessage(role="assistant", content="RAG是检索增强生成技术。"),
        ]
        result = await rewriter.rewrite("它是什么意思?", history)
        assert "Embedding" in result or "RAG" in result

    def test_format_history(self, llm_client):
        rewriter = QueryRewriter(llm_client)
        history = [
            ChatMessage(role="user", content="Q1"),
            ChatMessage(role="assistant", content="A1"),
        ]
        result = rewriter._format_history(history)
        assert "用户: Q1" in result
        assert "助手: A1" in result

    def test_format_history_last_5_only(self, llm_client):
        rewriter = QueryRewriter(llm_client)
        history = [ChatMessage(role="user", content=f"Q{i}") for i in range(10)]
        result = rewriter._format_history(history)
        assert "Q0" not in result
        assert "Q5" in result
