from pathlib import Path
from typing import TYPE_CHECKING

from PySide6 import QtGui as QG

if TYPE_CHECKING:
    from done_that.core.components.achievement import Achievement


ACHIEVEMENT_PLACEHOLDERS = (
    Path(__file__).resolve().parent / "assets" / "achievements_placeholders"
)


def game_is_owned(achievement: "Achievement") -> bool:
    return any(product.check_ownership() for product in achievement.game.products)


def achievement_state(achievement: "Achievement", *, owned: bool) -> str:
    if achievement.done:
        return "achieved"
    return "owned_not_achieved" if owned else "not_owned"


def achievement_pixmap(achievement: "Achievement", state: str) -> QG.QPixmap:
    custom_path = achievement.images.get(state)
    if custom_path is not None:
        pixmap = QG.QPixmap(str(custom_path))
        if not pixmap.isNull():
            return pixmap
    return QG.QPixmap(str(ACHIEVEMENT_PLACEHOLDERS / f"{state}.png"))
