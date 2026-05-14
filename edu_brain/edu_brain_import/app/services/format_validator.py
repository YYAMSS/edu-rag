from app.core.exceptions import UnsupportedFileTypeError, FileTooLargeError, TooManyFilesError
from app.config import settings

SUPPORTED_EXTENSIONS = [
    "pdf", "doc", "docx", "ppt", "pptx", "md", "txt", "html", "htm",
    "png", "jpg", "jpeg", "gif", "bmp", "xlsx", "xls", "zip",
]

EXTENSION_TO_FILETYPE = {
    "pdf": "pdf", "doc": "word", "docx": "word",
    "ppt": "ppt", "pptx": "ppt", "md": "markdown", "txt": "markdown",
    "html": "html", "htm": "html",
    "png": "image", "jpg": "image", "jpeg": "image", "gif": "image", "bmp": "image",
    "xlsx": "excel", "xls": "excel",
    "zip": "markdown",
}


class FormatValidator:
    @staticmethod
    def is_supported(extension: str) -> bool:
        return extension.lower().lstrip(".") in SUPPORTED_EXTENSIONS

    @staticmethod
    def get_file_type(filename: str) -> str:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        return EXTENSION_TO_FILETYPE.get(ext, "markdown")

    @staticmethod
    def validate_size(file_size: int, file_name: str = "unknown"):
        if file_size > settings.MAX_FILE_SIZE:
            max_mb = settings.MAX_FILE_SIZE // (1024 * 1024)
            raise FileTooLargeError(file_name, max_mb)

    @staticmethod
    def validate_count(count: int):
        if count > settings.MAX_FILE_COUNT:
            raise TooManyFilesError(count, settings.MAX_FILE_COUNT)
