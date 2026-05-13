import pytest
from app.core.prompts import (
    SYSTEM_PROMPT_KNOWLEDGE_QA,
    SYSTEM_PROMPT_WEB_SEARCH,
    SYSTEM_PROMPT_HYDE_GENERATION,
)


class TestSystemPrompts:
    """Tests for the predefined system prompt templates."""

    def test_knowledge_qa_prompt_contains_placeholders(self):
        assert "{kg_context}" in SYSTEM_PROMPT_KNOWLEDGE_QA

    def test_knowledge_qa_prompt_contains_instructions(self):
        assert "educational AI assistant" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "[^1^]" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "[^2^]" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "do not contain enough information" in SYSTEM_PROMPT_KNOWLEDGE_QA

    def test_knowledge_qa_prompt_formats_correctly(self):
        result = SYSTEM_PROMPT_KNOWLEDGE_QA.format(kg_context="Math -> Algebra")
        assert "Math -> Algebra" in result
        assert "{kg_context}" not in result

    def test_web_search_prompt_contains_instructions(self):
        assert "educational AI assistant" in SYSTEM_PROMPT_WEB_SEARCH
        assert "web search results" in SYSTEM_PROMPT_WEB_SEARCH

    def test_hyde_prompt_contains_instructions(self):
        assert "educational passage" in SYSTEM_PROMPT_HYDE_GENERATION
        assert "key concepts" in SYSTEM_PROMPT_HYDE_GENERATION
