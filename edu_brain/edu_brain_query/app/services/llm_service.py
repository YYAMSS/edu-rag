import json
import uuid
from app.clients.llm_client import llm_client
from app.services.retrieval_service import RetrievalService
from app.services.rerank_service import RerankService
from app.core.prompts import SYSTEM_PROMPT_KNOWLEDGE_QA

SYSTEM_PROMPT_CHITCHAT = "你是一个教育知识库助手。请用中文简洁友好地回答用户问题。"


class LLMService:
    def __init__(self):
        self.retrieval_service = RetrievalService()
        self.rerank_service = RerankService()

    async def build_context(self, query: str, mode: str, filters: dict | None = None) -> tuple[str, list[dict]]:
        try:
            state = await self.retrieval_service.retrieve(query, mode, filters)
            fused = state.get("fused_results", [])
            reranked = self.rerank_service.rerank(query, fused)
            context_parts = []
            citations = []
            for i, doc in enumerate(reranked):
                ref_num = i + 1
                context_parts.append(f"[^{ref_num}^] {doc.get('text', '')}")
                citations.append({
                    "chunk_id": doc.get("chunk_id", ""),
                    "file_name": doc.get("file_name", ""),
                    "course_name": doc.get("item_name", ""),
                })
            context = "\n\n".join(context_parts)
            return context, citations
        except Exception:
            return "", []

    async def stream_to_sse(self, request):
        query = request.query
        mode = request.mode
        filters = request.filters.model_dump() if request.filters else None
        session_id = request.session_id or str(uuid.uuid4())

        yield f"event: start\ndata: {json.dumps({'session_id': session_id, 'status': 'started'})}\n\n"

        context, citations = await self.build_context(query, mode, filters)

        if context:
            yield f"event: retrieval\ndata: {json.dumps({'sources': citations, 'source_type': 'hybrid'})}\n\n"
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT_KNOWLEDGE_QA.format(kg_context="")},
                {"role": "user", "content": f"References:\n{context}\n\nQuestion: {query}"},
            ]
        else:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT_CHITCHAT},
                {"role": "user", "content": query},
            ]

        full_content = ""
        async for chunk in llm_client.stream_chat(messages):
            full_content += chunk
            yield f"event: delta\ndata: {json.dumps({'content': chunk, 'finish_reason': None})}\n\n"

        yield f"event: done\ndata: {json.dumps({'content': full_content, 'finish_reason': 'stop', 'citations': citations})}\n\n"
