from app.models.chat_history import ChatMessage


class QueryRewriter:
    """Rewrite user queries using conversation history to resolve references and ellipsis."""

    REWRITE_PROMPT = """根据以下历史对话，将用户的最新问题改写为一个独立的、完整的查询。

历史对话：
{context}

用户最新问题：{query}

独立查询："""

    def __init__(self, llm_client=None):
        self._llm_client = llm_client

    def _format_history(self, history: list[ChatMessage]) -> str:
        lines = []
        for msg in history[-5:]:
            role = "用户" if msg.role == "user" else "助手"
            lines.append(f"{role}: {msg.content}")
        return "\n".join(lines)

    async def rewrite(self, query: str, history: list[ChatMessage] | None = None) -> str:
        """Rewrite query to be standalone, resolving anaphora and ellipsis."""
        if not history:
            return query

        context = self._format_history(history)
        prompt = self.REWRITE_PROMPT.format(context=context, query=query)

        if self._llm_client:
            rewritten = await self._llm_client.generate(prompt, max_tokens=200, temperature=0.1)
            return rewritten.strip()
        return query
