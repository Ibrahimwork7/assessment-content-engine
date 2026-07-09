"""Tests for the dataset analysis framework."""

import json

import pandas as pd
from dataset_analysis import compute_statistics

from assessment_content_engine.registry import build_registry


def test_word_search_length_distribution() -> None:
    frame = pd.DataFrame({"word": ["cat", "tiger", "hippo"], "length": [3, 5, 5]})
    stats = compute_statistics(frame, "word_search")
    assert stats["record_count"] == 3
    word_length = stats["statistics"]["word_length"]
    assert word_length["min"] == 3
    assert word_length["max"] == 5
    assert word_length["counts"] == {"3": 1, "5": 2}


def test_crossword_answers_score_and_length() -> None:
    frame = pd.DataFrame({"answer": ["CAT", "DOGS"], "score": [50, 60], "length": [3, 4]})
    stats = compute_statistics(frame, "crossword_answers")["statistics"]
    assert stats["score"]["mean"] == 55.0
    assert stats["answer_length"]["counts"] == {"3": 1, "4": 1}


def test_crossword_clues_pos_and_clues_per_answer() -> None:
    frame = pd.DataFrame(
        {
            "answer": ["CAT", "CAT", "DOG"],
            "clue": ["a", "b", "c"],
            "length": [3, 3, 3],
            "part_of_speech": ["noun", "verb", "noun"],
        }
    )
    stats = compute_statistics(frame, "crossword_clues")["statistics"]
    assert stats["part_of_speech"] == {"noun": 2, "verb": 1}
    # CAT has 2 clues, DOG has 1 -> distribution: one answer with 1, one with 2.
    assert stats["clues_per_answer"]["counts"] == {"1": 1, "2": 1}


def test_sudoku_clue_count_distribution() -> None:
    frame = pd.DataFrame(
        {"puzzle": ["0" * 81, "0" * 81], "solution": ["1" * 81, "1" * 81], "clue_count": [30, 34]}
    )
    stats = compute_statistics(frame, "sudoku")["statistics"]
    assert stats["clue_count"]["counts"] == {"30": 1, "34": 1}
    assert stats["clue_count"]["mean"] == 32.0


def test_unknown_dataset_has_no_distributions() -> None:
    stats = compute_statistics(pd.DataFrame({"a": [1, 2]}), "mystery")
    assert stats["record_count"] == 2
    assert stats["statistics"] == {}


def test_statistics_json_persisted_for_all_datasets() -> None:
    for entry in build_registry():
        assert entry.statistics_path.is_file(), entry.name
        data = json.loads(entry.statistics_path.read_text(encoding="utf-8"))
        assert data["dataset_name"] == entry.name
        assert data["record_count"] == entry.record_count
        assert data["statistics"]  # non-empty for every known dataset
