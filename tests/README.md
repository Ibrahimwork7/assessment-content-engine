# Tests

Test suite for the Assessment Content Engine.

## Layout

- `unit/` — fast, isolated tests for individual modules. No network, no database, no filesystem side effects outside temporary directories.
- `integration/` — end-to-end pipeline tests, added in Task 20.

## Running

```bash
uv run pytest
```

Pytest resolves the package from `src/` via the `pythonpath` setting in `pyproject.toml`.
