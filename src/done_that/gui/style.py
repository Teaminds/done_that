from dataclasses import dataclass
from pathlib import Path

from PySide6 import QtGui as QG
from PySide6 import QtWidgets as QW
from PySide6.QtCore import Qt


CONTROLS = (Path(__file__).resolve().parent / "assets" / "controls").as_posix()


@dataclass(frozen=True)
class Theme:
    background: str
    surface: str
    inset: str
    text: str
    muted: str
    border: str
    control_border: str
    indicator_border: str
    hover: str
    pressed: str
    accent: str
    accent_text: str
    accent_hover: str
    accent_pressed: str
    accent_focus: str
    feedback: str
    visited_link: str
    disabled_text: str
    disabled_surface: str
    overlay: str
    badges: dict[str, tuple[str, str]]


THEMES = {
    "light": Theme(
        background="#f3f6fb",
        surface="#ffffff",
        inset="#f5f7fc",
        text="#19263a",
        muted="#53637a",
        border="#d9e1eb",
        control_border="#bbc8da",
        indicator_border="#8799b4",
        hover="#edf2fb",
        pressed="#e2eafa",
        accent="#304eaa",
        accent_text="#ffffff",
        accent_hover="#274293",
        accent_pressed="#203676",
        accent_focus="#14234e",
        feedback="#a02738",
        visited_link="#664696",
        disabled_text="#69758a",
        disabled_surface="#eef1f6",
        overlay="rgba(20, 33, 54, 124)",
        badges={
            "not_owned": ("#edf1f7", "#43546b"),
            "owned_not_achieved": ("#fff1d7", "#73501a"),
            "achieved": ("#e0f4eb", "#126047"),
        },
    ),
    "dark": Theme(
        background="#111823",
        surface="#1a2535",
        inset="#222f42",
        text="#edf3fc",
        muted="#aebdd2",
        border="#344357",
        control_border="#596d88",
        indicator_border="#8195b0",
        hover="#26364c",
        pressed="#30425c",
        accent="#9bb6ff",
        accent_text="#13213c",
        accent_hover="#b2c7ff",
        accent_pressed="#839ff0",
        accent_focus="#edf3fc",
        feedback="#ff9da7",
        visited_link="#c4a8f4",
        disabled_text="#94a3b8",
        disabled_surface="#263145",
        overlay="rgba(5, 9, 16, 164)",
        badges={
            "not_owned": ("#2c3b50", "#c4d2e6"),
            "owned_not_achieved": ("#46351f", "#ffda99"),
            "achieved": ("#1e3e38", "#9ae4c8"),
        },
    ),
}


def section_heading(text: str) -> QW.QLabel:
    label = QW.QLabel(text)
    label.setProperty("textRole", "section")
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


def apply_theme(window: QW.QWidget, name: str) -> None:
    theme = THEMES[name]
    role = QG.QPalette.ColorRole
    palette = QG.QPalette(QG.QColor(theme.inset), QG.QColor(theme.surface))
    for key, color in {
        role.Base: theme.surface,
        role.AlternateBase: theme.inset,
        role.Text: theme.text,
        role.WindowText: theme.text,
        role.ButtonText: theme.text,
        role.PlaceholderText: theme.muted,
        role.ToolTipBase: theme.inset,
        role.ToolTipText: theme.text,
        role.Link: theme.accent,
        role.LinkVisited: theme.visited_link,
        role.Highlight: theme.accent,
        role.HighlightedText: theme.accent_text,
    }.items():
        palette.setColor(key, QG.QColor(color))
    for key in (role.Text, role.WindowText, role.ButtonText):
        palette.setColor(
            QG.QPalette.ColorGroup.Disabled, key, QG.QColor(theme.disabled_text)
        )
    QW.QApplication.setPalette(palette)
    window.setStyleSheet(window_style(theme, "-dark" if name == "dark" else ""))


def window_style(theme: Theme, icon_suffix: str) -> str:
    return f"""
QFrame#mainContent {{
    background: {theme.background};
}}
QFrame#mainHeader, QFrame#mainFooter {{
    background: {theme.surface};
}}
QFrame#mainHeader {{
    border-bottom: 1px solid {theme.border};
}}
QFrame#mainFooter {{
    border-top: 1px solid {theme.border};
}}
QLabel, QCheckBox, QTextBrowser {{
    color: {theme.text};
}}
QLabel#appName {{
    font-size: 15pt;
    font-weight: 700;
}}
QLabel[textRole="page"] {{
    font-size: 24pt;
    font-weight: 700;
}}
QLabel[textRole="dialog"] {{
    font-size: 17pt;
    font-weight: 700;
}}
QLabel[textRole="section"] {{
    font-size: 11pt;
    font-weight: 700;
}}
QLabel[textRole="muted"],
QFrame#mainFooter QLabel {{
    color: {theme.muted};
}}
QLabel[textRole="feedback"] {{
    color: {theme.feedback};
}}
QWidget#modalOverlay {{
    background: {theme.overlay};
}}
QFrame#filterPanel, QFrame#catalogEmpty, QFrame#modalPanel, QFrame#savePanel {{
    background: {theme.surface};
    border: 1px solid {theme.border};
    border-radius: 12px;
}}
QFrame#modalPanel {{
    border-radius: 16px;
}}
QFrame#savePanel {{
    background: {theme.inset};
}}
QFrame#filterDivider {{
    background: {theme.border};
}}
QListWidget#achievementView, QTextBrowser, QScrollArea#modalScrollArea {{
    background: transparent;
    border: none;
}}
QWidget#modalScrollBody {{
    background: {theme.surface};
}}
QPushButton, QToolButton, QLineEdit, QComboBox {{
    color: {theme.text};
    background: {theme.surface};
    border: 1px solid {theme.control_border};
    border-radius: 7px;
    padding: 6px 12px;
    min-height: 19px;
}}
QToolButton {{
    padding: 5px;
    min-width: 22px;
}}
QComboBox {{
    /* Use the list popup so its viewport fits the styled rows. */
    combobox-popup: 0;
    padding-right: 27px;
}}
QComboBox::drop-down {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 26px;
    border: none;
}}
QComboBox::down-arrow {{
    image: url("{CONTROLS}/chevron{icon_suffix}.png");
    width: 12px;
    height: 12px;
}}
QCheckBox {{
    spacing: 7px;
}}
QCheckBox::indicator {{
    background: {theme.surface};
    border: 1px solid {theme.indicator_border};
    border-radius: 4px;
    width: 14px;
    height: 14px;
}}
QCheckBox::indicator:checked {{
    background: {theme.accent};
    border-color: {theme.accent};
    image: url("{CONTROLS}/check{icon_suffix}.png");
}}
QCheckBox[keyboardFocus="true"]::indicator:focus, QCheckBox::indicator:hover {{
    border-color: {theme.accent_focus};
}}
QCheckBox::indicator:disabled {{
    border-color: {theme.control_border};
    background: {theme.disabled_surface};
}}
QCheckBox::indicator:checked:disabled {{
    background: {theme.indicator_border};
}}
QComboBox QAbstractItemView {{
    color: {theme.text};
    background: {theme.surface};
    selection-background-color: {theme.accent};
    selection-color: {theme.accent_text};
    border: 1px solid {theme.control_border};
}}
QComboBox QAbstractItemView::item {{
    padding: 4px 8px;
}}
QPushButton:hover, QToolButton:hover, QComboBox:hover {{
    background: {theme.hover};
    border-color: {theme.indicator_border};
}}
QPushButton:pressed, QToolButton:pressed, QComboBox:on {{
    background: {theme.pressed};
}}
QPushButton[primary="true"] {{
    background: {theme.accent};
    border-color: {theme.accent};
    color: {theme.accent_text};
    font-weight: 600;
}}
QPushButton[primary="true"]:hover {{
    background: {theme.accent_hover};
}}
QPushButton[primary="true"]:pressed {{
    background: {theme.accent_pressed};
}}
QPushButton[keyboardFocus="true"]:focus, QToolButton[keyboardFocus="true"]:focus,
QLineEdit:focus, QComboBox[keyboardFocus="true"]:focus {{
    border: 2px solid {theme.accent};
    padding: 5px 11px;
}}
QToolButton[keyboardFocus="true"]:focus {{
    padding: 4px;
}}
QComboBox[keyboardFocus="true"]:focus {{
    padding-right: 26px;
}}
QPushButton[primary="true"][keyboardFocus="true"]:focus {{
    border-color: {theme.accent_focus};
}}
QLabel:disabled, QCheckBox:disabled, QPushButton:disabled, QLineEdit:disabled,
QPushButton[primary="true"]:disabled, QComboBox:disabled, QToolButton:disabled {{
    color: {theme.disabled_text};
}}
QPushButton:disabled, QPushButton[primary="true"]:disabled,
QLineEdit:disabled, QComboBox:disabled, QToolButton:disabled {{
    background: {theme.disabled_surface};
    border-color: {theme.border};
}}
QScrollBar {{
    background: transparent;
}}
QScrollBar:vertical {{
    width: 11px;
}}
QScrollBar:horizontal {{
    height: 11px;
}}
QScrollBar::handle {{
    background: {theme.indicator_border};
    border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    min-height: 24px;
}}
QScrollBar::handle:horizontal {{
    min-width: 24px;
}}
QScrollBar::handle:hover {{
    background-color: {theme.muted};
}}
QScrollBar::sub-line:vertical, QScrollBar::add-line:vertical {{
    height: 0;
}}
QScrollBar::sub-line:horizontal, QScrollBar::add-line:horizontal {{
    width: 0;
}}
QScrollBar::sub-page, QScrollBar::add-page {{
    background: transparent;
}}
"""
