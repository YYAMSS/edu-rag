import httpx

from app.config import settings


class MineruClient:
    def __init__(self):
        self.endpoint = settings.MINERU_ENDPOINT

    async def convert(self, file_path: str) -> str:
        async with httpx.AsyncClient(timeout=300) as client:
            with open(file_path, "rb") as f:
                response = await client.post(
                    f"{self.endpoint}/convert/pdf",
                    files={"file": f},
                )
                response.raise_for_status()
                return response.text


mineru_client = MineruClient()
