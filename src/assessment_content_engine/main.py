"""Uvicorn entry point.

Run locally with (the project uses a src/ layout and is not installed):

    PYTHONPATH=src uv run python -m assessment_content_engine.main

Making the package pip-installable so this runs without PYTHONPATH is a
packaging decision deferred to a later phase.
"""

from __future__ import annotations

import uvicorn

from assessment_content_engine.core import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "assessment_content_engine.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
