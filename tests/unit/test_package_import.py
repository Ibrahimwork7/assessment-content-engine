"""Verify the package skeleton imports cleanly."""

import assessment_content_engine


def test_package_imports_and_reports_version() -> None:
    assert assessment_content_engine.__version__ == "0.1.0"
