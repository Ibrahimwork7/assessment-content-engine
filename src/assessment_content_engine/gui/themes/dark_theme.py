"""Dark commercial game theme for the PySide6 GUI."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True, slots=True)
class Palette:
    """Design tokens for the desktop GUI."""

    midnight: str = "#07111f"
    midnight_end: str = "#101827"
    ink: str = "#0b1020"
    glass: str = "rgba(22, 30, 46, 215)"
    glass_hover: str = "rgba(37, 49, 73, 230)"
    surface: str = "#151d2c"
    surface_elevated: str = "#202a3f"
    surface_hover: str = "#2d3954"
    border: str = "#53617b"
    border_soft: str = "#2d3850"
    text: str = "#f8fafc"
    muted_text: str = "#bfcae0"
    accent: str = "#5b8cff"
    accent_hover: str = "#7aa2ff"
    sudoku: str = "#5b8cff"
    crossword: str = "#f4b860"
    word_search: str = "#36d399"
    success: str = "#22c55e"
    danger: str = "#fb7185"


PALETTE = Palette()


def apply_dark_theme(application: QApplication) -> None:
    """Apply the application-wide visual system."""
    application.setFont(QFont("Segoe UI", 11))
    application.setStyleSheet(
        f"""
        QWidget {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 {PALETTE.midnight},
                stop: 0.52 {PALETTE.ink},
                stop: 1 {PALETTE.midnight_end}
            );
            color: {PALETTE.text};
            font-family: "Segoe UI";
            letter-spacing: 0;
        }}
        QWidget#GradientBackground {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 {PALETTE.midnight},
                stop: 0.46 {PALETTE.ink},
                stop: 1 {PALETTE.midnight_end}
            );
        }}
        QFrame#PagePanel {{
            background: {PALETTE.glass};
            border: 1px solid {PALETTE.border_soft};
            border-radius: 8px;
        }}
        QFrame#GlassCard {{
            background: {PALETTE.glass};
            border: 1px solid {PALETTE.border_soft};
            border-radius: 14px;
        }}
        QFrame#GlassCard:hover {{
            background: {PALETTE.glass_hover};
            border-color: {PALETTE.border};
        }}
        QLabel {{
            background: transparent;
        }}
        QLabel#HeroTitle {{
            font-size: 52px;
            font-weight: 800;
        }}
        QLabel#HeroKicker {{
            color: {PALETTE.accent_hover};
            font-size: 13px;
            font-weight: 800;
            text-transform: uppercase;
        }}
        QLabel#ScreenTitle {{
            font-size: 34px;
            font-weight: 800;
        }}
        QLabel#SectionTitle {{
            font-size: 23px;
            font-weight: 800;
        }}
        QLabel#Muted {{
            color: {PALETTE.muted_text};
            font-size: 15px;
            line-height: 1.35;
        }}
        QLabel#Badge {{
            min-width: 52px;
            max-width: 52px;
            min-height: 52px;
            max-height: 52px;
            border-radius: 12px;
            background: {PALETTE.surface_elevated};
            color: {PALETTE.text};
            font-size: 24px;
            font-weight: 900;
            qproperty-alignment: AlignCenter;
        }}
        QPushButton {{
            min-height: 48px;
            border-radius: 14px;
            padding: 11px 22px;
            border: 1px solid {PALETTE.border_soft};
            background: {PALETTE.surface_elevated};
            color: {PALETTE.text};
            font-weight: 800;
        }}
        QPushButton:hover {{
            background: {PALETTE.surface_hover};
            border-color: {PALETTE.border};
        }}
        QPushButton:pressed {{
            background: {PALETTE.surface};
        }}
        QPushButton[variant="primary"] {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 0,
                stop: 0 {PALETTE.accent},
                stop: 1 {PALETTE.accent_hover}
            );
            border-color: {PALETTE.accent};
            color: white;
        }}
        QPushButton[variant="primary"]:hover {{
            background: {PALETTE.accent_hover};
            border-color: {PALETTE.accent_hover};
        }}
        QPushButton[variant="ghost"] {{
            background: {PALETTE.glass};
            border-color: {PALETTE.border_soft};
        }}
        QFrame#Card {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 {PALETTE.surface_elevated},
                stop: 1 {PALETTE.surface}
            );
            border: 1px solid {PALETTE.border_soft};
            border-radius: 16px;
        }}
        QFrame#Card:hover {{
            background: {PALETTE.surface_hover};
            border-color: {PALETTE.border};
        }}
        QFrame#Card[accent="sudoku"] QLabel#Badge {{
            color: {PALETTE.sudoku};
        }}
        QFrame#Card[accent="crossword"] QLabel#Badge {{
            color: {PALETTE.crossword};
        }}
        QFrame#Card[accent="word_search"] QLabel#Badge {{
            color: {PALETTE.word_search};
        }}
        QFrame#Card[accent="sudoku"]:hover {{
            border-color: {PALETTE.sudoku};
        }}
        QFrame#Card[accent="crossword"]:hover {{
            border-color: {PALETTE.crossword};
        }}
        QFrame#Card[accent="word_search"]:hover {{
            border-color: {PALETTE.word_search};
        }}
        QFrame#Card[accent="default"]:hover {{
            border-color: {PALETTE.accent};
        }}
        QFrame#MetricCard {{
            background: {PALETTE.surface};
            border: 1px solid {PALETTE.border_soft};
            border-radius: 8px;
        }}
        QLineEdit, QComboBox {{
            min-height: 46px;
            border-radius: 14px;
            border: 1px solid {PALETTE.border_soft};
            background: {PALETTE.surface_elevated};
            color: {PALETTE.text};
            padding: 8px 12px;
            selection-background-color: {PALETTE.accent};
        }}
        QLineEdit:focus, QComboBox:focus {{
            border-color: {PALETTE.accent};
        }}
        QProgressBar#LoadingIndicator {{
            min-height: 8px;
            max-height: 8px;
            border-radius: 4px;
            background: {PALETTE.border_soft};
            border: 0;
        }}
        QProgressBar#LoadingIndicator::chunk {{
            border-radius: 4px;
            background: {PALETTE.accent};
        }}
        QWidget#SudokuScreen {{
            background: #f8fbff;
            color: #263d5c;
        }}
        QWidget#SudokuScreen QWidget {{
            background: transparent;
            color: #263d5c;
        }}
        QWidget#SudokuScreen QLabel#Muted {{
            color: #7b8ba3;
        }}
        QWidget#SudokuScreen QLabel#SectionTitle {{
            color: #263d5c;
            font-size: 16px;
            font-weight: 900;
        }}
        QWidget#SudokuScreen QLabel#ScreenTitle {{
            color: #263d5c;
        }}
        QWidget#SudokuBoardColumn {{
            background: transparent;
        }}
        QWidget#SudokuSidePanel {{
            background: transparent;
        }}
        QWidget#SudokuDifficultyBar {{
            background: transparent;
        }}
        QLabel#SudokuDifficultyLabel {{
            color: #8b9bb3;
            font-size: 15px;
            font-weight: 800;
        }}
        QPushButton#SudokuDifficultyButton {{
            min-width: 0;
            min-height: 30px;
            border: 0;
            border-radius: 6px;
            padding: 4px 6px;
            background: transparent;
            color: #68778e;
            font-size: 15px;
            font-weight: 800;
        }}
        QPushButton#SudokuDifficultyButton:hover {{
            color: #315cad;
            background: #eef4ff;
        }}
        QPushButton#SudokuDifficultyButton[activeDifficulty="true"] {{
            color: #285bb8;
            background: #e6efff;
        }}
        QPushButton#SudokuToolButton {{
            min-width: 76px;
            max-width: 76px;
            min-height: 76px;
            max-height: 76px;
            border-radius: 38px;
            background: #e9eef6;
            color: #2d5dbd;
            border: 0;
            font-size: 13px;
            font-weight: 900;
        }}
        QPushButton#SudokuToolButton:hover {{
            background: #dbe7fb;
        }}
        QPushButton#SudokuToolButton:checked {{
            background: #e7efff;
            border: 2px solid #2d5dbd;
        }}
        QPushButton#SudokuNumberButton {{
            min-width: 92px;
            min-height: 70px;
            border-radius: 6px;
            background: #e9eef6;
            color: #2d5dbd;
            border: 0;
            font-size: 38px;
            font-weight: 400;
        }}
        QPushButton#SudokuNumberButton:hover {{
            background: #dbe7fb;
        }}
        QPushButton#SudokuNewGameButton {{
            min-height: 60px;
            border-radius: 6px;
            background: #5f7fc5;
            color: white;
            font-size: 18px;
            font-weight: 900;
        }}
        QWidget#SudokuResultPanel {{
            background: #f8fbff;
            border-radius: 6px;
        }}
        QWidget#SudokuBoard {{
            background: #2f4668;
            border: 2px solid #2f4668;
            border-radius: 2px;
        }}
        QLineEdit#SudokuCell {{
            min-width: 64px;
            max-width: 64px;
            min-height: 64px;
            max-height: 64px;
            border-radius: 0;
            border: 1px solid #bdc8d8;
            font-size: 28px;
        }}
        QLineEdit#SudokuCell[boxRight="true"] {{
            border-right: 3px solid #2f4668;
        }}
        QLineEdit#SudokuCell[boxBottom="true"] {{
            border-bottom: 3px solid #2f4668;
        }}
        QLineEdit#SudokuCell[fixed="true"] {{
            background: #dce8ff;
            color: #06111f;
            font-weight: 900;
        }}
        QLineEdit#SudokuCell[fixed="false"] {{
            background: #f8fbff;
            color: #07111f;
            font-weight: 500;
        }}
        QLineEdit#SudokuCell[related="true"] {{
            background: #e7f0fb;
        }}
        QLineEdit#SudokuCell[matching="true"] {{
            background: #c9ddff;
            color: #173f8f;
            font-weight: 900;
        }}
        QLineEdit#SudokuCell[selected="true"] {{
            background: #b9dcff;
            border: 2px solid #2d5dbd;
        }}
        QLineEdit#SudokuCell[conflict="true"] {{
            background: #fecdd3;
            color: #7f1d1d;
        }}
        QLineEdit#SudokuCell[completed="true"] {{
            background: #bbf7d0;
            color: #052e16;
        }}
        QWidget#SudokuScreen QWidget#SudokuNotesOverlay {{
            background: transparent;
        }}
        QWidget#SudokuScreen QLabel#SudokuNote {{
            color: #5b7099;
            font-size: 12px;
            font-weight: 700;
            background: transparent;
        }}
        QWidget#WordSearchGrid {{
            background: {PALETTE.border};
            border: 3px solid {PALETTE.border};
            border-radius: 14px;
        }}
        QLabel#WordSearchCell {{
            background: #f8fbff;
            color: #07111f;
            font-size: 22px;
            font-weight: 900;
            border-radius: 6px;
        }}
        QLabel#WordSearchCell[selected="true"] {{
            background: #bcd4ff;
            color: #06111f;
        }}
        QLabel#WordSearchCell[found="true"] {{
            background: #bbf7d0;
            color: #052e16;
        }}
        QLabel#WordSearchCell[invalid="true"] {{
            background: #fecdd3;
            color: #7f1d1d;
        }}
        QWidget#CrosswordBoard {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 #12203a,
                stop: 1 #0c1526
            );
            border: 3px solid #1d2c49;
            border-radius: 8px;
        }}
        QScrollArea#CrosswordBoardViewport {{
            background: transparent;
            border: 0;
        }}
        QScrollArea#CrosswordBoardViewport QWidget#qt_scrollarea_viewport {{
            background: transparent;
        }}
        QLineEdit#CrosswordCell {{
            border-radius: 2px;
            border: 1px solid #26324c;
            font-weight: 800;
        }}
        QLineEdit#CrosswordCell[black="false"] {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #243350,
                stop: 1 #1a2740
            );
            color: #eef4ff;
        }}
        QLineEdit#CrosswordCell[highlighted="true"] {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #33508f,
                stop: 1 #294173
            );
            color: #f4f8ff;
        }}
        QLineEdit#CrosswordCell[completed="true"] {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #1f5138,
                stop: 1 #163b27
            );
            color: #c9f5da;
        }}
        QLineEdit#CrosswordCell[selected="true"] {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #5385e6,
                stop: 1 #4066c0
            );
            border: 2px solid {PALETTE.accent_hover};
            color: #ffffff;
        }}
        QLineEdit#CrosswordCell[conflict="true"] {{
            background: #5b2130;
            color: #ffd9df;
        }}
        QLineEdit#CrosswordCell[black="true"] {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 #0a0f1c,
                stop: 1 #05070f
            );
            border-color: #05070f;
            color: #05070f;
        }}
        QLabel#CrosswordNumber {{
            color: #a6b7db;
            font-size: 8px;
            font-weight: 800;
            background: transparent;
        }}
        QScrollArea#CrosswordCluePanel {{
            background: transparent;
            border: 0;
        }}
        QWidget#CrosswordClueContainer {{
            background: transparent;
        }}
        QLabel#CrosswordClue {{
            color: {PALETTE.muted_text};
            font-size: 15px;
            padding: 9px 11px;
            border-radius: 6px;
            line-height: 1.3;
        }}
        QLabel#CrosswordClue[completedClue="true"] {{
            color: #b8efcc;
            background: #153b2a;
            border-left: 3px solid {PALETTE.success};
        }}
        QLabel#CrosswordClue[activeClue="true"] {{
            color: #ffffff;
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 0,
                stop: 0 #2f4a86,
                stop: 1 #26406f
            );
            font-weight: 800;
            border-left: 3px solid #78a6ff;
        }}
        """
    )
