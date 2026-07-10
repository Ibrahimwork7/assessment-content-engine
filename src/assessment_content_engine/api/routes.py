"""HTTP routes for datasets, statistics, and puzzle generation.

Thin adapters over the existing registry, statistics, and generator layer — no
registry, validation, integrity, or generation logic is duplicated here. Request
bodies are validated by the generator config dataclasses (a single source of
truth), whose failures surface as 422 through the app's engine-error handler.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from assessment_content_engine.generation import (
    CrosswordResult,
    SudokuResult,
    WordSearchResult,
    generate_crossword,
    generate_sudoku,
    generate_word_search,
)
from assessment_content_engine.generators.crossword import CrosswordConfig
from assessment_content_engine.generators.sudoku import SudokuConfig
from assessment_content_engine.generators.word_search import WordSearchConfig
from assessment_content_engine.registry import RegistryEntry, build_registry, get_dataset

router = APIRouter()


class WordSearchRequest(BaseModel):
    grid_size: int = 15
    word_count: int = 10
    seed: int = 0


class CrosswordRequest(BaseModel):
    grid_size: int = 15
    word_count: int = 10
    seed: int = 0


class SudokuRequest(BaseModel):
    clue_count: int = 30
    seed: int = 0


def _dataset_summary(entry: RegistryEntry) -> dict[str, Any]:
    return {
        "name": entry.name,
        "assessment_type": entry.assessment_type.value,
        "version": entry.version.version,
        "schema_version": entry.schema_version.version,
        "status": entry.status.value,
        "record_count": entry.record_count,
        "source": entry.source.name,
        "license": entry.license.name,
    }


def _lookup(dataset: str) -> RegistryEntry:
    try:
        return get_dataset(build_registry(), dataset)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"unknown dataset: {dataset}") from None


def _serialize(result: WordSearchResult | CrosswordResult | SudokuResult) -> dict[str, Any]:
    return {
        "puzzle": asdict(result.puzzle),
        "statistics": asdict(result.statistics),
        "difficulty": result.difficulty.value,
    }


@router.get("/datasets")
def list_datasets() -> list[dict[str, Any]]:
    return [_dataset_summary(entry) for entry in build_registry()]


@router.get("/datasets/{dataset}")
def get_dataset_info(dataset: str) -> dict[str, Any]:
    return _dataset_summary(_lookup(dataset))


@router.get("/statistics/{dataset}")
def get_statistics(dataset: str) -> dict[str, Any]:
    entry = _lookup(dataset)
    if not entry.statistics_path.is_file():
        raise HTTPException(status_code=404, detail=f"no statistics for dataset: {dataset}")
    result: dict[str, Any] = json.loads(entry.statistics_path.read_text(encoding="utf-8"))
    return result


@router.post("/generate/word-search")
def post_word_search(request: WordSearchRequest) -> dict[str, Any]:
    config = WordSearchConfig(grid_size=request.grid_size, word_count=request.word_count)
    return _serialize(generate_word_search(config, seed=request.seed))


@router.post("/generate/crossword")
def post_crossword(request: CrosswordRequest) -> dict[str, Any]:
    config = CrosswordConfig(grid_size=request.grid_size, word_count=request.word_count)
    return _serialize(generate_crossword(config, seed=request.seed))


@router.post("/generate/sudoku")
def post_sudoku(request: SudokuRequest) -> dict[str, Any]:
    config = SudokuConfig(clue_count=request.clue_count)
    return _serialize(generate_sudoku(config, seed=request.seed))
