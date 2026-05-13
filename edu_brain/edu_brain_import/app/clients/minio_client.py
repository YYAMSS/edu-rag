from minio import Minio
from app.config import settings


class MinioClient:
    def __init__(self):
        self.endpoint = settings.MINIO_ENDPOINT
        self.access_key = settings.MINIO_ACCESS_KEY
        self.secret_key = settings.MINIO_SECRET_KEY
        self._client: Minio | None = None

    @property
    def client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=False,
            )
        return self._client

    def ensure_buckets(self):
        for bucket in [settings.MINIO_BUCKET_RAW, settings.MINIO_BUCKET_CONVERTED]:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)

    def upload_file(self, bucket: str, object_name: str, file_path: str, content_type: str) -> str:
        self.client.fput_object(bucket, object_name, file_path, content_type)
        return f"{bucket}/{object_name}"

    def download_file(self, bucket: str, object_name: str, local_path: str) -> str:
        self.client.fget_object(bucket, object_name, local_path)
        return local_path

    def get_presigned_url(self, bucket: str, object_name: str, expires: int = 3600) -> str:
        return self.client.presigned_get_object(bucket, object_name, expires=expires)


minio_client = MinioClient()
