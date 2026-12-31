from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QToolButton

from done_that.core.components.localized_text import LocalizedText
from done_that.core.components.profile import Profile
from done_that.gui.app import MainWindow
from done_that.gui.info_pages import HowItWorksPage, SettingsPage
from done_that.gui.rich_text import RichTextLabel
from done_that.gui.status_bar import StatusBar
from done_that.gui.style import THEMES
from done_that.gui.translations import UiTranslations


def test_theme_switch_keeps_settings_open_and_can_retry_a_failed_save(
    qapp, request, show_widget, make_achievement
):
    original_palette = qapp.palette()
    request.addfinalizer(lambda: qapp.setPalette(original_palette))
    profile = Profile(None, theme="dark")
    achievement = make_achievement("sample")

    def save_theme(theme):
        profile.theme = theme

    core = SimpleNamespace(
        profile=profile,
        achievements={achievement.uid: achievement},
        credits={},
        how_it_works_title=LocalizedText("How it works"),
        how_it_works_content=LocalizedText("[Help link](https://example.com)"),
        update_theme=Mock(side_effect=OSError("Profile is locked")),
    )
    window = show_widget(MainWindow(core, UiTranslations("en")), 780, 520)
    (settings,) = (
        page for page in window.menu_button_by_page if isinstance(page, SettingsPage)
    )
    window.menu_button_by_page[settings].click()
    core.update_theme.assert_not_called()
    footer_link = window.findChild(StatusBar).findChild(RichTextLabel)
    help_page = next(
        page for page in window.menu_button_by_page if isinstance(page, HowItWorksPage)
    )

    def assert_theme(name):
        accent = THEMES[name].accent
        assert settings.isVisible()
        assert settings.theme_combo.currentData() == name
        assert window.palette().color(QPalette.ColorRole.Link) == QColor(accent)
        assert window.catalog.achievement_view.itemDelegate().theme is THEMES[name]
        assert f"color: {accent}" in footer_link.text()

    def assert_help_theme(name):
        window.close_modal()
        window.menu_button_by_page[help_page].click()
        help_link = help_page.document().find("Help link")
        assert help_link.charFormat().foreground().color() == QColor(
            THEMES[name].accent
        )
        window.close_modal()
        window.menu_button_by_page[settings].click()

    assert_theme("dark")
    light = settings.theme_combo.findData("light")
    settings.theme_combo.setCurrentIndex(light)
    assert settings.theme_feedback.isVisible()
    assert_theme("dark")

    core.update_theme.side_effect = save_theme
    settings.theme_combo.setCurrentIndex(light)
    assert not settings.theme_feedback.isVisible()
    assert_theme("light")
    assert_help_theme("light")
    settings.theme_combo.setCurrentIndex(settings.theme_combo.findData("dark"))
    assert_theme("dark")
    assert_help_theme("dark")
    assert core.update_theme.call_args_list == [
        call("light"),
        call("light"),
        call("dark"),
    ]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_catalog_and_settings_popups_show_every_option(
    theme, qapp, request, show_widget
):
    original_style = qapp.style().objectName()
    original_palette = qapp.palette()

    def restore_style():
        qapp.setStyle(original_style)
        qapp.setPalette(original_palette)

    request.addfinalizer(restore_style)
    qapp.setStyle("Fusion")
    core = SimpleNamespace(
        profile=Profile(None, theme=theme),
        achievements={},
        credits={},
        how_it_works_title=LocalizedText("How it works"),
        how_it_works_content=LocalizedText(""),
    )
    window = show_widget(MainWindow(core, UiTranslations("en")), 720, 410)

    def check_popup(combo):
        view = combo.view()
        with QSignalBlocker(combo):
            for selected in (0, combo.count() - 1):
                combo.setCurrentIndex(selected)
                QTest.mouseClick(
                    combo, Qt.MouseButton.LeftButton, pos=combo.rect().center()
                )
                try:
                    qapp.processEvents()
                    assert view.isVisible()
                    viewport = view.viewport()
                    for row in range(combo.count()):
                        item = combo.model().index(row, combo.modelColumn())
                        rect = view.visualRect(item)
                        assert rect.isValid()
                        assert viewport.rect().contains(rect)

                    target = combo.count() - 1 - selected
                    key = Qt.Key.Key_Home if target == 0 else Qt.Key.Key_End
                    QTest.keyClick(view, key)
                    QTest.keyClick(view, Qt.Key.Key_Return)
                    assert combo.currentIndex() == target
                finally:
                    combo.hidePopup()

    check_popup(window.catalog.view_mode)
    (settings,) = (
        page for page in window.menu_button_by_page if isinstance(page, SettingsPage)
    )
    window.menu_button_by_page[settings].click()
    check_popup(settings.language_combo)
    check_popup(settings.theme_combo)


def test_modal_starts_on_content_and_mouse_dismissal_hides_focus_ring(
    qapp, show_widget
):
    core = SimpleNamespace(
        profile=Profile(None),
        achievements={},
        credits={},
        how_it_works_title=LocalizedText("How it works"),
        how_it_works_content=LocalizedText(""),
    )
    window = show_widget(MainWindow(core, UiTranslations("en")), 720, 410)
    (settings,) = (
        page for page in window.menu_button_by_page if isinstance(page, SettingsPage)
    )
    opener = window.menu_button_by_page[settings]
    close_button = window.modal.findChild(QToolButton, "modalClose")

    QTest.mouseClick(opener, Qt.MouseButton.LeftButton)
    assert qapp.focusWidget() is settings
    QTest.keyClick(settings, Qt.Key.Key_Tab)
    assert qapp.focusWidget() is settings.language_combo
    assert settings.language_combo.property("keyboardFocus")

    QTest.keyClick(settings.language_combo, Qt.Key.Key_Escape)
    assert not window.modal.isVisible()
    assert opener.hasFocus()
    assert opener.property("keyboardFocus")

    QTest.mouseClick(opener, Qt.MouseButton.LeftButton)
    assert qapp.focusWidget() is settings
    QTest.mouseClick(close_button, Qt.MouseButton.LeftButton)
    assert not window.modal.isVisible()
    assert opener.hasFocus()
    assert not opener.property("keyboardFocus")
