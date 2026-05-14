import os as _os

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document, ParseStatus, FileType
from app.clients.minio_client import minio_client
from app.clients.mineru_client import mineru_client
from app.clients.office2md_client import office2md_client
from app.config import settings


class ConvertService:
    @staticmethod
    async def convert_and_store(
        db: AsyncSession,
        document_id: int,
        file_type: str,
        minio_raw_path: str,
        task_id: int,
    ) -> str:
        document = await db.get(Document, document_id)
        if not document:
            return ""

        bucket, object_name = minio_raw_path.split("/", 1)
        local_path = f"/tmp/edu_rag_import_{document_id}"
        minio_client.download_file(bucket, object_name, local_path)

        converted_text = ""
        try:
            if file_type == FileType.pdf.value:
                converted_text = await mineru_client.convert_pdf(local_path)
            elif file_type in (FileType.word.value, FileType.ppt.value, FileType.excel.value):
                converted_text = await office2md_client.convert(local_path, file_type)
            elif file_type == FileType.markdown.value:
                with open(local_path, "r", encoding="utf-8") as f:
                    converted_text = f.read()
            elif file_type == FileType.html.value:
                with open(local_path, "r", encoding="utf-8") as f:
                    converted_text = f.read()
            elif file_type == FileType.image.value:
                converted_text = f"[Image: {document.file_name}]"
            else:
                with open(local_path, "r", encoding="utf-8", errors="ignore") as f:
                    converted_text = f.read()
        except Exception:
            if _os.path.exists(local_path):
                try:
                    with open(local_path, "r", encoding="utf-8", errors="ignore") as f:
                        converted_text = f.read()
                except Exception:
                    converted_text = ""

        converted_object_name = f"{task_id}/{document_id}.md"
        converted_local = f"/tmp/edu_rag_converted_{document_id}.md"
        with open(converted_local, "w", encoding="utf-8") as f:
            f.write(converted_text)
        minio_client.upload_file(
            settings.MINIO_BUCKET_CONVERTED,
            converted_object_name,
            converted_local,
            "text/markdown",
        )
        document.converted_path = f"{settings.MINIO_BUCKET_CONVERTED}/{converted_object_name}"
        document.parse_status = ParseStatus.converted
        await db.commit()

        for path in [local_path, converted_local]:
            if _os.path.exists(path):
                _os.unlink(path)

        return converted_text
