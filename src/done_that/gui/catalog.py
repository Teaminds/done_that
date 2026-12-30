from typing import TYPE_CHECKING

from PySide6 import QtGui as QG
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal

from .achievement_display import achievement_pixmap, achievement_state, game_is_owned

if TYPE_CHECKING:
    from done_that.core.core import Core

    from .translations import UiTranslations


ACHIEVEMENT_FILTER_KEYS = {
    "not_owned": "not_owned",
    "owned_not_achieved": "owned_not_achieved",
    "achieved": "earned",
}


class CatalogWidget(QW.QWidget):
    achievement_requested = Signal(str)

    def __init__(self, core: "Core", lang_code: str, ui: "UiTranslations", parent=None):
        super().__init__(parent)
        self.core = core

        layout = QW.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        filters = QW.QVBoxLayout()
        layout.addLayout(filters)

        self.view_mode = QW.QComboBox()
        self.view_mode.addItem(ui.text("view_grid"), "grid")
        self.view_mode.addItem(ui.text("view_list"), "list")
        filters.addWidget(QW.QLabel(ui.text("view")))
        filters.addWidget(self.view_mode)
        filters.addWidget(QW.QLabel(ui.text("show")))
        self.status_filters = {
            state: QW.QCheckBox(ui.text(key))
            for state, key in ACHIEVEMENT_FILTER_KEYS.items()
        }
        for checkbox in self.status_filters.values():
            filters.addWidget(checkbox)
        self.preferences_feedback = QW.QLabel(ui.text("catalog_save_error"))
        self.preferences_feedback.setWordWrap(True)
        self.preferences_feedback.hide()
        filters.addWidget(self.preferences_feedback)
        filters.addStretch()

        self.achievement_view = QW.QListWidget()
        self.achievement_view.setMovement(QW.QListView.Movement.Static)
        self.achievement_view.setResizeMode(QW.QListView.ResizeMode.Adjust)
        layout.addWidget(self.achievement_view, 1)

        self._rows = []

        for achievement in core.achievements.values():
            title = achievement.name.get_localized_by_code(lang_code)
            item = QW.QListWidgetItem(title)
            item.setData(Qt.ItemDataRole.UserRole, achievement.uid)
            self.achievement_view.addItem(item)
            self._rows.append((item, achievement))

        self.achievement_view.itemClicked.connect(self.request_achievement)
        self.achievement_view.itemActivated.connect(self.request_achievement)
        self.load_preferences()
        self.view_mode.currentIndexChanged.connect(self.save_preferences)
        for checkbox in self.status_filters.values():
            checkbox.toggled.connect(self.save_preferences)

        self.update_view()
        self.refresh_achievements()

    def request_achievement(self, item):
        self.achievement_requested.emit(item.data(Qt.ItemDataRole.UserRole))

    def load_preferences(self):
        profile = self.core.profile
        with QSignalBlocker(self.view_mode):
            self.view_mode.setCurrentIndex(
                self.view_mode.findData(profile.catalog_view)
            )
        for state, checkbox in self.status_filters.items():
            with QSignalBlocker(checkbox):
                checkbox.setChecked(state not in profile.hidden_achievement_states)

    def save_preferences(self):
        hidden_states = {
            state
            for state, checkbox in self.status_filters.items()
            if not checkbox.isChecked()
        }
        try:
            self.core.update_catalog_preferences(
                self.view_mode.currentData(), hidden_states
            )
        except OSError:
            self.load_preferences()
            self.preferences_feedback.show()
            return

        self.preferences_feedback.hide()
        self.update_view()
        self.refresh_achievements(update_icons=False)

    def update_view(self):
        grid = self.view_mode.currentData() == "grid"
        mode = (
            QW.QListView.ViewMode.IconMode if grid else QW.QListView.ViewMode.ListMode
        )
        self.achievement_view.setViewMode(mode)
        self.achievement_view.setWrapping(grid)
        self.achievement_view.setIconSize(QSize(56, 56) if grid else QSize(28, 28))
        self.achievement_view.setGridSize(QSize(176, 96) if grid else QSize())

    def refresh_achievements(self, *, update_icons: bool = True):
        for item, achievement in self._rows:
            state = achievement_state(achievement, owned=game_is_owned(achievement))
            if update_icons:
                item.setIcon(QG.QIcon(achievement_pixmap(achievement, state)))
            item.setHidden(not self.status_filters[state].isChecked())
