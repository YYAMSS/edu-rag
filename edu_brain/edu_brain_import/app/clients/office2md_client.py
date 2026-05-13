import httpx
from app.config import settings


class Office2MDClient:
    def __init__(self):
        self.endpoint = settings.OFFICE2MD_ENDPOINT

    async def convert(self, file_path: str, file_type: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                with open(file_path, "rb") as f:
                    response = await client.post(
                        f"{self.endpoint}/convert/office",
                        files={"file": f},
                        data={"type": file_type},
                    )
                if response.status_code == 200:
                    return response.text
                return ""
        except Exception:
            return ""


office2md_client = Office2MDClient()
