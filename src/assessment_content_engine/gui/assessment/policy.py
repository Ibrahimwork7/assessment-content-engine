"""Assessment execution policies."""

from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.gui.assessment.models import AssessmentMode


@dataclass(frozen=True, slots=True)
class AssessmentPolicy:
    """Capabilities allowed by one assessment execution mode."""

    allow_pause: bool
    allow_minimize: bool
    allow_focus_loss: bool
    auto_submit: bool


_PRACTICE_POLICY = AssessmentPolicy(True, True, True, False)
_ASSESSMENT_POLICY = AssessmentPolicy(False, False, False, True)


def policy_for_mode(mode: AssessmentMode) -> AssessmentPolicy:
    """Return the immutable policy for ``mode``."""
    return _ASSESSMENT_POLICY if mode is AssessmentMode.ASSESSMENT else _PRACTICE_POLICY
