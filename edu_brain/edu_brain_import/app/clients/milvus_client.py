from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility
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
            pass  # Already connected

    def ensure_collection(self):
        self._connect()
        if not utility.has_collection(self.collection_name):
            fields = [
                FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=128),
                FieldSchema(name="chunk_id", dtype=DataType.INT64),
                FieldSchema(name="document_id", dtype=DataType.INT64),
                FieldSchema(name="item_name", dtype=DataType.VARCHAR, max_length=255),
                FieldSchema(name="content_type", dtype=DataType.VARCHAR, max_length=32),
                FieldSchema(name="course_id", dtype=DataType.VARCHAR, max_length=64),
                FieldSchema(name="dense_vector", dtype=DataType.FLOAT_VECTOR, dim=1024),
                FieldSchema(name="sparse_vector", dtype=DataType.SPARSE_FLOAT_VECTOR),
                FieldSchema(name="chunk_text", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="file_name", dtype=DataType.VARCHAR, max_length=500),
            ]
            schema = CollectionSchema(fields, description="EduRAG chunks")
            Collection(self.collection_name, schema)

    def create_indexes(self):
        self._connect()
        col = Collection(self.collection_name)
        dense_index = {"index_type": "IVF_FLAT", "metric_type": "IP", "params": {"nlist": 128}}
        try:
            col.create_index("dense_vector", dense_index)
        except Exception:
            pass
        sparse_index = {"index_type": "SPARSE_INVERTED_INDEX", "metric_type": "IP"}
        try:
            col.create_index("sparse_vector", sparse_index)
        except Exception:
            pass

    def insert(self, data: list[dict]) -> list[str]:
        self._connect()
        col = Collection(self.collection_name)
        result = col.insert(data)
        col.flush()
        return result.primary_keys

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
            rerank={"strategy": "rrf", "params": {"k": 60}},
            expr=expr,
            output_fields=output_fields,
            limit=top_k,
        )
        return results


milvus_client = MilvusClient()
