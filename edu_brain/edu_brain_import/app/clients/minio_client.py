from io import BytesIO

from minio import Minio
from minio.lifecycleconfig import LifecycleConfig, Rule, Expiration

from app.config import settings

RAW_BUCKET = "edu-rag-raw"
CONVERTED_BUCKET = "edu-rag-converted"
PARSED_BUCKET = "edu-rag-parsed"


class MinioClient:
    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=False,
        )

    def ensure_buckets(self):
        for bucket in [RAW_BUCKET, CONVERTED_BUCKET, PARSED_BUCKET]:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)

        config = LifecycleConfig([
            Rule(
                rule_id="expire-30d",
                status="Enabled",
                expiration=Expiration(days=30),
            )
        ])
        self.client.set_bucket_lifecycle(PARSED_BUCKET, config)

    async def upload_file(self, bucket: str, object_path: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        self.client.put_object(
            bucket, object_path,
            BytesIO(data), len(data),
            content_type=content_type,
        )
        return f"{bucket}/{object_path}"

    async def download_file(self, bucket: str, object_path: str, local_path: str):
        self.client.fget_object(bucket, object_path, local_path)
        return local_path

    async def read_text(self, bucket: str, object_path: str) -> str:
        response = self.client.get_object(bucket, object_path)
        return response.read().decode("utf-8")

    async def delete_file(self, bucket: str, object_path: str):
        self.client.remove_object(bucket, object_path)


minio_client = MinioClient()
