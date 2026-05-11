from pathlib import Path

from app.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".md"}

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/markdown",
    "text/x-markdown",
}


class FormatValidator:
    @staticmethod
    def validate(file_name: str, mime_type: str | None,
                 file_size: int) -> tuple[bool, str | None]:
        ext = Path(file_name).suffix.lower()

        if ext not in ALLOWED_EXTENSIONS:
            return False, (
                f"不支持的文件格式: {ext}。"
                f"本系统仅支持 .pdf、.docx、.pptx、.md 格式。"
            )

        if file_size > settings.MAX_FILE_SIZE:
            return False, f"文件 {file_name} 大小超过限制（最大 {settings.MAX_FILE_SIZE // (1024*1024)}MB）。"

        if mime_type and mime_type not in ALLOWED_MIME_TYPES:
            return False, f"文件 MIME 类型 ({mime_type}) 与扩展名 ({ext}) 不匹配。"

        return True, None

    @staticmethod
    def validate_batch(files: list) -> tuple[bool, str | None]:
        if len(files) > settings.MAX_FILE_COUNT:
            return False, (
                f"单次上传文件数量超过限制"
                f"（最多 {settings.MAX_FILE_COUNT} 个，当前 {len(files)} 个）。"
            )
        return True, None
