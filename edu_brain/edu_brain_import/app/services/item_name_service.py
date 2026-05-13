import httpx
from app.config import settings


class ItemNameExtractor:
    @staticmethod
    async def extract(filename: str) -> str:
        prompt = (
            f"Extract the knowledge point or topic name from this filename.\n"
            f"Filename: {filename}\n"
            f"Return ONLY the topic name, nothing else. Maximum 100 characters.\n"
            f"Topic name:"
        )
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"{settings.LLM_BASE_URL}/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                    json={
                        "model": settings.LLM_MODEL,
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 100,
                        "temperature": 0.3,
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    return data["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
