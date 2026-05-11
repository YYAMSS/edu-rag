import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.nodes.base import RetrievalResult, BaseRetrievalNode


class TestRetrievalResult:
    def test_create_result(self):
        r = RetrievalResult(chunk_id="c1", content="hello", item_name="item1", score=0.95)
        assert r.chunk_id == "c1"
        assert r.content == "hello"
        assert r.item_name == "item1"
        assert r.score == 0.95

    def test_default_values(self):
        r = RetrievalResult(chunk_id="", content="", item_name="", score=0.0)
        assert r.chunk_id == ""
        assert r.score == 0.0


class TestBaseRetrievalNode:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            BaseRetrievalNode()

    def test_concrete_subclass(self):
        class MyNode(BaseRetrievalNode):
            async def execute(self, state):
                return [RetrievalResult("1", "text", "item", 1.0)]

        node = MyNode()
        assert node is not None
