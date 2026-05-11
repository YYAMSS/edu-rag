import pytest
import re

from app.core.prompts import (
    PromptTemplate,
    SYSTEM_PROMPT_KNOWLEDGE_QA,
    SYSTEM_PROMPT_WEB_SEARCH,
    SYSTEM_PROMPT_HYDE_GENERATION,
)


class TestPromptTemplate:
    """Tests for PromptTemplate class."""

    def test_format_single_placeholder(self):
        """Test format replaces a single placeholder correctly."""
        tpl = PromptTemplate("Hello, {name}!")
        result = tpl.format(name="World")
        assert result == "Hello, World!"

    def test_format_multiple_placeholders(self):
        """Test format replaces multiple placeholders."""
        tpl = PromptTemplate("{greeting}, {name}! Welcome to {place}.")
        result = tpl.format(greeting="Hi", name="Alice", place="EduBrain")
        assert result == "Hi, Alice! Welcome to EduBrain."

    def test_format_no_placeholders(self):
        """Test format works with a template that has no placeholders."""
        tpl = PromptTemplate("No placeholders here.")
        result = tpl.format()
        assert result == "No placeholders here."

    def test_format_repeated_placeholder(self):
        """Test format handles repeated placeholder usage."""
        tpl = PromptTemplate("{x} + {x} = {y}")
        result = tpl.format(x="1", y="2")
        assert result == "1 + 1 = 2"

    def test_format_missing_required_placeholder(self):
        """Test format raises KeyError when a placeholder is missing."""
        tpl = PromptTemplate("Hello {name}, age {age}")

        with pytest.raises(KeyError) as exc_info:
            tpl.format(name="Bob")

        error_msg = str(exc_info.value)
        assert "age" in error_msg

    def test_format_multiple_missing_placeholders(self):
        """Test format reports all missing placeholders."""
        tpl = PromptTemplate("{a} {b} {c}")

        with pytest.raises(KeyError) as exc_info:
            tpl.format(a="1")

        error_msg = str(exc_info.value)
        assert "b" in error_msg
        assert "c" in error_msg

    def test_format_with_numbers(self):
        """Test format handles numeric values."""
        tpl = PromptTemplate("Score: {score}, Count: {count}")
        result = tpl.format(score=95.5, count=100)
        assert result == "Score: 95.5, Count: 100"

    def test_format_with_special_chars(self):
        """Test format handles special characters in values."""
        tpl = PromptTemplate("Message: {msg}")
        result = tpl.format(msg="Hello\nWorld\t!")
        assert result == "Message: Hello\nWorld\t!"

    def test_format_escapes_python_format_spec(self):
        """Test template containing literal braces not intended as placeholders."""
        tpl = PromptTemplate("JSON: {{key: {value}}}")
        # In Python's .format(), {{ and }} are used to escape literal braces
        result = tpl.format(value="42")
        assert result == "JSON: {key: 42}"

    def test_extracted_placeholders_set(self):
        """Test the internal _placeholders set is extracted correctly."""
        tpl = PromptTemplate("Hello {name}, welcome to {place}!")
        assert tpl._placeholders == {"name", "place"}

    def test_extracted_placeholders_empty(self):
        """Test _placeholders is empty for a template with no placeholders."""
        tpl = PromptTemplate("Static text.")
        assert tpl._placeholders == set()


class TestSystemPrompts:
    """Tests for the predefined system prompt templates."""

    def test_knowledge_qa_prompt_contains_placeholders(self):
        """Test KNOWLEDGE_QA prompt contains required placeholders."""
        assert "{context}" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "{kg_context}" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "{history}" in SYSTEM_PROMPT_KNOWLEDGE_QA

    def test_knowledge_qa_prompt_contains_instructions(self):
        """Test KNOWLEDGE_QA prompt includes key instructions."""
        assert "严格基于参考资料" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "[^1^]" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "[^2^]" in SYSTEM_PROMPT_KNOWLEDGE_QA
        assert "该问题在知识库中未找到相关信息" in SYSTEM_PROMPT_KNOWLEDGE_QA

    def test_knowledge_qa_prompt_formats_correctly(self):
        """Test formatting KNOWLEDGE_QA with all placeholders."""
        tpl = PromptTemplate(SYSTEM_PROMPT_KNOWLEDGE_QA)
        result = tpl.format(
            context="Chapter 1: Introduction",
            kg_context="Math -> Algebra -> Equations",
            history="User: What is algebra?\nAssistant: Algebra is...",
        )
        assert "Chapter 1: Introduction" in result
        assert "Math -> Algebra -> Equations" in result
        assert "User: What is algebra?" in result
        # Ensure no raw placeholders remain
        assert "{context}" not in result
        assert "{kg_context}" not in result
        assert "{history}" not in result

    def test_web_search_prompt_contains_placeholder(self):
        """Test WEB_SEARCH prompt contains required placeholder."""
        assert "{web_search_results}" in SYSTEM_PROMPT_WEB_SEARCH

    def test_web_search_prompt_contains_instructions(self):
        """Test WEB_SEARCH prompt includes key instructions."""
        assert "网络搜索结果" in SYSTEM_PROMPT_WEB_SEARCH
        assert "来源" in SYSTEM_PROMPT_WEB_SEARCH

    def test_web_search_prompt_formats_correctly(self):
        """Test formatting WEB_SEARCH with all placeholders."""
        tpl = PromptTemplate(SYSTEM_PROMPT_WEB_SEARCH)
        result = tpl.format(
            web_search_results="Result 1: ...\nResult 2: ..."
        )
        assert "Result 1: ..." in result
        assert "Result 2: ..." in result
        assert "{web_search_results}" not in result

    def test_hyde_prompt_contains_placeholder(self):
        """Test HYDE prompt contains required placeholder."""
        assert "{question}" in SYSTEM_PROMPT_HYDE_GENERATION

    def test_hyde_prompt_contains_instructions(self):
        """Test HYDE prompt includes key instructions."""
        assert "假设性" in SYSTEM_PROMPT_HYDE_GENERATION
        assert "200-500字" in SYSTEM_PROMPT_HYDE_GENERATION

    def test_hyde_prompt_formats_correctly(self):
        """Test formatting HYDE with all placeholders."""
        tpl = PromptTemplate(SYSTEM_PROMPT_HYDE_GENERATION)
        result = tpl.format(question="什么是机器学习？")
        assert "什么是机器学习？" in result
        assert "{question}" not in result

    def test_knowledge_qa_prompt_missing_placeholder_raises(self):
        """Test formatting KNOWLEDGE_QA with missing placeholders raises error."""
        tpl = PromptTemplate(SYSTEM_PROMPT_KNOWLEDGE_QA)
        with pytest.raises(KeyError):
            tpl.format(context="only context")
