import httpx

from app.config import settings


class Office2MDClient:
    def __init__(self):
        self.endpoint = settings.OFFICE2MD_ENDPOINT

    async def convert(self, file_path: str, file_type: str) -> str:
        endpoint_map = {
            "word": f"{self.endpoint}/convert/docx",
            "ppt": f"{self.endpoint}/convert/pptx",
        }
        url = endpoint_map.get(file_type)
        if not url:
            raise ValueError(f"不支持的文件类型: {file_type}")

        async with httpx.AsyncClient(timeout=300) as client:
            with open(file_path, "rb") as f:
                response = await client.post(
                    url,
                    files={"file": f},
                )
                response.raise_for_status()
                return response.text


office2md_client = Office2MDClient()
