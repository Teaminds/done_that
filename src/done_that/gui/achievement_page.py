from pathlib import Path
from typing import TYPE_CHECKING

from PySide6 import QtWidgets as QW
from PySide6.QtCore import Qt, Signal

from .achievement_display import achievement_pixmap, achievement_state
from .modal import ModalScrollArea
from .rich_text import make_credits_body, markdown_label

if TYPE_CHECKING:
    from done_that.core.components.achievement import Achievement
    from done_that.core.components.product import Product
    from done_that.core.core import Core

    from .translations import UiTranslations


class AchievementPage(ModalScrollArea):
    status_changed = Signal()
    content_changed = Signal()
    license_requested = Signal(str, object)

    def __init__(
        self,
        core: "Core",
        achievement: "Achievement",
        lang_code: str,
        ui: "UiTranslations",
    ):
        body = QW.QWidget()
        super().__init__(body)
        self.core = core
        self.achievement = achievement
        self.lang_code = lang_code
        self.ui = ui

        layout = QW.QVBoxLayout(body)
        layout.setSpacing(10)
        layout.addLayout(self._make_overview())
        self._add_save_controls(layout)

        game = achievement.game
        if game.description is not None:
            game_description = QW.QVBoxLayout()
            game_description.addWidget(QW.QLabel(ui.text("game_description")))
            game_description.addWidget(
                markdown_label(game.description.get_localized_by_code(lang_code))
            )
            layout.addLayout(game_description)

        layout.addWidget(self.make_products_section())

        self.spoiler_button = QW.QPushButton()
        self.spoiler_button.setCheckable(True)
        instructions = achievement.unlock_instructions
        self.instructions = markdown_label(
            instructions.get_localized_by_code(lang_code) if instructions else ""
        )
        layout.addWidget(self.spoiler_button, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.instructions)
        self.spoiler_button.setVisible(instructions is not None)
        self.toggle_instructions(False)
        self.spoiler_button.toggled.connect(self.toggle_instructions)

        credits_heading = ui.text("credits")
        if achievement.contributions:
            credits = make_credits_body(
                [(credits_heading, achievement.contributions)],
                lang_code,
                ui,
                self.license_requested.emit,
            )
            credits.layout().setContentsMargins(0, 0, 0, 0)  # type: ignore
            layout.addWidget(credits)
        else:
            layout.addWidget(QW.QLabel(credits_heading))
            layout.addWidget(QW.QLabel(ui.text("no_credits")))
        layout.addStretch()

        if game.save_folder is not None:
            self.path_input.setText(str(game.save_folder))
        self.update_status()

    def _make_overview(self) -> QW.QHBoxLayout:
        achievement = self.achievement
        lang_code = self.lang_code
        overview = QW.QHBoxLayout()
        self.image = QW.QLabel()
        self.image.setFixedSize(72, 72)
        self.image.setFrameShape(QW.QFrame.Shape.StyledPanel)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        overview.addWidget(self.image, 0, Qt.AlignmentFlag.AlignTop)
        summary = QW.QVBoxLayout()
        summary.addWidget(
            markdown_label(achievement.description.get_localized_by_code(lang_code))
        )
        game = achievement.game
        game_label = QW.QLabel(
            self.ui.text(
                "game",
                name=game.name.get_localized_by_code(lang_code),
                year=str(game.year),
            )
        )
        game_label.setTextFormat(Qt.TextFormat.PlainText)
        game_label.setWordWrap(True)
        summary.addWidget(game_label)
        self.ownership_status = QW.QLabel()
        summary.addWidget(self.ownership_status)
        overview.addLayout(summary, 1)
        return overview

    def _add_save_controls(self, layout: QW.QVBoxLayout):
        folder_label = QW.QLabel(self.ui.text("save_folder"))
        self.path_input = QW.QLineEdit()
        folder_label.setBuddy(self.path_input)
        browse_button = QW.QPushButton(self.ui.text("browse"))
        autofill_button = QW.QPushButton(self.ui.text("autofill"))
        path_row = QW.QHBoxLayout()
        path_row.addWidget(self.path_input, 1)
        path_row.addWidget(browse_button)
        path_row.addWidget(autofill_button)
        layout.addWidget(folder_label)
        layout.addLayout(path_row)

        self.feedback = QW.QLabel()
        self.feedback.setWordWrap(True)
        self.feedback.setTextFormat(Qt.TextFormat.PlainText)
        self.feedback.hide()
        layout.addWidget(self.feedback)

        status_row = QW.QHBoxLayout()
        self.status = QW.QLabel()
        check_button = QW.QPushButton(self.ui.text("check"))
        status_row.addWidget(self.status)
        status_row.addWidget(check_button)
        status_row.addStretch()
        layout.addLayout(status_row)

        self.path_input.editingFinished.connect(self.save_folder)
        browse_button.clicked.connect(self.browse_for_folder)
        autofill_button.clicked.connect(lambda: self.autofill(force=True))
        check_button.clicked.connect(self.check_achievement)

    def make_products_section(self) -> QW.QWidget:
        section = QW.QWidget()
        layout = QW.QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QW.QLabel(self.ui.text("products")))
        self.product_checkboxes: dict["Product", QW.QCheckBox] = {}
        products = sorted(
            self.achievement.game.products, key=lambda product: product.uid
        )
        for product in products:
            name = product.name.get_localized_by_code(self.lang_code)
            platform = product.platform.platform_name
            product_text = self.ui.text(
                "product", name=name, platform=self.ui.platform_name(platform)
            )
            label = QW.QLabel(product_text)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            checkbox = QW.QCheckBox(self.ui.text("product_owned"))
            checkbox.setEnabled(platform == "local")
            checkbox.setAccessibleName(
                self.ui.text("product_owned_accessible", product=product_text)
            )
            checkbox.clicked.connect(
                lambda owned, product=product: self.set_product_owned(product, owned)
            )
            self.product_checkboxes[product] = checkbox

            row = QW.QHBoxLayout()
            row.addWidget(label, 1)
            row.addWidget(checkbox)
            layout.addLayout(row)

        self.ownership_feedback = QW.QLabel()
        self.ownership_feedback.setWordWrap(True)
        self.ownership_feedback.hide()
        layout.addWidget(self.ownership_feedback)
        return section

    def set_product_owned(self, product: "Product", owned: bool):
        message = ""
        try:
            self.core.set_local_product_ownership(product.uid, owned)
        except OSError:
            message = self.ui.text("ownership_save_error")
        self.ownership_feedback.setText(message)
        self.ownership_feedback.setVisible(bool(message))
        self.update_status()
        self.content_changed.emit()

    def show_feedback(self, message: str):
        self.feedback.setText(message)
        self.feedback.setVisible(bool(message))
        self.content_changed.emit()

    def save_folder(self) -> bool:
        text = self.path_input.text()
        if not text.strip():
            self.show_feedback(self.ui.text("choose_save_folder_required"))
            return False
        try:
            valid = self.core.game_set_save_folder(
                self.achievement.game.uid, Path(text)
            )
        except (OSError, ValueError):
            self.show_feedback(self.ui.text("invalid_save_folder"))
            return False
        if not valid:
            self.show_feedback(self.ui.text("no_game_saves"))
            return False
        self.update_status()
        self.show_feedback("")
        return True

    def browse_for_folder(self):
        folder = QW.QFileDialog.getExistingDirectory(
            self,
            self.ui.text("choose_save_folder"),
            self.path_input.text(),
        )
        if folder:
            self.path_input.setText(folder)
            self.save_folder()

    def autofill(self, *, force: bool = False):
        try:
            folder = self.core.game_autofill_game_save_path(
                self.achievement.game.uid, force=force
            )
        except (OSError, ValueError):
            self.show_feedback(self.ui.text("invalid_detected_folder"))
            return
        if folder is not None:
            self.path_input.setText(str(folder))
            self.update_status()
            self.show_feedback("")
        elif force:
            self.show_feedback(self.ui.text("no_save_folder_found"))

    def check_achievement(self):
        if not self.save_folder():
            return
        try:
            self.core.evaluate_achievement(self.achievement.uid)
        except (OSError, RuntimeError, ValueError):
            self.show_feedback(self.ui.text("check_error"))
        self.update_status()

    def update_status(self):
        for product, checkbox in self.product_checkboxes.items():
            checkbox.setChecked(product.check_ownership())
        owned = any(
            checkbox.isChecked() for checkbox in self.product_checkboxes.values()
        )
        ownership_status = self.ui.text("game_owned" if owned else "game_not_owned")
        self.ownership_status.setText(ownership_status)
        if self.achievement.done:
            status = self.ui.text("earned")
            image_status = status
        else:
            status = self.ui.text("not_earned")
            image_status = (
                self.ui.text("game_owned_not_earned") if owned else ownership_status
            )
        self.status.setText(self.ui.text("status", status=status))
        pixmap = achievement_pixmap(
            self.achievement, achievement_state(self.achievement, owned=owned)
        )
        ratio = self.image.devicePixelRatioF()
        pixmap = pixmap.scaled(
            self.image.contentsRect().size() * ratio,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        pixmap.setDevicePixelRatio(ratio)
        self.image.setPixmap(pixmap)
        self.image.setToolTip(image_status)
        self.image.setAccessibleName(image_status)
        self.status_changed.emit()

    def toggle_instructions(self, visible: bool):
        self.instructions.setVisible(visible)
        self.spoiler_button.setText(
            self.ui.text("hide_instructions" if visible else "show_instructions")
        )
        self.content_changed.emit()
