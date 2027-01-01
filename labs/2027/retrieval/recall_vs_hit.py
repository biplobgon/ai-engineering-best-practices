"""Compare document coverage with any-hit success for a fixed retrieval budget.

Run with Python 3.12 from the repository root (offline, including regression tests):
    python -I labs/2027/retrieval/recall_vs_hit.py

Each row pairs a ranked list of source IDs with its relevant IDs. Two chunks
from one source consume two slots but cover one document. Hit@k credits any
match. Recall@k credits the fraction of distinct relevant documents recovered.
Both are macro averages, so each scored query has equal weight.

Assume complete binary judgments for scored queries. Report missing labels
(None) and known negatives (empty labels) separately. Neither has a positive
recall denominator. Evaluate abstention separately on the negatives. These
metrics ignore ordering within the cutoff and cannot verify answer quality.
"""

import unittest
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from statistics import mean


type Query = tuple[Sequence[str], Sequence[str] | None]


@dataclass(frozen=True)
class Scores:
    """Rates are undefined if no query has positive labels."""

    hit: float | None
    recall: float | None
    scored: int
    missing: int
    negative: int


def evaluate(queries: Iterable[Query], k: int) -> Scores:
    """Score the first k raw positions of each ranking against unique labels."""
    if k < 1:
        raise ValueError("k must be positive")

    recalls: list[float] = []
    hits = missing = negative = 0
    for ranking, labels in queries:
        if labels is None:
            missing += 1
            continue
        relevant = set(labels)
        if not relevant:
            negative += 1
            continue

        matches = relevant.intersection(ranking[:k])
        hits += bool(matches)
        recalls.append(len(matches) / len(relevant))

    if not recalls:
        return Scores(None, None, 0, missing, negative)
    return Scores(hits / len(recalls), mean(recalls), len(recalls), missing, negative)


def example(first_ranking: list[str]) -> Scores:
    """Vary only the ranking for a query requiring two travel documents."""
    return evaluate(
        [
            (first_ranking, ["map", "timetable"]),
            (["fares"], ["fares"]),
            (["map"], None),
            ([], []),
        ],
        k=2,
    )


class RetrievalTests(unittest.TestCase):
    def test_equal_hits_can_hide_missing_evidence(self) -> None:
        self.assertEqual(example(["map", "map", "timetable"]), Scores(1, 0.75, 2, 1, 1))
        self.assertEqual(example(["map", "timetable", "map"]), Scores(1, 1, 2, 1, 1))

    def test_duplicates_consume_slots_without_extra_credit(self) -> None:
        rows = [(["a", "a", "b"], ["a", "b", "b"])]
        self.assertEqual(evaluate(rows, 2), Scores(1, 0.5, 1, 0, 0))
        self.assertEqual(evaluate(rows, 3), Scores(1, 1, 1, 0, 0))

    def test_misses_and_empty_rankings_count(self) -> None:
        rows = [([], ["a"]), (["x", "a"], ["a"]), (["b"], ["b"])]
        self.assertEqual(evaluate(rows, 1), Scores(1 / 3, 1 / 3, 3, 0, 0))

    def test_no_scorable_queries(self) -> None:
        self.assertEqual(evaluate([], 2), Scores(None, None, 0, 0, 0))
        self.assertEqual(evaluate([([], None), (["x"], [])], 2), Scores(None, None, 0, 1, 1))

    def test_invalid_cutoff(self) -> None:
        for k in (0, -1):
            with self.assertRaises(ValueError):
                evaluate([], k)


if __name__ == "__main__":
    print("Duplicate source at k=2", example(["map", "map", "timetable"]))
    print("Distinct sources at k=2", example(["map", "timetable", "map"]))
    unittest.main()
