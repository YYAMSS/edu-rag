"""
Abstract base classes and data structures for retrieval nodes.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class RetrievalResult:
    """Standardised retrieval result across all retrieval strategies."""

    chunk_id: str
    content: str
    item_name: str
    score: float


class BaseRetrievalNode(ABC):
    """Abstract base for all retrieval nodes in the query pipeline."""

    @abstractmethod
    async def execute(self, state: dict[str, Any]) -> list[RetrievalResult]:
        """Execute the retrieval strategy against the given state.

        Args:
            state: RetrievalState dict with keys such as rewritten_query,
                   filters, top_k, and result fields.

        Returns:
            A list of RetrievalResult objects.
        """
        ...
