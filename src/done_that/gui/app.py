import sys
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6 import QtWidgets as QW
from PySide6.QtCore import QLibraryInfo, QLocale, QThread, QTranslator, Signal, Slot

from done_that.app_info import APP_NAME

from .achievement_page import AchievementPage
from .catalog import CatalogWidget
from .focus import KeyboardFocus
from .info_pages import CreditsPage, HowItWorksPage, LicensePage, SettingsPage
from .modal import ModalOverlay
from .status_bar import StatusBar
from .style import THEMES, apply_theme
from .translations import UiTranslations

if TYPE_CHECKING:
    from done_that.core.core import Core


class RecheckThread(QThread):
    def __init__(self, core: "Core", parent: QW.QWidget):
        super().__init__(parent)
        self.core = core

    def run(self):
        self.core.recheck_all_achievements()


class MainWindow(QW.QWidget):
    rebuild_requested = Signal()

    def __init__(self, core: "Core", ui: UiTranslations):
        super().__init__()
        self.core = core
        self.ui = ui
        self.lang_code = ui.language
        self._rebuild_pending = False
        self._recheck_thread: RecheckThread | None = None
        self._keyboard_focus = KeyboardFocus(self)
        self.setWindowTitle(APP_NAME)
        self.setMinimumWidth(640)
        self.resize(1024, 640)
        font = self.font()
        font.setPointSize(10)
        self.setFont(font)
        apply_theme(self, core.profile.theme)

        layers = QW.QStackedLayout(self)
        layers.setStackingMode(QW.QStackedLayout.StackingMode.StackAll)

        self.content = QW.QFrame()
        self.content.setObjectName("mainContent")
        layout = QW.QVBoxLayout(self.content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layers.addWidget(self.content)

        self.modal = ModalOverlay(ui.text("close"))
        self.modal.close_requested.connect(self.close_modal)
        layers.addWidget(self.modal)
        self.modal.hide()

        header = QW.QFrame()
        header.setObjectName("mainHeader")
        menu = QW.QHBoxLayout(header)
        menu.setContentsMargins(28, 16, 28, 16)
        menu.setSpacing(8)
        app_name = QW.QLabel(APP_NAME)
        app_name.setObjectName("appName")
        menu.addWidget(app_name)
        menu.addStretch()
        self.recheck_button = QW.QPushButton(ui.text("recheck_all"))
        self.recheck_button.setProperty("primary", True)
        self.recheck_button.setEnabled(bool(core.achievements))
        self.recheck_button.clicked.connect(self.recheck_all)
        layout.addWidget(header)

        self.menu_button_by_page: dict[QW.QWidget, QW.QPushButton] = {}
        settings = SettingsPage(core, ui)
        settings.language_changed.connect(self.request_rebuild)
        settings.theme_changed.connect(self.apply_current_theme)
        settings.content_changed.connect(self.modal.fit_panel)
        lang_code = self.lang_code
        modal_entries = (
            (
                ui.text("how_it_works"),
                core.how_it_works_title.get_localized_by_code(lang_code),
                HowItWorksPage(
                    core.how_it_works_content.get_localized_by_code(lang_code)
                ),
            ),
            (
                ui.text("credits"),
                None,
                CreditsPage(core, lang_code, ui, self.open_license),
            ),
            (ui.text("settings"), None, settings),
        )
        for label, title, page in modal_entries:
            button = QW.QPushButton(label)
            button.clicked.connect(
                lambda checked=False, page=page, title=title or label: self.open_modal(
                    page, title
                )
            )
            menu.addWidget(button)
            self.menu_button_by_page[page] = button
        menu.addSpacing(8)
        menu.addWidget(self.recheck_button)

        self.catalog = CatalogWidget(core, lang_code, ui)
        self.catalog.achievement_requested.connect(self.open_achievement)
        body = QW.QVBoxLayout()
        body.setContentsMargins(28, 24, 28, 24)
        body.addWidget(self.catalog)
        layout.addLayout(body, 1)
        layout.addWidget(StatusBar(str(core.profile.uid), ui))

    def recheck_all(self):
        self.content.setEnabled(False)
        self.recheck_button.setText(self.ui.text("recheck_running"))
        self._recheck_thread = RecheckThread(self.core, self)
        self._recheck_thread.finished.connect(self.finish_recheck)
        self._recheck_thread.start()

    @Slot()
    def finish_recheck(self):
        thread = self._recheck_thread
        assert thread is not None
        self._recheck_thread = None
        thread.deleteLater()
        self.recheck_button.setText(self.ui.text("recheck_all"))
        self.catalog.refresh_achievements()
        self.content.setEnabled(True)
        self.recheck_button.setFocus()

    def closeEvent(self, event):
        if self._recheck_thread is not None:
            event.ignore()
            return
        super().closeEvent(event)

    def request_rebuild(self):
        self._rebuild_pending = True

    def apply_current_theme(self):
        name = self.core.profile.theme
        apply_theme(self, name)
        self.catalog.set_theme(THEMES[name])

    def open_modal(self, page: QW.QWidget, title: str):
        self.content.setEnabled(False)
        self.modal.show_page(page, title)

    def open_license(self, title: str, path: Path | None):
        self.modal.show_subpage(LicensePage(path, self.ui), title)

    def open_achievement(self, uid: str):
        if self.modal.isVisible():
            return
        achievement = self.core.achievements[uid]
        page = AchievementPage(self.core, achievement, self.lang_code, self.ui)
        page.status_changed.connect(self.catalog.refresh_achievements)
        page.content_changed.connect(self.modal.fit_panel)
        page.license_requested.connect(self.open_license)
        if achievement.game.save_folder is None:
            page.autofill()
        self.open_modal(page, achievement.name.get_localized_by_code(self.lang_code))

    def close_modal(self):
        page = self.modal.close_page()
        if page is None:
            return
        self.content.setEnabled(True)
        if isinstance(page, AchievementPage):
            self.modal.discard_page(page)
            self.catalog.achievement_view.setFocus()
        else:
            self.menu_button_by_page[page].setFocus()
        if self._rebuild_pending:
            self.rebuild_requested.emit()


def run_gui(core: "Core", argv: list[str] | None = None) -> int:
    app = QW.QApplication(sys.argv if argv is None else argv)
    app.setStyle("Fusion")
    qt_translator = QTranslator(app)
    qt_translations_dir = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)

    def build_window() -> MainWindow:
        ui = UiTranslations(core.profile.language)
        app.removeTranslator(qt_translator)
        if qt_translator.load(QLocale(ui.language), "qtbase", "_", qt_translations_dir):
            app.installTranslator(qt_translator)
        new_window = MainWindow(core, ui)
        new_window.rebuild_requested.connect(rebuild_window)
        return new_window

    def rebuild_window() -> None:
        nonlocal window
        old_window = window
        window = build_window()
        window.setGeometry(old_window.geometry())
        window.show()

        old_window.close()
        old_window.deleteLater()

    window = build_window()
    window.show()
    return app.exec()
