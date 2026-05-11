from pymilvus import (
    connections, Collection, FieldSchema, CollectionSchema, DataType, utility,
)

from app.config import settings

COLLECTION_NAME = "edu_knowledge"


class MilvusClient:
    def __init__(self):
        connections.connect(
            alias="default",
            host=settings.MILVUS_HOST,
            port=settings.MILVUS_PORT,
        )

    def ensure_collection(self):
        if utility.has_collection(COLLECTION_NAME):
            return

        fields = [
            FieldSchema(name="id", dtype=DataType.VARCHAR, max_length=64, is_primary=True),
            FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="item_name", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="content_type", dtype=DataType.VARCHAR, max_length=32),
            FieldSchema(name="course_id", dtype=DataType.VARCHAR, max_length=32),
            FieldSchema(name="project_id", dtype=DataType.VARCHAR, max_length=32),
            FieldSchema(name="chapter_name", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="question_bank_name", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="question_type", dtype=DataType.VARCHAR, max_length=32),
            FieldSchema(name="file_name", dtype=DataType.VARCHAR, max_length=500),
            FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="dense_embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
            FieldSchema(name="sparse_embedding", dtype=DataType.SPARSE_FLOAT_VECTOR),
        ]
        schema = CollectionSchema(fields, description="教育知识库", enable_dynamic_field=True)
        Collection(COLLECTION_NAME, schema=schema)

    def create_indexes(self):
        collection = Collection(COLLECTION_NAME)

        collection.create_index(
            field_name="dense_embedding",
            index_params={
                "metric_type": "COSINE",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128},
            }
        )
        collection.create_index(
            field_name="sparse_embedding",
            index_params={
                "metric_type": "IP",
                "index_type": "SPARSE_INVERTED_INDEX",
                "params": {"drop_ratio_build": 0.2},
            }
        )
        for field in ["content_type", "course_id", "item_name"]:
            collection.create_index(field_name=field)

        collection.load()

    def insert_vectors(self, data: list[dict]):
        collection = Collection(COLLECTION_NAME)
        collection.insert(data)
        collection.flush()

    def delete_by_doc(self, doc_id: str):
        collection = Collection(COLLECTION_NAME)
        collection.delete(f'chunk_id like "{doc_id}%"')


milvus_client = MilvusClient()
