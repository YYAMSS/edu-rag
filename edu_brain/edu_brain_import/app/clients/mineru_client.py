import httpx
from app.config import settings


class MineruClient:
    def __init__(self):
        self.endpoint = settings.MINERU_ENDPOINT

    async def convert_pdf(self, file_path: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                with open(file_path, "rb") as f:
                    response = await client.post(
                        f"{self.endpoint}/convert/pdf",
                        files={"file": f},
                    )
                if response.status_code == 200:
                    return response.text
                return ""
        except Exception:
            return ""


mineru_client = MineruClient()
