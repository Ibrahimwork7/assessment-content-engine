# Project Status

## Current Task

Phases 10-17 in progress (puzzle generation -> analysis -> difficulty -> API), one commit per phase.

## Completed Tasks (Phases 10+)

- Phase 10 — Word Search generator: generators/word_search.py — WordSearchConfig (grid_size, word_count), build_word_search (pure placement across 8 directions, overlap only on matching letters, retry on collision, random fill) returning WordSearchPuzzle; generate_word_search reads via registry and verifies validation + integrity before loading candidates. Difficulty not assigned here.
- Phase 11 — Word Search analysis: analyzers/word_search.py — WordSearchStats dataclass (grid size, word count, avg/longest/shortest length, overlap count/percentage, hidden-letter density, diagonal/backward words); analyze_word_search computes them; word_search_difficulty maps them to a Difficulty band. Difficulty from the puzzle, not the dataset.
- Phase 12 — Crossword generator: generators/crossword.py — CrosswordConfig; build_crossword interlocks (answer, clue) candidates via intersection placement with bounded DFS backtracking (matching letters, end-capping, unique answers) returning CrosswordPuzzle; generate_crossword reads both crossword datasets, validates (tolerating crossword_clues' known duplicate-only rows) and verifies integrity, joins one clue per answer.

## Completed Tasks

- Architecture approved.
- Architecture revised for FastAPI, Supabase metadata storage, deferred authentication, GitHub private repository, and local-first operation.
- Implementation roadmap approved.
- Task 1 — Project skeleton and security baseline (committed).
- Dataset Preparation — Word Search and Crossword Puzzle datasets acquired, license-verified, cleaned deterministically, metadata generated (Sudoku data acquired separately by owner).
- Task 2 — Core infrastructure: configuration (pydantic-settings), secure paths with safe_join, UTC logging, error hierarchy, streaming SHA-256 hashing; full unit test coverage.
- Phase 3 — Dataset Preparation: word_search, crossword_answers, and crossword_clues exported as versioned Parquet/CSV/JSON with manifest.json and cleaning_report.md per dataset (pandas/pyarrow); manifests supersede the earlier flat metadata JSONs.
- Phase 4 — FastAPI application foundation: create_app() factory, lifespan wiring core Settings + logging, EngineError->HTTP exception handlers (no internal detail leakage), single GET /health endpoint, uvicorn entry point in main.py.
- Phase 5 — Domain model foundation: canonical frozen dataclasses in domain/ (Sudoku, Word Search, Crossword puzzles plus shared DatasetMetadata/DatasetVersion/Manifest/SourceInfo/LicenseInfo/FileChecksum/ValidationSummary/ExportSummary); structural validation only, raising core DataValidationError; no Pydantic in the domain layer.
- Phase 6 — Dataset registry foundation: registry.py — declarative table (assessment type, source name, active/deprecated status) combined with discovery from committed manifest.json files; RegistryEntry with file locations/checksums/counts and plain query functions (get_dataset, datasets_for_type, active_datasets); metadata and discovery only, no dataset loading.
- Phase 7 — Validation framework: validation.py — stdlib csv.DictReader streaming, per-dataset row validators (fields, types, length match, allowed values) plus dataset-specific duplicate rules (word/answer unique; clues unique only on (answer, clue) pairs), returning a single ValidationSummary; validate_csv / validate_dataset plain functions, no new dependencies.
- Sudoku integration: imported Ritvik19/Sudoku-Dataset (Apache-2.0) raw into data/raw/sudoku/ (2.1GB, gitignored); scripts/clean_sudoku.py samples 1,000,000 unique valid puzzles deterministically and exports Parquet/CSV/JSON with manifest + cleaning_report following the existing pattern; registered in registry (AssessmentType.SUDOKU); validate_sudoku_row added to the validation framework; all three assessment types now supported.
- Phase 8 — Dataset analysis framework: scripts/dataset_analysis.py computes descriptive statistics (length/score/clue distributions, part-of-speech counts, clues-per-answer) from the cleaned frame; export_dataset persists them as statistics.json beside manifest.json (version dir + committed data/metadata/<name>/); RegistryEntry.statistics_path exposes them for the future generator. Descriptive only — no difficulty classification, datasets unchanged.
- Phase 9 — Dataset integrity verification: integrity.py — verify_artifacts / verify_dataset / verify_all_datasets return an IntegrityReport listing every failed file (never raises). Checks all six generated artifacts per dataset (parquet/csv/json against manifest checksums; manifest.json/statistics.json/cleaning_report.md against the committed metadata copies). Raw files intentionally excluded. Reuses core.hash_file and the registry; no new dependencies.

## Pending Tasks

- Task 3 — FastAPI application foundation.
- Task 4 — Supabase metadata client and repository foundation.
- Task 5 — Authentication and authorization foundation, deferred until required.
- Task 6 — Dataset, source, and license registry.
- Task 7 — Data contracts and canonical models.
- Task 8 — Common ingestion framework.
- Task 9 — Validation framework.
- Task 10 — Deduplication framework.
- Task 11 — Storage, manifests, and dataset versioning.
- Task 12 — Export framework.
- Task 13 — Reporting framework.
- Task 14 — Sudoku pipeline.
- Task 15 — Word bank pipeline.
- Task 16 — Word Search generation engine.
- Task 17 — Crossword Puzzle pipeline.
- Task 18 — API routes for dataset and pipeline operations.
- Task 19 — CLI orchestration.
- Task 20 — End-to-end integration tests.
- Task 21 — Security hardening and audit checks.
- Task 22 — Documentation completion.
- Task 23 — GitHub repository creation and remote setup, after explicit approval.
- Task 24 — Supabase project/schema/storage setup, after explicit approval.
- Task 25 — Release readiness review.

## Decisions Made

- Project location: `C:\Users\warra\Documents\Assessment-Content-Engine`.
- Package manager: uv.
- Python version: 3.12.
- Backend: FastAPI, implemented when the backend task begins.
- Supabase: stores application metadata, pipeline metadata, export references, report references, audit events, and operational state.
- Large assessment datasets remain versioned files by default, not millions of database rows.
- Authentication is deferred until required.
- Git is initialized locally immediately.
- GitHub repository will be created later as a new private repository under the user's existing GitHub account, only after explicit approval.
- Supabase project will be created later under the user's existing Supabase account, only after explicit approval.
- Parquet export support is part of the production architecture, but dependencies are added only when needed.
- Data directories are deferred until the storage task.
- No API folders, data folders, or Supabase client dependency are created in Task 1.
- Task 1 includes the package skeleton (`src/assessment_content_engine/`), `docs/`, and the initial test scaffold (`tests/unit/`).
- FastAPI is declared as a project dependency in Task 1, with no application code or routes until Task 3.

- The third assessment type is a Crossword Puzzle (grid + Across/Down clues); the earlier name "Cross Match" was incorrect and has been retired. Re-confirmed as FINAL on 2026-07-09 after a brief reversal; two-column matching datasets are explicitly out of scope.
- Coding philosophy (2026-07-09): readability, simplicity, maintainability; prefer stdlib and well-supported libraries (pandas for data transformations, pyarrow for Parquet); minimal custom code; no wrapper classes, factories, or managers unless genuinely required; new dependencies only for substantial long-term value.
- Datasets ship as versioned directories (`data/processed/<name>/v<version>/`) in Parquet + CSV + JSON with manifest.json and cleaning_report.md; committed copies of manifests/reports live in `data/metadata/<name>/`.
- Dataset license bar: commercial-safe only (public domain, permissive, or CC-BY); CC-BY-SA, NC, and publisher-scraped corpora are rejected.
- Dataset sources: dwyl/english-words `words_alpha.txt` (Unlicense) for Word Search; Crossword Nexus Collaborative Word List (MIT) for crossword answers; WordNet 3.0 glosses (WordNet license, notice preserved in `data/metadata/WORDNET_LICENSE_NOTICE.txt`) for crossword clues.
- xd.saul.pw pre-1965 NYT puzzle corpus REJECTED (owner decision, 2026-07-08): redistribution/public-domain status is undocumented by the distributor. Not downloaded; may be revisited only with documented verification.
- Raw datasets are kept unmodified in `data/raw/` (untracked); cleaned datasets in `data/processed/` (untracked, deterministic); provenance metadata committed in `data/metadata/`.
- Crossword grid layouts are not acquired as data; grids will be generated by the Task 17 pipeline from the answer/clue banks.

## Known Issues

- A parallel session committed a difficulty-classification module (commit 37d2deb: src/assessment_content_engine/difficulty.py + tests/unit/test_difficulty.py) that classifies words Easy/Medium/Hard — contradicting the decision that difficulty belongs to generated puzzles, not datasets. Per owner request it is left untouched pending later review (refactor or remove). It fails the project's ruff/mypy gates, so both files are quarantined via extend-exclude/exclude in pyproject.toml. Do not build on it until reviewed.
- crossword_clues v1.0.0 contains 3 duplicate (answer, clue) pairs (DOWNFIELD, EASTERLY, SOUTHERLY) that differ only by part_of_speech, because the Phase 3 cleaning deduplicated on (answer, clue, part_of_speech) rather than (answer, clue). The validation framework correctly flags them. Fix requires a Phase 3 re-clean (tighten the dedup key and bump the dataset version); deferred.
- The on-disk manifest.json (flat, written by scripts/dataset_output.py) does not match the shape of the domain Manifest/DatasetMetadata models (no created_at, no distinct source name). The registry reads the flat manifest directly and takes the source name from its declarative table. Reconciling the two manifest shapes is deferred.
- The project is not yet pip-installable (src/ layout, no build backend). Tests resolve the package via `pythonpath = ["src"]`; the Uvicorn entry point must be run as `PYTHONPATH=src uv run python -m assessment_content_engine.main`. Making the package installable is a deferred packaging decision.
- FastAPI's TestClient emits a deprecation warning suggesting `httpx2`; we keep the standard `httpx` (the suggested replacement was not a verified package). Non-fatal.

## Next Steps

- Place Sudoku raw data under `data/raw/sudoku/` and add its cleaning script and metadata.
- Present Task 2 implementation plan for approval before creating or modifying any additional files.
