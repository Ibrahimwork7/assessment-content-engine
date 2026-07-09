from dataclasses import dataclass
import csv
from pathlib import Path


@dataclass(frozen=True)
class DifficultyDistribution:
    easy: int = 0
    medium: int = 0
    hard: int = 0
    expert: int = 0


def classify_word_length(length: int) -> str:
    """
    Classify a word by its length.
    """

    if length <= 4:
        return "easy"

    if length <= 7:
        return "medium"

    if length <= 10:
        return "hard"

    return "expert"


def classify_csv(csv_path: Path) -> DifficultyDistribution:

    easy = 0
    medium = 0
    hard = 0
    expert = 0

    with csv_path.open(
        newline="",
        encoding="utf-8",
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            difficulty = classify_word_length(
                int(row["length"])
            )

            if difficulty == "easy":
                easy += 1

            elif difficulty == "medium":
                medium += 1

            elif difficulty == "hard":
                hard += 1

            else:
                expert += 1

    return DifficultyDistribution(
        easy=easy,
        medium=medium,
        hard=hard,
        expert=expert,
    )