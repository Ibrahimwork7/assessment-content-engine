"""Tests for the dataset validation framework."""

from pathlib import Path

import pytest

from assessment_content_engine.core import DataValidationError, StorageError
from assessment_content_engine.registry import build_registry
from assessment_content_engine.validation import validate_csv, validate_dataset


def write_csv(tmp_path: Path, name: str, header: str, rows: list[str]) -> Path:
    path = tmp_path / f"{name}.csv"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8", newline="")
    return path


# --- Word Search ---


def test_word_search_all_valid(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "word_search", "word,length", ["cat,3", "tiger,5"])
    summary = validate_csv(path, "word_search")
    assert (summary.total_records, summary.valid_records, summary.invalid_records) == (2, 2, 0)


def test_word_search_length_mismatch_invalid(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "word_search", "word,length", ["cat,4"])
    summary = validate_csv(path, "word_search")
    assert summary.invalid_records == 1
    assert "does not match" in summary.errors[0]


def test_word_search_uppercase_invalid(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "word_search", "word,length", ["CAT,3"])
    assert validate_csv(path, "word_search").invalid_records == 1


def test_word_search_duplicate_word_invalid(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "word_search", "word,length", ["cat,3", "cat,3"])
    summary = validate_csv(path, "word_search")
    assert (summary.valid_records, summary.invalid_records) == (1, 1)  # first kept, second dupe
    assert "duplicate" in summary.errors[0]


# --- Crossword Answers ---


def test_crossword_answers_all_valid(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "crossword_answers", "answer,score,length", ["CAT,50,3", "DOG,80,3"])
    assert validate_csv(path, "crossword_answers").invalid_records == 0


def test_crossword_answers_bad_score_invalid(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "crossword_answers", "answer,score,length", ["CAT,150,3"])
    assert validate_csv(path, "crossword_answers").invalid_records == 1


def test_crossword_answers_duplicate_answer_invalid(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path, "crossword_answers", "answer,score,length", ["CAT,50,3", "CAT,60,3"]
    )
    assert validate_csv(path, "crossword_answers").invalid_records == 1


# --- Crossword Clues ---


def test_clues_same_answer_different_clue_are_both_valid(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "crossword_clues",
        "answer,clue,length,part_of_speech",
        ["CAT,A small feline,3,noun", "CAT,A jazz enthusiast,3,noun"],
    )
    summary = validate_csv(path, "crossword_clues")
    assert (summary.valid_records, summary.invalid_records) == (2, 0)


def test_clues_duplicate_pair_invalid(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "crossword_clues",
        "answer,clue,length,part_of_speech",
        ["CAT,A small feline,3,noun", "CAT,A small feline,3,noun"],
    )
    assert validate_csv(path, "crossword_clues").invalid_records == 1


def test_clues_bad_part_of_speech_invalid(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path, "crossword_clues", "answer,clue,length,part_of_speech", ["CAT,A feline,3,pronoun"]
    )
    assert validate_csv(path, "crossword_clues").invalid_records == 1


# --- Framework behavior ---


def test_missing_required_field_invalid(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "word_search", "word,length", [",3"])
    summary = validate_csv(path, "word_search")
    assert summary.invalid_records == 1
    assert "missing field" in summary.errors[0]


def test_error_list_is_bounded(tmp_path: Path) -> None:
    rows = [f"CAT,{score},3" for score in range(200, 300)]  # 100 out-of-range scores
    path = write_csv(tmp_path, "crossword_answers", "answer,score,length", rows)
    summary = validate_csv(path, "crossword_answers")
    assert summary.invalid_records == 100
    assert len(summary.errors) == 50  # MAX_ERRORS


def test_unknown_dataset_name_raises(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "mystery", "a,b", ["1,2"])
    with pytest.raises(DataValidationError):
        validate_csv(path, "mystery")


def test_missing_csv_raises_storage_error(tmp_path: Path) -> None:
    with pytest.raises(StorageError):
        validate_csv(tmp_path / "absent.csv", "word_search")


# --- Real committed datasets (skips when the untracked exports are absent) ---


def test_real_datasets_when_present() -> None:
    for entry in build_registry():
        csv_path = entry.version_dir / f"{entry.name}.csv"
        if not csv_path.is_file():
            pytest.skip(f"processed export not present: {csv_path}")
        summary = validate_dataset(entry)
        assert summary.total_records == entry.record_count  # whole file was read
        if entry.name == "crossword_clues":
            # Known: a few (answer, clue) pairs recur across parts of speech,
            # because Phase 3 deduplicated on (answer, clue, part_of_speech).
            # Any invalids here must therefore be duplicate-pair reports.
            assert all("duplicate" in message for message in summary.errors)
        else:
            assert summary.invalid_records == 0, summary.errors[:5]
