class BaseAppException(Exception):
    status_code: int = 500
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None):
        if detail:
            self.detail = detail
        super().__init__(self.detail)


class UnsupportedFileTypeError(BaseAppException):
    status_code = 415

    def __init__(self, file_name: str, ext: str):
        self.file_name = file_name
        detail = (
            f"不支持的文件格式: {ext}。"
            f"本系统仅支持 .pdf、.docx、.pptx、.md 格式。"
        )
        super().__init__(detail)


class FileTooLargeError(BaseAppException):
    status_code = 413

    def __init__(self, file_name: str, max_mb: int = 50):
        detail = f"文件 {file_name} 大小超过限制（最大 {max_mb}MB）。"
        super().__init__(detail)


class TooManyFilesError(BaseAppException):
    status_code = 400

    def __init__(self, count: int, max_count: int = 20):
        detail = f"单次上传文件数量超过限制（最多 {max_count} 个，当前 {count} 个）。"
        super().__init__(detail)


class DocumentNotFoundError(BaseAppException):
    status_code = 404

    def __init__(self, document_id: int):
        detail = f"文档不存在: id={document_id}"
        super().__init__(detail)


class TaskNotFoundError(BaseAppException):
    status_code = 404

    def __init__(self, task_id: int):
        detail = f"任务不存在: id={task_id}"
        super().__init__(detail)


class ConversionError(BaseAppException):
    status_code = 500

    def __init__(self, file_name: str, reason: str = ""):
        detail = f"文件转换失败: {file_name}"
        if reason:
            detail += f" - {reason}"
        super().__init__(detail)


class EmbeddingError(BaseAppException):
    status_code = 500

    def __init__(self, detail: str = "向量嵌入失败"):
        super().__init__(detail)


class EntityExtractionError(BaseAppException):
    status_code = 500

    def __init__(self, detail: str = "实体抽取失败"):
        super().__init__(detail)
