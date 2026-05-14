from app.nodes.base import RetrievalNode
from app.graph.fusion import RetrievalState
from app.clients.embedding_client import embedding_client
from app.clients.milvus_client import milvus_client


class VectorSearchNode(RetrievalNode):
    async def execute(self, state: RetrievalState) -> RetrievalState:
        try:
            query = state["query"]
            embedding = embedding_client.embed_query(query)
            results = milvus_client.search(
                embedding["dense"], embedding["sparse"],
                top_k=20,
                output_fields=["chunk_id", "document_id", "item_name", "content_type", "chunk_text", "file_name"],
            )
            hits = []
            for hits_list in results:
                for hit in hits_list:
                    hits.append({
                        "chunk_id": str(hit.entity.get("chunk_id", "")),
                        "document_id": str(hit.entity.get("document_id", "")),
                        "item_name": hit.entity.get("item_name", ""),
                        "content_type": hit.entity.get("content_type", ""),
                        "text": hit.entity.get("chunk_text", ""),
                        "file_name": hit.entity.get("file_name", ""),
                        "score": hit.distance,
                    })
            if hits:
                state["fusion_inputs"].append(hits)
        except Exception:
            pass
        return state
