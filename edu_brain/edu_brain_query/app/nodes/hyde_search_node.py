from app.nodes.base import RetrievalNode
from app.graph.fusion import RetrievalState
from app.clients.llm_client import llm_client
from app.clients.embedding_client import embedding_client
from app.clients.milvus_client import milvus_client


class HyDESearchNode(RetrievalNode):
    async def execute(self, state: RetrievalState) -> RetrievalState:
        try:
            response = await llm_client.chat(
                messages=[{"role": "user", "content": f"Write a short educational passage that answers this question: {state['query']}"}],
                max_tokens=200,
            )
            hyde_text = response["choices"][0]["message"]["content"]
            embedding = embedding_client.embed_query(hyde_text)
            results = milvus_client.search(
                embedding["dense"], embedding["sparse"], top_k=10,
                output_fields=["chunk_id", "document_id", "item_name", "chunk_text", "file_name"],
            )
            hits = []
            for hits_list in results:
                for hit in hits_list:
                    hits.append({
                        "chunk_id": str(hit.entity.get("chunk_id", "")),
                        "text": hit.entity.get("chunk_text", ""),
                        "file_name": hit.entity.get("file_name", ""),
                        "score": hit.distance,
                    })
            state["fusion_inputs"].append(hits)
        except Exception:
            pass
        return state
