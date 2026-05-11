from datetime import datetime
from uuid import uuid4

from app.config import settings
from app.core.prompts import (
    SYSTEM_PROMPT_KNOWLEDGE_QA,
    SYSTEM_PROMPT_WEB_SEARCH,
    PromptTemplate,
)
from app.models.chat_history import ChatHistory


class LLMService:
    """Central orchestrator: RAG retrieval → Prompt assembly → LLM streaming → SSE push."""

    def __init__(self):
        pass

    def _sse_event(self, event: str, data: dict) -> str:
        import json
        return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"

    async def stream_to_sse(self, request):
        """Execute full RAG pipeline and yield SSE events.

        Flow:
        1. Send 'start' event
        2. Rewrite query → multi-path retrieve → RRF → Rerank
        3. Send 'retrieval' event with sources
        4. Stream LLM tokens as 'delta' events
        5. Send 'done' event with citations
        6. Save history to MongoDB
        On error: send 'error' event
        """
        session_id = request.session_id or str(uuid4())

        try:
            # 1. Start event
            yield self._sse_event("start", {"session_id": session_id, "status": "retrieving"})

            # 2. Query rewriting
            from app.services.query_service import QueryRewriter
            from app.services.history_service import HistoryService

            history_service = HistoryService()
            history_data = await history_service.get_session_detail(session_id)
            chat_history = None
            if history_data:
                chat_history = ChatHistory.from_dict(history_data)

            rewriter = QueryRewriter()
            rewritten_query = await rewriter.rewrite(
                request.query,
                chat_history.messages if chat_history else None,
            )

            # 3. Multi-path retrieval → RRF → Rerank
            from app.services.retrieval_service import RetrievalService

            retrieval_service = RetrievalService()
            sources = await retrieval_service.retrieve(
                rewritten_query,
                request.mode,
                request.filters.model_dump() if request.filters else {},
            )

            source_type = "system_knowledge"
            kg_context = ""

            if not sources:
                # Fallback to web search
                from app.services.web_search_service import WebSearchService

                web_service = WebSearchService()
                web_results = await web_service.search(
                    rewritten_query,
                    request.filters.item_names if request.filters else None,
                )
                source_type = "web_search"
                source_items = [
                    {
                        "chunk_id": f"web_{i}",
                        "file_name": r.url,
                        "course_name": "网络搜索",
                        "chapter_name": "",
                        "text": r.snippet,
                        "score": 1.0 - i * 0.1,
                    }
                    for i, r in enumerate(web_results)
                ]
                yield self._sse_event("retrieval", {"sources": source_items, "source_type": source_type})
                prompt_template = PromptTemplate(SYSTEM_PROMPT_WEB_SEARCH)
                prompt = prompt_template.format(web_search_results=str(web_results))
            else:
                # System knowledge sources
                source_items = [
                    {
                        "chunk_id": getattr(r, "chunk_id", str(r.index)),
                        "file_name": getattr(r, "item_name", ""),
                        "course_name": getattr(r, "item_name", ""),
                        "chapter_name": "",
                        "text": getattr(r, "text", r.content if hasattr(r, "content") else str(r)),
                        "score": getattr(r, "score", 0.0),
                    }
                    for r in sources
                ]
                yield self._sse_event("retrieval", {"sources": source_items, "source_type": source_type})
                context_text = "\n\n---\n\n".join(
                    [f"[^{i+1}^] {s['text']}" for i, s in enumerate(source_items)]
                )
                prompt_template = PromptTemplate(SYSTEM_PROMPT_KNOWLEDGE_QA)
                prompt = prompt_template.format(
                    context=context_text,
                    kg_context=kg_context,
                    history=self._format_history(chat_history),
                )

            # 4. LLM streaming
            from app.clients.moonshot_client import MoonshotChatClient

            llm_client = MoonshotChatClient()
            messages = [
                {"role": "user", "content": request.query},
            ]
            full_response = ""
            async for token in llm_client.stream_chat(messages, system=prompt):
                full_response += token
                yield self._sse_event("delta", {"content": token, "finish_reason": None})

            # 5. Done
            citations = [
                {"chunk_id": s["chunk_id"], "file_name": s.get("file_name", ""), "course_name": s.get("course_name", "")}
                for s in (source_items if sources else [])
            ]
            yield self._sse_event("done", {"content": "", "finish_reason": "stop", "citations": citations})

            # 6. Save history
            await history_service.save(
                session_id=session_id,
                user_id=0,  # From auth context
                query=request.query,
                response=full_response,
                citations=[],
            )

        except Exception as e:
            yield self._sse_event("error", {"message": str(e)})

    def _format_history(self, chat_history: ChatHistory | None) -> str:
        if not chat_history or not chat_history.messages:
            return "（无历史对话）"
        lines = []
        for msg in chat_history.messages[-5:]:
            role = "用户" if msg.role == "user" else "助手"
            lines.append(f"{role}: {msg.content}")
        return "\n".join(lines)
