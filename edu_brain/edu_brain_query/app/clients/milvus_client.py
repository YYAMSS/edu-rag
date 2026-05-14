from pymilvus import connections, Collection, AnnSearchRequest, RRFRanker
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

        # pymilvus 2.6 AnnSearchRequest: dense needs list[list[float]], sparse needs list[dict]
        dense_data = [dense_vector]

        reqs = [
            AnnSearchRequest(
                data=dense_data,
                anns_field="dense_vector",
                param={"nprobe": 16},
                limit=top_k,
            ),
        ]
        if sparse_vector:
            reqs.append(AnnSearchRequest(
                data=[sparse_vector],
                anns_field="sparse_vector",
                param={"drop_ratio_search": 0.2},
                limit=top_k,
            ))

        rerank = RRFRanker(k=settings.RRF_K)
        return col.hybrid_search(
            reqs=reqs,
            rerank=rerank,
            output_fields=output_fields,
            limit=top_k,
        )


milvus_client = MilvusClient()
