from abc import ABC, abstractmethod
from app.graph.fusion import RetrievalState


class RetrievalNode(ABC):
    @abstractmethod
    async def execute(self, state: RetrievalState) -> RetrievalState:
        ...
