from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.mineru_client import mineru_client
from app.clients.office2md_client import office2md_client
from app.clients.minio_client import minio_client, CONVERTED_BUCKET
from app.core.exceptions import ConversionError
from app.models.document import Document, ParseStatus


class ConvertService:
    @staticmethod
    async def convert(file_type: str, raw_path: str) -> str:
        try:
            if file_type == "pdf":
                return await mineru_client.convert(raw_path)
            elif file_type in ("word", "ppt"):
                return await office2md_client.convert(raw_path, file_type)
            elif file_type == "markdown":
                return await minio_client.read_text("edu-rag-raw", raw_path)
            else:
                raise ConversionError(raw_path, f"未知文件类型: {file_type}")
        except ConversionError:
            raise
        except Exception as e:
            raise ConversionError(raw_path, str(e))

    @staticmethod
    async def convert_and_store(
        db: AsyncSession, document_id: int, file_type: str,
        raw_path: str, task_id: int,
    ) -> str:
        markdown_text = await ConvertService.convert(file_type, raw_path)

        object_path = f"{task_id}/{document_id}.md"
        await minio_client.upload_file(
            CONVERTED_BUCKET, object_path,
            markdown_text.encode("utf-8"), "text/markdown",
        )
        converted_path = f"{CONVERTED_BUCKET}/{object_path}"

        document = await db.get(Document, document_id)
        if document:
            document.converted_path = converted_path
            await db.commit()

        return markdown_text
