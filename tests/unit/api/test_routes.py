"""Tests for the dataset, statistics, and generation API routes (Phase 17)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from assessment_content_engine.api import create_app
from assessment_content_engine.core import get_settings
from assessment_content_engine.registry import build_registry, get_dataset


@pytest.fixture
def client() -> Iterator[TestClient]:
    get_settings.cache_clear()
    with TestClient(create_app()) as test_client:
        yield test_client
    get_settings.cache_clear()


def _exports_present(dataset: str) -> bool:
    entry = get_dataset(build_registry(), dataset)
    return (entry.version_dir / f"{dataset}.csv").is_file()


# --- Metadata routes (always available; rely only on committed manifests) ---


def test_list_datasets(client: TestClient) -> None:
    response = client.get("/datasets")
    assert response.status_code == 200
    names = {item["name"] for item in response.json()}
    assert names == {"sudoku", "word_search", "crossword_answers", "crossword_clues"}


def test_get_dataset_info(client: TestClient) -> None:
    response = client.get("/datasets/sudoku")
    assert response.status_code == 200
    body = response.json()
    assert body["assessment_type"] == "sudoku"
    assert body["license"] == "Apache-2.0"


def test_get_unknown_dataset_returns_404(client: TestClient) -> None:
    assert client.get("/datasets/nope").status_code == 404


def test_get_statistics(client: TestClient) -> None:
    response = client.get("/statistics/word_search")
    assert response.status_code == 200
    assert response.json()["dataset_name"] == "word_search"


def test_get_statistics_unknown_dataset_returns_404(client: TestClient) -> None:
    assert client.get("/statistics/nope").status_code == 404


# --- Generation routes ---


def test_generate_word_search_invalid_config_returns_422(client: TestClient) -> None:
    # grid_size below the minimum is rejected by WordSearchConfig -> 422,
    # before any dataset is touched, so this runs without processed exports.
    response = client.post("/generate/word-search", json={"grid_size": 2, "word_count": 5})
    assert response.status_code == 422


def test_generate_word_search(client: TestClient) -> None:
    if not _exports_present("word_search"):
        pytest.skip("processed word_search export not present")
    response = client.post(
        "/generate/word-search", json={"grid_size": 12, "word_count": 8, "seed": 1}
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["puzzle"]["grid"]) == 12
    assert body["statistics"]["grid_size"] == 12
    assert body["difficulty"] in {"easy", "medium", "hard", "expert"}


def test_generate_sudoku(client: TestClient) -> None:
    if not _exports_present("sudoku"):
        pytest.skip("processed sudoku export not present")
    response = client.post("/generate/sudoku", json={"clue_count": 30, "seed": 1})
    assert response.status_code == 200
    body = response.json()
    assert len(body["puzzle"]["grid"]) == 9  # 9x9 grid
    assert body["statistics"]["clue_count"] == 30
    assert body["difficulty"] in {"easy", "medium", "hard", "expert"}


def test_generate_crossword(client: TestClient) -> None:
    if not (_exports_present("crossword_answers") and _exports_present("crossword_clues")):
        pytest.skip("processed crossword exports not present")
    response = client.post(
        "/generate/crossword", json={"grid_size": 13, "word_count": 8, "seed": 1}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["statistics"]["word_count"] == len(body["puzzle"]["clues"])
    assert body["difficulty"] in {"easy", "medium", "hard", "expert"}
