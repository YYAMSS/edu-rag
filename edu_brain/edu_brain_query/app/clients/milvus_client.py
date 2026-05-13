from pymilvus import connections, Collection, utility
from app.config import settings


class MilvusClient:
    def __init__(self):
        self.host = settings.MILVUS_HOST
        self.port = settings.MILVUS_PORT
        self.collection_name = "edu_rag_chunks"

    def _connect(self):
        try:
            connections.connect("default", host=self.host, port=self.port)
        except Exception:
            pass

    def search(self, dense_vector, sparse_vector, top_k=20, expr=None, output_fields=None):
        self._connect()
        col = Collection(self.collection_name)
        col.load()
        if output_fields is None:
            output_fields = ["chunk_id", "document_id", "item_name", "content_type", "chunk_text", "file_name"]
        results = col.hybrid_search(
            reqs=[
                {"vector": dense_vector, "anns_field": "dense_vector", "params": {"nprobe": 16}, "limit": top_k},
                {"vector": sparse_vector, "anns_field": "sparse_vector", "params": {"drop_ratio_search": 0.2}, "limit": top_k},
            ],
            rerank={"strategy": "rrf", "params": {"k": settings.RRF_K}},
            expr=expr,
            output_fields=output_fields,
            limit=top_k,
        )
        return results


milvus_client = MilvusClient()
