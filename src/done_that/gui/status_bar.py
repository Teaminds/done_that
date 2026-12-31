from html import escape
from typing import TYPE_CHECKING

from PySide6 import QtWidgets as QW
from PySide6.QtCore import Qt

from done_that.app_info import read_app_info

from .rich_text import RichTextLabel

if TYPE_CHECKING:
    from .translations import UiTranslations


class StatusBar(QW.QFrame):
    def __init__(self, profile_id: str, ui: "UiTranslations"):
        super().__init__()
        self.setObjectName("mainFooter")
        row = QW.QHBoxLayout(self)
        row.setContentsMargins(28, 9, 28, 9)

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

        if homepage:
            version_label = RichTextLabel(
                f'<a href="{escape(homepage)}">{escape(version)}</a>', wrap=False
            )
            version_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextBrowserInteraction
            )
            version_label.setOpenExternalLinks(True)
        else:
            version_label = QW.QLabel(version)
            version_label.setTextFormat(Qt.TextFormat.PlainText)
            version_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
        version_description = ui.text("app_version", version=version)
        version_label.setToolTip(version_description)
        version_label.setAccessibleName(version_description)
        row.addWidget(version_label)
