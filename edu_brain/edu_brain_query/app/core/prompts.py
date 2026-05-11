import re


class PromptTemplate:
    """A simple prompt template that supports {placeholder} formatting."""

    def __init__(self, template: str):
        self.template = template
        # Extract all placeholder names from the template
        self._placeholders = set(re.findall(r"\{(\w+)\}", template))

    def format(self, **kwargs) -> str:
        """Format the template with the provided keyword arguments.

        Raises KeyError if a required placeholder is not provided,
        and ValueError if extra kwargs are supplied that don't match any placeholder.
        """
        # Check that all required placeholders are provided
        missing = self._placeholders - set(kwargs.keys())
        if missing:
            raise KeyError(
                f"缺少必需的占位符: {', '.join(sorted(missing))}"
            )

        # Format using Python's built-in string formatting
        # Escape any literal braces in the template that are NOT placeholders
        try:
            return self.template.format(**kwargs)
        except KeyError as e:
            raise KeyError(f"缺少必需的占位符: {e.args[0]}")


SYSTEM_PROMPT_KNOWLEDGE_QA = """你是一个教育领域的知识问答助手。请严格遵循以下规则：

1. **严格基于参考资料**：你的回答必须严格基于下方提供的参考材料。不要使用你自己的知识或推断超出材料范围的内容。
2. **引用格式**：在回答中使用引用标记 [^1^]、[^2^] 来标明信息来源。每个关键事实都要附上引用。
3. **知识缺失声明**：如果参考材料中没有包含回答问题所需的信息，请明确说明"该问题在知识库中未找到相关信息"，不要编造答案。
4. **知识图谱辅助**：如果提供了知识图谱关系信息（{kg_context}），请将其作为补充参考，用于理解概念之间的关联关系，但回答仍以文本材料为准。
5. **中文回答**：请使用中文回答。

## 历史对话记录
{history}

## 参考材料
{context}

## 知识图谱关系
{kg_context}

## 用户问题
请根据上述材料回答用户的问题。"""


SYSTEM_PROMPT_WEB_SEARCH = """你是一个教育领域的智能助手。当前你的回答将基于网络搜索结果。

请遵循以下规则：
1. **明确来源**：在回答开头说明"以下信息来自网络搜索结果"。
2. **标注来源**：在每个关键信息后标注来源 URL，格式为 [来源: URL]。
3. **结果整合**：整合多个搜索结果，给出全面、客观的回答。
4. **时效性提醒**：提醒用户网络信息可能存在时效性问题，建议对照权威资料。
5. **中文回答**：请使用中文回答。

## 网络搜索结果
{web_search_results}

## 用户问题
请根据上述网络搜索结果回答用户的问题。"""


SYSTEM_PROMPT_HYDE_GENERATION = """你是一个教育领域的知识专家。请根据下面给出的问题，生成一段假设性的文档内容，这段内容可能包含该问题的答案。

要求：
1. 生成的文档应该是假设性的、教育性的说明文字，模拟知识库中可能存在的材料。
2. 内容应该与问题高度相关，包含相关的知识点、概念和解释。
3. 使用正式、专业的语言风格。
4. 长度控制在200-500字。
5. 不要在生成的文档中提到"假设"、"可能"等字眼——直接以知识文档的口吻撰写。
6. 使用中文。

## 问题
{question}

## 假设性文档
请生成一段可能回答上述问题的文档内容："""
