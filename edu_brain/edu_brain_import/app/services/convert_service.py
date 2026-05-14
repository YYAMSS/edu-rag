import os as _os
import re as _re
import shutil as _shutil
import zipfile as _zipfile
import mimetypes as _mimetypes

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document, ParseStatus, FileType
from app.clients.minio_client import minio_client
from app.clients.mineru_client import mineru_client
from app.clients.office2md_client import office2md_client
from app.config import settings

_IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg'}


class ConvertService:
    @staticmethod
    async def _handle_zip(
        document_id: int,
        task_id: int,
        bucket: str,
        object_name: str,
    ) -> str:
        """Extract zip, find .md, upload images to MinIO, rewrite paths."""
        zip_path = f"/tmp/edu_rag_zip_{document_id}.zip"
        extract_dir = f"/tmp/edu_rag_extract_{document_id}"

        minio_client.download_file(bucket, object_name, zip_path)

        _os.makedirs(extract_dir, exist_ok=True)
        with _zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(extract_dir)

        # Find .md files and image files
        md_files: list[tuple[str, str]] = []  # (full_path, relative_path)
        image_files: list[tuple[str, str]] = []
        for root, _dirs, files in _os.walk(extract_dir):
            for f in files:
                full = _os.path.join(root, f)
                rel = _os.path.relpath(full, extract_dir)
                if f.lower().endswith('.md'):
                    md_files.append((full, rel))
                elif _os.path.splitext(f)[1].lower() in _IMAGE_EXTS:
                    image_files.append((full, rel))

        if not md_files:
            _shutil.rmtree(extract_dir, ignore_errors=True)
            if _os.path.exists(zip_path):
                _os.unlink(zip_path)
            return ""

        # Use the first .md file (or the one closest to root)
        md_files.sort(key=lambda x: x[1].count('/'))
        md_path, _md_rel = md_files[0]

        # Upload images to MinIO raw bucket under {task_id}/images/{document_id}/
        # Then generate presigned URLs and rewrite markdown references
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()

        image_url_map: dict[str, str] = {}
        for img_full, img_rel in image_files:
            img_name = _os.path.basename(img_rel)
            img_object = f"{task_id}/images/{document_id}/{img_name}"
            mime_type = _mimetypes.guess_type(img_name)[0] or "application/octet-stream"
            minio_client.upload_file(
                settings.MINIO_BUCKET_RAW, img_object, img_full, mime_type,
            )
            # Use internal MinIO URL (accessible within docker network and via proxy)
            url = f"/api/v1/files/{settings.MINIO_BUCKET_RAW}/{img_object}"
            # Map both the relative path and just the filename
            image_url_map[img_rel] = url
            image_url_map[img_name] = url

        # Rewrite markdown image references
        # Pattern: ![alt](images/xxx.jpg) or ![alt](xxx.jpg)
        def _replace_ref(match: _re.Match) -> str:
            alt = match.group(1)
            src = match.group(2)
            if src in image_url_map:
                return f'![{alt}]({image_url_map[src]})'
            # Try matching just the filename
            basename = _os.path.basename(src)
            if basename in image_url_map:
                return f'![{alt}]({image_url_map[basename]})'
            return match.group(0)

        content = _re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', _replace_ref, content)

        # Cleanup
        _shutil.rmtree(extract_dir, ignore_errors=True)
        if _os.path.exists(zip_path):
            _os.unlink(zip_path)

        return content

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

        # Handle .zip files: extract, upload images, rewrite paths
        if document.file_name and document.file_name.lower().endswith('.zip'):
            converted_text = await ConvertService._handle_zip(
                document_id, task_id, bucket, object_name,
            )
        else:
            local_path = f"/tmp/edu_rag_import_{document_id}"
            minio_client.download_file(bucket, object_name, local_path)
            converted_text = ""
            try:
                if file_type == FileType.pdf.value:
                    converted_text = await mineru_client.convert_pdf(local_path)
                elif file_type in (FileType.word.value, FileType.ppt.value, FileType.excel.value):
                    # Pass the original file extension so Office2MD can recognize the format
                    ext = document.file_name.rsplit(".", 1)[-1].lower() if "." in document.file_name else file_type
                    converted_text = await office2md_client.convert(local_path, ext)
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

            if _os.path.exists(local_path):
                _os.unlink(local_path)

        # Store converted markdown to MinIO (shared by both zip and non-zip paths)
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

        if _os.path.exists(converted_local):
            _os.unlink(converted_local)

        return converted_text
