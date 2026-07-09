"""Descriptive statistics for prepared datasets.

``compute_statistics`` returns a plain, JSON-serializable dict describing a
dataset (length/score/clue distributions, part-of-speech counts, etc.). It is
computed once during dataset preparation from the cleaned DataFrame and
persisted as ``statistics.json`` alongside the manifest, so the future puzzle
generator reads it as metadata rather than recomputing it.

These are descriptive statistics only. They do NOT assign difficulty to any
record — difficulty is a property of a generated puzzle.
"""

from __future__ import annotations

from typing import Any

import pandas as pd


def _counts(series: pd.Series) -> dict[str, int]:
    """Value counts as a plain ``{value: count}`` dict with native Python ints."""
    counts = series.value_counts()
    return {str(key): int(value) for key, value in sorted(counts.items())}


def _numeric_summary(series: pd.Series) -> dict[str, Any]:
    """Min/max/mean plus the full value distribution for an integer column."""
    return {
        "min": int(series.min()),
        "max": int(series.max()),
        "mean": round(float(series.mean()), 4),
        "counts": _counts(series),
    }


def compute_statistics(frame: pd.DataFrame, dataset_name: str) -> dict[str, Any]:
    """Return descriptive statistics for a cleaned dataset frame."""
    statistics: dict[str, Any] = {}
    if dataset_name == "sudoku":
        statistics["clue_count"] = _numeric_summary(frame["clue_count"])
    elif dataset_name == "word_search":
        statistics["word_length"] = _numeric_summary(frame["length"])
    elif dataset_name == "crossword_answers":
        statistics["answer_length"] = _numeric_summary(frame["length"])
        statistics["score"] = _numeric_summary(frame["score"])
    elif dataset_name == "crossword_clues":
        statistics["answer_length"] = _numeric_summary(frame["length"])
        statistics["part_of_speech"] = _counts(frame["part_of_speech"])
        statistics["clues_per_answer"] = _numeric_summary(frame.groupby("answer").size())

    return {
        "dataset_name": dataset_name,
        "record_count": int(len(frame)),
        "statistics": statistics,
    }
