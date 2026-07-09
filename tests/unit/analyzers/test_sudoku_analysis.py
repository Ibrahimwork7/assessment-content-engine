from assessment_content_engine.analyzers.sudoku import analyze_sudoku
from assessment_content_engine.domain.sudoku import Difficulty
from assessment_content_engine.generators.sudoku import generate_sudoku


def test_analyze_sudoku() -> None:
    puzzle = (
        "530070000"
        "600195000"
        "098000060"
        "800060003"
        "400803001"
        "700020006"
        "060000280"
        "000419005"
        "000080079"
    )

    solution = (
        "534678912"
        "672195348"
        "198342567"
        "859761423"
        "426853791"
        "713924856"
        "961537284"
        "287419635"
        "345286179"
    )

    sudoku = generate_sudoku(
        puzzle,
        solution,
        Difficulty.MEDIUM,
    )

    stats = analyze_sudoku(sudoku)

    assert stats["difficulty"] == "medium"
    assert stats["clues"] == 30
    assert stats["filled_cells"] == 30
    assert stats["blank_cells"] == 51