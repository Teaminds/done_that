from typing import TYPE_CHECKING

from PySide6 import QtGui as QG
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal

from .achievement_card import CARD_SIZE, STATUS_ROLE, AchievementCardDelegate
from .achievement_display import achievement_pixmap, achievement_state, game_is_owned
from .style import THEMES, Theme, section_heading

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
        self.ui = ui

        layout = QW.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        heading = QW.QVBoxLayout()
        heading.setSpacing(4)
        title = QW.QLabel(ui.text("catalog_title"))
        title.setProperty("textRole", "page")
        heading.addWidget(title)
        self.result_count = QW.QLabel()
        self.result_count.setProperty("textRole", "muted")
        heading.addWidget(self.result_count)
        layout.addLayout(heading)

        columns = QW.QHBoxLayout()
        columns.setSpacing(20)
        layout.addLayout(columns, 1)

        filter_panel = QW.QFrame()
        filter_panel.setObjectName("filterPanel")
        filter_panel.setMinimumWidth(222)
        filters = QW.QVBoxLayout(filter_panel)
        filters.setContentsMargins(16, 16, 16, 16)
        filters.setSpacing(10)
        columns.addWidget(filter_panel, 0, Qt.AlignmentFlag.AlignTop)

        self.view_mode = QW.QComboBox()
        self.view_mode.addItem(ui.text("view_grid"), "grid")
        self.view_mode.addItem(ui.text("view_list"), "list")
        view_heading = section_heading(ui.text("view"))
        view_heading.setBuddy(self.view_mode)
        filters.addWidget(view_heading)
        filters.addWidget(self.view_mode)
        filters.addSpacing(4)
        divider = QW.QFrame()
        divider.setObjectName("filterDivider")
        divider.setFixedHeight(1)
        filters.addWidget(divider)
        filters.addSpacing(4)
        filters.addWidget(section_heading(ui.text("show")))
        self.status_filters = {
            state: QW.QCheckBox(ui.text(key))
            for state, key in ACHIEVEMENT_FILTER_KEYS.items()
        }
        for checkbox in self.status_filters.values():
            filters.addWidget(checkbox)
        self.preferences_feedback = QW.QLabel(ui.text("catalog_save_error"))
        self.preferences_feedback.setProperty("textRole", "feedback")
        self.preferences_feedback.setWordWrap(True)
        self.preferences_feedback.hide()
        filters.addWidget(self.preferences_feedback)

        self.achievement_view = QW.QListWidget()
        self.achievement_view.setObjectName("achievementView")
        self.achievement_view.setAccessibleName(title.text())
        self.achievement_view.setFrameShape(QW.QFrame.Shape.NoFrame)
        self.achievement_view.viewport().setAutoFillBackground(False)
        self.achievement_view.setMovement(QW.QListView.Movement.Static)
        self.achievement_view.setResizeMode(QW.QListView.ResizeMode.Adjust)
        self.achievement_view.setMouseTracking(True)
        self.achievement_view.setVerticalScrollMode(
            QW.QListView.ScrollMode.ScrollPerPixel
        )
        self._card_delegate = AchievementCardDelegate(
            self.achievement_view, THEMES[core.profile.theme]
        )
        self.achievement_view.setItemDelegate(self._card_delegate)
        self.results = QW.QStackedWidget()
        self.results.addWidget(self.achievement_view)
        self.empty_state = QW.QFrame()
        self.empty_state.setObjectName("catalogEmpty")
        empty_layout = QW.QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(20, 20, 20, 20)
        empty_message = section_heading(
            ui.text("catalog_no_matches" if core.achievements else "catalog_empty")
        )
        empty_message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_message)
        self.results.addWidget(self.empty_state)
        columns.addWidget(self.results, 1)

        self._rows = []

        for achievement in core.achievements.values():
            name = achievement.name.get_localized_by_code(lang_code)
            item = QW.QListWidgetItem(name)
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

    def set_theme(self, theme: Theme) -> None:
        self._card_delegate.theme = theme
        self.achievement_view.viewport().update()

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
        self.achievement_view.setIconSize(QSize(46, 46) if grid else QSize(36, 36))
        self.achievement_view.setGridSize(CARD_SIZE if grid else QSize())

    def refresh_achievements(self, *, update_icons: bool = True):
        visible = 0
        for item, achievement in self._rows:
            state = achievement_state(achievement, owned=game_is_owned(achievement))
            if update_icons or state != item.data(STATUS_ROLE):
                status = self.ui.text(ACHIEVEMENT_FILTER_KEYS[state])
                item.setIcon(QG.QIcon(achievement_pixmap(achievement, state)))
                item.setData(STATUS_ROLE, state)
                item.setData(Qt.ItemDataRole.AccessibleDescriptionRole, status)
                item.setToolTip(f"{item.text()}\n{status}")
            shown = self.status_filters[state].isChecked()
            item.setHidden(not shown)
            visible += shown
        self.result_count.setText(
            self.ui.text(
                "catalog_count", visible=str(visible), total=str(len(self._rows))
            )
        )
        self.results.setCurrentWidget(
            self.achievement_view if visible else self.empty_state
        )
