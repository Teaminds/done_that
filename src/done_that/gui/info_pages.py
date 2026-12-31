from importlib.metadata import PackageNotFoundError
from math import ceil
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from markdown import markdown
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QEvent, QSignalBlocker, Signal

from done_that.app_info import APP_NAME, read_project_license
from done_that.core.components.profile import THEME_OPTIONS

from .modal import MODAL_CONTENT_GUTTER, ModalScrollArea
from .rich_text import color_links, license_label, make_credits_body
from .style import section_heading

if TYPE_CHECKING:
    from done_that.core.core import Core

    from .translations import UiTranslations


class TextPage(QW.QTextBrowser):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QW.QFrame.Shape.NoFrame)
        self.setViewportMargins(0, 0, MODAL_CONTENT_GUTTER, 0)

    def heightForWidth(self, width: int):
        document = self.document().clone()
        document.setTextWidth(max(1, width - self.viewportMargins().right()))
        return ceil(document.size().height())


class HowItWorksPage(TextPage):
    def __init__(self, content: str):
        super().__init__()
        self._html = markdown(content)
        self.setOpenExternalLinks(True)
        self._update_html()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._update_html()

    def _update_html(self):
        scroll = self.verticalScrollBar()
        position = scroll.value()
        self.setHtml(color_links(self._html, self.palette()))
        scroll.setValue(position)


class LicensePage(TextPage):
    def __init__(self, path: Path | None, ui: "UiTranslations"):
        super().__init__()
        try:
            content = (
                read_project_license()
                if path is None
                else path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, PackageNotFoundError):
            content = ui.text("license_load_error")
        self.setPlainText(content)


class CreditsPage(ModalScrollArea):
    def __init__(
        self,
        core: "Core",
        lang_code: str,
        ui: "UiTranslations",
        open_license: Callable[[str, Path | None], None],
    ):
        sections = []
        for section_key, entries in {"project": [], **core.credits}.items():
            if not entries:
                continue
            if section_key == "project":
                title = ui.text("project")
            else:
                achievement = core.achievements[section_key]
                title = achievement.name.get_localized_by_code(lang_code)
            sections.append((title, entries))

        body = make_credits_body(
            sections,
            lang_code,
            ui,
            open_license,
            footer=license_label({f"{APP_NAME} · MIT License": None}, open_license),
        )
        super().__init__(body)


class SettingsPage(ModalScrollArea):
    language_changed = Signal()
    theme_changed = Signal()
    content_changed = Signal()

    def __init__(self, core: "Core", ui: "UiTranslations"):
        body = QW.QWidget()
        super().__init__(body)
        self.setViewportMargins(0, 0, 0, 0)
        self.core = core
        layout = QW.QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 2)
        layout.setSpacing(12)

        settings = QW.QFormLayout()
        settings.setHorizontalSpacing(16)
        settings.setVerticalSpacing(10)

        self.language_combo = QW.QComboBox()
        for code, name in ui.languages.items():
            self.language_combo.addItem(name, code)
        self._language_index = max(0, self.language_combo.findData(ui.language))
        self.language_combo.setCurrentIndex(self._language_index)
        language_label = section_heading(ui.text("language"))
        language_label.setBuddy(self.language_combo)
        settings.addRow(language_label, self.language_combo)

        self.theme_combo = QW.QComboBox()
        for theme in THEME_OPTIONS:
            self.theme_combo.addItem(ui.text(f"theme_{theme}"), theme)
        self.theme_combo.setCurrentIndex(self.theme_combo.findData(core.profile.theme))
        theme_label = section_heading(ui.text("theme"))
        theme_label.setBuddy(self.theme_combo)
        settings.addRow(theme_label, self.theme_combo)
        layout.addLayout(settings)

        self.language_feedback = QW.QLabel(ui.text("language_save_error"))
        self.language_feedback.setProperty("textRole", "feedback")
        self.language_feedback.setWordWrap(True)
        self.language_feedback.hide()
        layout.addWidget(self.language_feedback)

        self.theme_feedback = QW.QLabel(ui.text("theme_save_error"))
        self.theme_feedback.setProperty("textRole", "feedback")
        self.theme_feedback.setWordWrap(True)
        self.theme_feedback.hide()
        layout.addWidget(self.theme_feedback)
        layout.addStretch()

        self.language_combo.currentIndexChanged.connect(self.update_language)
        self.theme_combo.currentIndexChanged.connect(self.update_theme)

    def update_language(self, index: int):
        if index < 0:
            return

        code = self.language_combo.itemData(index)
        if code == self.core.profile.language:
            return
        try:
            self.core.update_language(code)
        except OSError:
            with QSignalBlocker(self.language_combo):
                self.language_combo.setCurrentIndex(self._language_index)
            self.language_feedback.show()
            self.content_changed.emit()
            return

        self._language_index = index
        self.language_feedback.hide()
        self.content_changed.emit()
        self.language_changed.emit()

    def update_theme(self, index: int):
        if index < 0:
            return

        previous = self.core.profile.theme
        try:
            self.core.update_theme(self.theme_combo.itemData(index))
        except OSError:
            with QSignalBlocker(self.theme_combo):
                self.theme_combo.setCurrentIndex(self.theme_combo.findData(previous))
            self.theme_feedback.show()
        else:
            self.theme_feedback.hide()
            self.theme_changed.emit()
        self.content_changed.emit()
