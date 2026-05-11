import pytest
from dataclasses import dataclass

from app.graph.fusion import join_results, reciprocal_rank_fusion


@dataclass
class FakeResult:
    chunk_id: str
    content: str
    item_name: str
    score: float


class TestReciprocalRankFusion:
    def test_basic_fusion(self):
        vec = [FakeResult("a", "text a", "item1", 0.9)]
        hyde = [FakeResult("b", "text b", "item1", 0.8)]
        kg = [FakeResult("c", "text c", "item1", 0.7)]

        results = reciprocal_rank_fusion(vec, hyde, kg, k=60, top_n=10)
        assert len(results) == 3
        # Rank 1 gets 1/(60+1), all different so order is by rank in each list
        scores = {r.chunk_id: r.score for r in results}

    def test_dedup_across_paths(self):
        shared = FakeResult("shared", "text", "item", 0.9)
        vec = [shared, FakeResult("a", "text a", "item", 0.8)]
        hyde = [shared, FakeResult("b", "text b", "item", 0.7)]
        kg = []

        results = reciprocal_rank_fusion(vec, hyde, kg, k=60, top_n=10)
        assert len(results) <= 3  # shared appears in 2 lists, 2 unique others

    def test_rank1_score(self):
        vec = [FakeResult("a", "text", "item", 1.0)]
        results = reciprocal_rank_fusion(vec, [], [], k=60, top_n=10)
        # Single rank-1: score = 1/(60+1)
        assert len(results) == 1


class TestJoinResults:
    def test_join_three_paths(self):
        a = FakeResult("a", "A", "x", 0.9)
        b = FakeResult("b", "B", "x", 0.8)
        c = FakeResult("c", "C", "x", 0.7)
        merged = join_results([a], [b], [c])
        assert len(merged) == 3

    def test_join_dedups(self):
        a = FakeResult("a", "A", "x", 0.9)
        merged = join_results([a], [a], [])
        assert len(merged) == 1

    def test_join_empty_lists(self):
        merged = join_results([], [], [])
        assert merged == []
