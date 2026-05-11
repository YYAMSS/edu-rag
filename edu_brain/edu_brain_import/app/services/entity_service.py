import json
import uuid

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.neo4j_client import neo4j_client
from app.config import settings
from app.core.exceptions import EntityExtractionError

EXTRACTION_PROMPT = """你是一个知识图谱构建助手。请从以下文本中抽取实体及其关系。

要求：
1. 仅抽取文本中明确提到的实体，禁止臆造任何文本中不存在的实体或关系
2. 仅抽取实体之间存在的关系（如果文本中确实存在关系）
3. 关系方向要符合逻辑
4. 如果文本中没有明确的实体或关系，返回空的 entities 和 relations

所属知识点：{item_name}
文本内容：
{chunk_text}

请严格以 JSON 格式返回，不要包含任何其他内容：
{{
  "entities": [
    {{"name": "实体名", "type": "concept/term/definition/theorem/formula/person/event"}}
  ],
  "relations": [
    {{"from": "实体A", "to": "实体B", "type": "包含/推导/前提条件/应用/对比/属于", "description": "关系简述"}}
  ]
}}"""


class EntityExtractor:
    @staticmethod
    async def extract_from_chunk(
        chunk_text: str, item_name: str,
        chunk_id: str, doc_id: str,
    ) -> dict:
        prompt = EXTRACTION_PROMPT.format(
            item_name=item_name, chunk_text=chunk_text
        )
        try:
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
                            {"role": "system", "content": "你是一个知识图谱构建助手，只返回 JSON。"},
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.1,
                        "max_tokens": 2000,
                    },
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"].strip()

                # Extract JSON from possible markdown code block
                if "```" in content:
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                    content = content.strip()

                return json.loads(content)
        except Exception as e:
            raise EntityExtractionError(f"实体抽取失败: {str(e)}")

    @staticmethod
    async def extract_and_store(
        db: AsyncSession, document_id: int, chunks: list[dict],
    ):
        doc_id = str(document_id)
        for chunk in chunks:
            chunk_id = str(chunk["id"])
            item_name = chunk["item_name"]
            chunk_text = chunk["chunk_text"]

            try:
                result = await EntityExtractor.extract_from_chunk(
                    chunk_text, item_name, chunk_id, doc_id
                )
            except EntityExtractionError:
                continue

            entities = result.get("entities", [])
            relations = result.get("relations", [])

            if not entities:
                continue

            for ent in entities:
                await neo4j_client.upsert_entity(
                    entity_id=str(uuid.uuid4()),
                    name=ent["name"],
                    etype=ent.get("type", "concept"),
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    item_name=item_name,
                )

            for rel in relations:
                await neo4j_client.create_relation(
                    from_name=rel["from"],
                    to_name=rel["to"],
                    rel_type=rel.get("type", "关联"),
                    description=rel.get("description", ""),
                )
