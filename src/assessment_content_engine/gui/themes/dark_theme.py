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
        QWidget#SudokuBoard {{
            background: {PALETTE.border};
            border: 3px solid {PALETTE.border};
            border-radius: 14px;
        }}
        QLineEdit[fixed="true"] {{
            min-width: 58px;
            max-width: 58px;
            min-height: 58px;
            max-height: 58px;
            background: #dce8ff;
            color: #06111f;
            font-size: 24px;
            font-weight: 900;
        }}
        QLineEdit[fixed="false"] {{
            min-width: 58px;
            max-width: 58px;
            min-height: 58px;
            max-height: 58px;
            background: #f8fbff;
            color: #07111f;
            font-size: 24px;
            font-weight: 800;
        }}
        QLineEdit[selected="true"] {{
            background: #bcd4ff;
            border: 3px solid {PALETTE.sudoku};
        }}
        QLineEdit[related="true"] {{
            background: #e8f0ff;
        }}
        QLineEdit[conflict="true"] {{
            background: #fecdd3;
            color: #7f1d1d;
        }}
        QLineEdit[completed="true"] {{
            background: #bbf7d0;
            color: #052e16;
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
            background: {PALETTE.border_soft};
            border: 3px solid {PALETTE.border_soft};
            border-radius: 14px;
        }}
        QLineEdit#CrosswordCell {{
            min-width: 38px;
            max-width: 38px;
            min-height: 38px;
            max-height: 38px;
            border-radius: 2px;
            border: 1px solid {PALETTE.border_soft};
            font-size: 18px;
            font-weight: 900;
        }}
        QLineEdit#CrosswordCell[black="true"] {{
            background: #050816;
            border-color: #050816;
            color: #050816;
        }}
        QLineEdit#CrosswordCell[black="false"] {{
            background: #f8fbff;
            color: #07111f;
        }}
        QLineEdit#CrosswordCell[highlighted="true"] {{
            background: #fef3c7;
        }}
        QLineEdit#CrosswordCell[selected="true"] {{
            background: #fde68a;
            border: 3px solid {PALETTE.crossword};
        }}
        QLineEdit#CrosswordCell[conflict="true"] {{
            background: #fecdd3;
            color: #7f1d1d;
        }}
        QLineEdit#CrosswordCell[completed="true"] {{
            background: #bbf7d0;
            color: #052e16;
        }}
        QLabel[activeClue="true"] {{
            color: {PALETTE.crossword};
            font-weight: 900;
        }}
        QLabel[completedClue="true"] {{
            color: {PALETTE.success};
        }}
        """
    )
