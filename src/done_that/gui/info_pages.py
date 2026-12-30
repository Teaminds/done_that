from importlib.metadata import PackageNotFoundError
from math import ceil
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from markdown import markdown
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QSignalBlocker, Signal

from done_that.app_info import APP_NAME, read_project_license

from .modal import ModalScrollArea
from .rich_text import license_label, make_credits_body

if TYPE_CHECKING:
    from done_that.core.core import Core

    from .translations import UiTranslations


class TextPage(QW.QTextBrowser):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QW.QFrame.Shape.NoFrame)

    def heightForWidth(self, width: int):
        document = self.document().clone()
        document.setTextWidth(width)
        return ceil(document.size().height())


class HowItWorksPage(TextPage):
    def __init__(self, content: str):
        super().__init__()
        self.setOpenExternalLinks(True)
        self.setHtml(markdown(content))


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
    content_changed = Signal()

    def __init__(self, core: "Core", ui: "UiTranslations"):
        body = QW.QWidget()
        super().__init__(body)
        self.core = core
        layout = QW.QVBoxLayout(body)

        settings = QW.QFormLayout()

        self.language_combo = QW.QComboBox()
        for code, name in ui.languages.items():
            self.language_combo.addItem(name, code)
        self._language_index = max(0, self.language_combo.findData(ui.language))
        self.language_combo.setCurrentIndex(self._language_index)
        settings.addRow(ui.text("language"), self.language_combo)
        layout.addLayout(settings)

        self.language_feedback = QW.QLabel(ui.text("language_save_error"))
        self.language_feedback.setWordWrap(True)
        self.language_feedback.hide()
        layout.addWidget(self.language_feedback)
        layout.addStretch()

        self.language_combo.currentIndexChanged.connect(self.update_language)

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
