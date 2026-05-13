import pytest
from app.nodes.base import RetrievalNode
from app.graph.fusion import RetrievalState


class TestRetrievalNode:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            RetrievalNode()

    def test_concrete_subclass(self):
        class MyNode(RetrievalNode):
            async def execute(self, state: RetrievalState) -> RetrievalState:
                state["fusion_inputs"].append([{"chunk_id": "1", "text": "hello"}])
                return state

        node = MyNode()
        assert node is not None

    @pytest.mark.asyncio
    async def test_execute_modifies_state(self):
        class MyNode(RetrievalNode):
            async def execute(self, state: RetrievalState) -> RetrievalState:
                state["fusion_inputs"].append([{"chunk_id": "1", "text": "test"}])
                return state

        node = MyNode()
        state: RetrievalState = {
            "query": "test",
            "mode": "knowledge_qa",
            "session_id": None,
            "filters": None,
            "fusion_inputs": [],
            "fused_results": [],
            "reranked_results": [],
            "source_type": "",
            "citations": [],
            "error": "",
        }
        result = await node.execute(state)
        assert len(result["fusion_inputs"]) == 1
        assert result["fusion_inputs"][0][0]["chunk_id"] == "1"
