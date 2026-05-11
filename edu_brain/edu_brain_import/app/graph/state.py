import enum
from typing import TypedDict


class FileType(str, enum.Enum):
    PDF = "pdf"
    WORD = "word"
    PPT = "ppt"
    MARKDOWN = "markdown"


class IngestionState(TypedDict, total=False):
    # file info
    document_id: int
    file_name: str
    file_type: str
    minio_raw_path: str

    # format validation
    format_valid: bool
    format_error: str

    # format conversion
    converted_text: str
    minio_converted_path: str

    # chunking
    chunks: list[dict]
    item_name: str

    # entities
    entities: list[dict]

    # embedding
    milvus_ids: list[str]

    # error
    error: str
