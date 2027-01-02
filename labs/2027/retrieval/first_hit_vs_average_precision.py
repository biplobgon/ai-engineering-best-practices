"""Detect ranking regressions that leave first-hit rank and recall unchanged.

Run offline with Python 3.12 from the repository root:
    python -I labs/2027/retrieval/first_hit_vs_average_precision.py

A travel assistant needs both a map and a timetable. Compare two rankings
with identical top-four source counts. Reciprocal rank (RR) measures how
early the first relevant source appears. Average precision (AP) rewards
finding each distinct relevant source early. Mean RR and mean AP across
queries give MRR and MAP respectively.

As in recall_vs_hit.py, repeated chunks consume slots. Only the first
occurrence of each relevant source earns credit. Assume complete binary
labels and a fixed tie order. Score positive queries only. Neither metric
establishes that a retrieved chunk contains the answer.
"""

import unittest
from collections.abc import Sequence
from typing import NamedTuple


class RankingScores(NamedTuple):
    """Per-query scores at the same cutoff."""

    reciprocal_rank: float
    average_precision: float


def score(ranking: Sequence[str], labels: Sequence[str], k: int) -> RankingScores:
    """Compute RR@k and AP@k using one-based positions.

    AP sums precision at each new relevant source through rank k and divides
    by the total number of distinct relevant sources, even when it exceeds k.
    This convention penalizes missing evidence beyond the retrieval budget.
    """
    if k < 1:
        raise ValueError("k must be positive")
    remaining = set(labels)
    total = len(remaining)
    if not total:
        raise ValueError("at least one relevant source is required")

    reciprocal_rank = precision_sum = 0.0
    for rank, source in enumerate(ranking[:k], start=1):
        if source not in remaining:
            continue
        remaining.remove(source)
        found = total - len(remaining)
        if found == 1:
            reciprocal_rank = 1 / rank
        precision_sum += found / rank

    return RankingScores(reciprocal_rank, precision_sum / total)


def example() -> tuple[RankingScores, RankingScores]:
    """Move the timetable from second to fourth while keeping the map first."""
    labels = ["map", "timetable"]
    early = score(["map", "timetable", "map", "menu"], labels, 4)
    late = score(["map", "map", "menu", "timetable"], labels, 4)
    return early, late


class RankingTests(unittest.TestCase):
    def test_late_second_source(self) -> None:
        # At ranks 1 and 4, precision is 1/1 and 2/4.
        self.assertEqual(example(), (RankingScores(1, 1), RankingScores(1, 0.75)))

    def test_duplicate_chunks_take_slots_and_labels_count_once(self) -> None:
        ranking = ["x", "a", "a", "b"]
        labels = ["a", "b", "a"]
        self.assertEqual(score(ranking, labels, 3), RankingScores(0.5, 0.25))
        self.assertEqual(score(ranking, labels, 4), RankingScores(0.5, 0.5))

    def test_budget_smaller_than_label_set(self) -> None:
        self.assertEqual(score(["a", "b"], ["a", "b"], 1), RankingScores(1, 0.5))

    def test_empty_short_and_missed_rankings(self) -> None:
        self.assertEqual(score([], ["a"], 2), RankingScores(0, 0))
        self.assertEqual(score(["a"], ["a"], 2), RankingScores(1, 1))
        self.assertEqual(score(["x", "a"], ["a"], 1), RankingScores(0, 0))

    def test_invalid_inputs(self) -> None:
        with self.assertRaises(ValueError):
            score(["a"], [], 1)
        for k in (0, -1):
            with self.assertRaises(ValueError):
                score(["a"], ["a"], k)


if __name__ == "__main__":
    early_scores, late_scores = example()
    print("Timetable at rank 2", early_scores)
    print("Timetable at rank 4", late_scores)
    unittest.main()
