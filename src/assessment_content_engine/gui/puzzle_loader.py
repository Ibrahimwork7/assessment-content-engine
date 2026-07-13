"""Background puzzle loading for responsive GUI transitions."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.puzzle_engine import Game


class PuzzleLoadThread(QThread):
    """Generate one puzzle without blocking the Qt event loop."""

    loaded = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        service: PuzzleService,
        game: Game,
        difficulty: Difficulty,
        user_id: str,
    ) -> None:
        super().__init__()
        self._service = service
        self._game = game
        self._difficulty = difficulty
        self._user_id = user_id

    def run(self) -> None:
        """Load one puzzle and report the result to the GUI thread."""
        try:
            puzzle = self._service.next_puzzle(
                self._game,
                self._difficulty,
                self._user_id,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
            return
        self.loaded.emit(puzzle)
