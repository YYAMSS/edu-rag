import json
import httpx

from app.config import settings


ITEM_NAME_PROMPT = """你是一个教育领域的知识提取助手。
请根据以下文档的文件名，提取该文档所讲述的核心知识点/主题名称。

要求：
1. 返回的知识点名称应简洁明了，不超过50个字
2. 去掉文件后缀名和无关的编号前缀
3. 只返回知识点名称本身，不要包含任何解释、标点符号或多余的修饰

文件名：{file_name}

请直接返回知识点名称（不含引号或其他标记）："""


class ItemNameExtractor:
    @staticmethod
    async def extract(file_name: str) -> str:
        prompt = ITEM_NAME_PROMPT.format(file_name=file_name)

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{settings.LLM_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.LLM_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": "你是一个教育领域的知识提取助手。"},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.1,
                    "max_tokens": 100,
                },
            )
            response.raise_for_status()
            data = response.json()
            item_name = data["choices"][0]["message"]["content"].strip().strip('"').strip("'")
            return item_name[:255]
