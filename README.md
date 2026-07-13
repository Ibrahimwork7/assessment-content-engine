# Assessment Content Engine

Assessment Content Engine is a standalone production application for building, validating, versioning, and exporting assessment content datasets for:

- Sudoku
- Word Search
- Crossword Puzzle

All three datasets are prepared, cleaned, versioned, and registered.

The application is a secure, modular data engineering system with a FastAPI backend,
Supabase-backed assessment persistence, and a React web frontend. Dataset processing remains
server-side; browser clients communicate exclusively through HTTP APIs.

## Production Principles

This project is the final production product, not an MVP, prototype, or proof of concept.

Core principles:

- Production-quality code only.
- Security-first defaults.
- Modular, loosely coupled architecture.
- Versioned dataset artifacts as the production content output.
- Supabase stores metadata and operational state, not large datasets as millions of rows by default.
- No secrets in code, logs, documentation, or Git.
- No GitHub or Supabase operations without explicit approval.

## Initial Runtime Decisions

- Python: 3.12
- Package manager: uv
- Backend: FastAPI
- Frontend: React 18, Vite, and TypeScript
- Metadata database: Supabase Postgres for dataset metadata and operational state
- Authentication: deferred until required
- Export formats: CSV, JSON, and Parquet, with implementation dependencies added when the export module is built

## Local Development

Install dependencies:

```bash
uv sync
```

Run quality checks:

```bash
uv run ruff check .
uv run mypy .
uv run pytest
```

Environment configuration:

```bash
# Copy the template and fill in local values. Never commit a real .env file.
cp .env.example .env
```

## Datasets

Raw datasets live in `data/raw/` (unmodified originals, untracked). Each standalone script in
`scripts/` cleans its dataset and exports versioned production outputs to
`data/processed/<name>/v<version>/` (untracked, regenerated deterministically) in Parquet, CSV,
and JSON, together with a `manifest.json` (versions, source, license, per-file SHA-256, record
counts, cleaning statistics), `statistics.json`, and a human-readable `cleaning_report.md`.
Committed copies of every manifest, statistics file, and cleaning report live in
`data/metadata/<name>/`.

```bash
uv run python scripts/clean_word_search.py
uv run python scripts/clean_crossword_answers.py
uv run python scripts/clean_crossword_clues.py
```

Repeated runs produce byte-identical CSV/JSON outputs (Parquet is content-identical; the writer
versions are recorded in each manifest). All sources are license-verified for commercial use
(Unlicense, MIT, WordNet 3.0; see the manifests for details and required notices).

## Domain Models

`src/assessment_content_engine/domain/` holds the canonical data structures shared across
validation, storage, export, the pipeline, and the API. They are frozen `dataclasses` that
validate their own structure on construction (raising `DataValidationError`) and contain no
business logic:

- Assessment models: `SudokuPuzzle`, `WordSearchPuzzle` (+ `WordPlacement`), `CrosswordPuzzle`
  (+ `CrosswordClue`).
- Shared models: `DatasetMetadata`, `DatasetVersion`, `Manifest`, `SourceInfo`, `LicenseInfo`,
  `FileChecksum`, `ValidationSummary`, `ExportSummary`.

Pydantic is used only for environment configuration (`core.config`); the domain layer is plain
dataclasses, kept deliberately simple.

## Dataset Registry

`src/assessment_content_engine/registry.py` is the single source of truth for the datasets the
engine knows about. A declarative table records each dataset's assessment type, source name, and
active/deprecated status; the rest of each entry (version, schema version, record count, file
locations, and checksums) is discovered from the committed `manifest.json` files. The registry
reports metadata only — it does not load dataset contents. Plain functions provide lookup and
filtering: `build_registry`, `get_dataset`, `datasets_for_type`, `active_datasets`.

The registry also owns Supabase metadata registration. After `export_dataset` writes the dataset
files, manifest, statistics, and cleaning report, it runs integrity verification and then upserts
one metadata-only row into the Supabase `datasets` table. The uploaded payload contains the
dataset name, version, relative storage path, primary format, row count, checksum, status, and
creation timestamp. Dataset contents are never uploaded to Supabase; large files remain in storage
and Supabase stores only the searchable operational metadata needed by the application.

## Validation

`src/assessment_content_engine/validation.py` validates the record banks (not assembled puzzles).
It streams a dataset's CSV with the standard-library `csv.DictReader` and applies two levels of
checks: per-row validation (required fields, types, length agreement, allowed values) and
dataset-wide duplicate rules (words and answers must be unique; a crossword answer may appear in
many clues, so only duplicate `(answer, clue)` pairs are rejected). It returns a single
`ValidationSummary`. Use `validate_csv(path, dataset_name)` directly or `validate_dataset(entry)`
with a registry entry.

## Dataset Statistics

`scripts/dataset_analysis.py` computes descriptive statistics for each dataset (length, score,
and clue-count distributions, part-of-speech counts, clues-per-answer). During preparation these
are written as `statistics.json` beside each `manifest.json` (both in the version directory and
the committed `data/metadata/<name>/`), so the future puzzle generator reads them as metadata
rather than recomputing them. `RegistryEntry.statistics_path` locates the committed file. These
are descriptive statistics only — difficulty is a property of a generated puzzle, not of a
dataset record.

## Integrity Verification

`src/assessment_content_engine/integrity.py` confirms a dataset's generated artifacts are present
and unchanged. It never raises — `verify_artifacts`, `verify_dataset`, and `verify_all_datasets`
return an `IntegrityReport` listing every failed file so all problems surface in one run. Six
artifacts are checked per dataset: the exported parquet/csv/json against the SHA-256 values in
`manifest.json`, and `manifest.json`/`statistics.json`/`cleaning_report.md` against their
committed `data/metadata/` copies. Raw datasets are external inputs and are not verified.
Supabase registration occurs only after this post-export integrity verification succeeds.

## Puzzle Generation, Analysis, and Difficulty

The pipeline runs `Datasets -> Registry -> Validation -> Integrity -> Generator -> Puzzle ->
Analyzer -> Difficulty`, while dataset preparation runs `Clean -> Export -> Manifest ->
Statistics -> Integrity -> Supabase metadata registration`:

- `generators/` — pure puzzle builders and candidate loaders (`build_word_search`,
  `build_crossword`, `build_sudoku`). They contain only the generation algorithm.
- `analyzers/` — measure a finished puzzle into a stats dataclass and compute its difficulty
  (`analyze_word_search` / `word_search_difficulty`, and the crossword and sudoku equivalents).
  Difficulty is a property of the generated puzzle, never of a dataset.
- `generation.py` — the generator layer: `generate_word_search`, `generate_crossword`, and
  `generate_sudoku` orchestrate registry lookup, validation, integrity, building, analysis, and
  difficulty, returning a frozen result (puzzle + statistics + difficulty).

## Puzzle Engine

`src/assessment_content_engine/puzzle_engine.py` is the GUI-facing gameplay surface. The GUI calls
plain functions such as `get_next_puzzle`, `mark_completed`, `has_seen`, and
`get_player_statistics`; it never sees CSV, Parquet, manifests, Supabase, or storage paths. The
engine selects eligible puzzles by game and difficulty, excludes puzzles already completed by the
same user, and returns a typed `Puzzle` dataclass containing the puzzle id, game, difficulty, and
domain puzzle object.

Completion history and assessment sessions are persisted through the backend's Supabase storage
module. Failed writes use a durable local retry queue and are delivered automatically when the
connection returns.

## Legacy Desktop GUI

`src/assessment_content_engine/gui/` contains the desktop application. It provides a dark home
dashboard, playable Sudoku, Word Search, and Crossword screens, timers, pause/restart controls,
Sudoku validation, Crossword answer checking, completion results, a local player dashboard with
completion timing, settings, and friendly error dialogs. The GUI communicates only with the Puzzle
Engine; it does not read datasets, manifests, Supabase, or registry internals.

Launch the app locally with:

```bash
uv run assessment-engine-gui
```

The desktop GUI remains available during migration and has not been deleted. The React frontend
is the active replacement surface; the desktop package can move to a legacy folder after the
remaining backend web contracts reach parity.

## Web Frontend

`frontend/` contains the React 18, Vite, and TypeScript application. It uses React Router,
Axios, Zustand, Tailwind CSS, Framer Motion, and Lucide icons. It includes protected routing,
account screens, game selection, rules, result and history screens, and responsive Sudoku,
Word Search, and Crossword boards.

```bash
cd frontend
npm install
npm run dev
```

The local Vite server proxies `/api` to FastAPI on `127.0.0.1:8000`. For deployment, set
`VITE_API_URL` to the public backend URL. See `frontend/README.md` for the backend contract gaps
that remain before production authentication and persisted web submissions are available.

## HTTP API

`api/` extends the FastAPI foundation with read-only metadata routes and generation routes,
served via `uvicorn`:

- `GET /health` — status, version, environment.
- `GET /datasets`, `GET /datasets/{dataset}` — registry summaries.
- `GET /statistics/{dataset}` — the dataset's committed `statistics.json`.
- `POST /generate/word-search`, `/generate/crossword`, `/generate/sudoku` — accept configuration
  (grid size / word count / clue count + seed) and return the generated puzzle, its analysis, and
  its computed difficulty.

The routes are thin adapters over the registry and generator layer; they reuse the existing
validation, integrity, and generation logic rather than reimplementing it.

## Project Status

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for the task roadmap, completed work, and recorded decisions.
