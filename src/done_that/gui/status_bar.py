from html import escape
from typing import TYPE_CHECKING

from PySide6 import QtWidgets as QW
from PySide6.QtCore import Qt

from done_that.app_info import read_app_info

if TYPE_CHECKING:
    from .translations import UiTranslations


class StatusBar(QW.QWidget):
    def __init__(self, profile_id: str, ui: "UiTranslations"):
        super().__init__()
        row = QW.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)

        profile_label = QW.QLabel(ui.text("profile_id", id=profile_id))
        profile_label.setTextFormat(Qt.TextFormat.PlainText)
        profile_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        row.addWidget(profile_label)
        row.addStretch()

        version, homepage = read_app_info()
        if version is None:
            return

        version_label = QW.QLabel(version)
        version_label.setTextFormat(Qt.TextFormat.PlainText)
        version_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        version_description = ui.text("app_version", version=version)
        version_label.setToolTip(version_description)
        version_label.setAccessibleName(version_description)

        if homepage:
            version_label.setTextFormat(Qt.TextFormat.RichText)
            version_label.setText(f'<a href="{escape(homepage)}">{escape(version)}</a>')
            version_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextBrowserInteraction
            )
            version_label.setOpenExternalLinks(True)

        row.addWidget(version_label)
