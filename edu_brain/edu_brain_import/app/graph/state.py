from typing import TypedDict


class IngestionState(TypedDict):
    document_id: int
    format_valid: bool
    format_error: str
    file_name: str
    file_type: str
    minio_raw_path: str
    converted_text: str
    minio_converted_path: str
    item_name: str
    chunks: list[dict]
    entities: list[dict]
    error: str
