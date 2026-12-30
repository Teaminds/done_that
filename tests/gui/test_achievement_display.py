import pytest
from PySide6.QtGui import QColor, QImage

from done_that.gui.achievement_display import (
    ACHIEVEMENT_PLACEHOLDERS,
    achievement_pixmap,
)


def test_achievement_artwork_prefers_the_custom_image_for_the_current_state(
    make_achievement, write_icon
):
    achievement = make_achievement("sample")
    achievement.images = {
        "not_owned": write_icon("unowned.png", "#a02020"),
        "achieved": write_icon("earned.png", "#20a020"),
    }

    image = achievement_pixmap(achievement, "achieved").toImage()

    assert image.pixelColor(0, 0) == QColor("#20a020")


@pytest.mark.parametrize(
    ("custom_image", "state"),
    [
        ("other-state", "not_owned"),
        ("missing", "owned_not_achieved"),
        ("corrupt", "achieved"),
    ],
)
def test_achievement_artwork_falls_back_to_the_matching_placeholder(
    make_achievement, write_icon, work_dir, custom_image, state
):
    achievement = make_achievement("sample")
    if custom_image == "other-state":
        achievement.images["achieved"] = write_icon("earned.png", "#20a020")
    else:
        image_path = work_dir / "custom.png"
        if custom_image == "corrupt":
            image_path.write_bytes(b"Invalid PNG")
        achievement.images[state] = image_path

    image = achievement_pixmap(achievement, state).toImage()

    assert not image.isNull()
    placeholder = QImage(str(ACHIEVEMENT_PLACEHOLDERS / f"{state}.png"))
    assert image == placeholder.convertToFormat(image.format())
