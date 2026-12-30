from functools import partial
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QListView

from done_that.core.components.profile import Profile
from done_that.core.components.utils import ConfigError
from done_that.gui.catalog import CatalogWidget
from done_that.gui import translations
from done_that.gui.translations import UiTranslations


@pytest.fixture
def core(make_achievement):
    unowned = make_achievement("not_owned")
    pending = make_achievement("owned_not_achieved", owned=True)
    earned = make_achievement("achieved", done=True)
    return SimpleNamespace(
        profile=Profile(None),
        achievements={entry.uid: entry for entry in (unowned, pending, earned)},
        update_catalog_preferences=Mock(),
    )


@pytest.fixture
def show_catalog(show_widget, core):
    def show(language="en"):
        widget = CatalogWidget(core, language, UiTranslations(language))
        return show_widget(widget, 710, 320)

    return show


def visible_uids(view):
    return {
        view.item(row).data(Qt.ItemDataRole.UserRole)
        for row in range(view.count())
        if not view.item(row).isHidden()
    }


def test_invalid_ui_translation_reports_its_file_and_key(monkeypatch, work_dir):
    (work_dir / "en.toml").write_text('language_name = "English"\n', encoding="utf-8")
    source = work_dir / "fr.toml"
    source.write_text('language_name = "French"\nsettings = 42\n', encoding="utf-8")
    monkeypatch.setattr(translations, "TRANSLATIONS_DIR", work_dir)

    with pytest.raises(ConfigError) as error:
        UiTranslations("en")

    assert f"{source} | $.settings | 42 is not of type 'string'" in str(error.value)


def test_catalog_loads_saved_preferences_without_writing(core, show_catalog):
    core.profile = Profile(
        None, catalog={"view": "list", "hidden_states": ["not_owned", "achieved"]}
    )

    catalog = show_catalog()

    assert catalog.view_mode.currentData() == "list"
    assert catalog.achievement_view.viewMode() == QListView.ViewMode.ListMode
    assert not catalog.achievement_view.isWrapping()
    checked_states = {
        state
        for state, checkbox in catalog.status_filters.items()
        if checkbox.isChecked()
    }
    assert checked_states == {"owned_not_achieved"}
    assert visible_uids(catalog.achievement_view) == {"owned_not_achieved"}
    assert not catalog.preferences_feedback.isVisible()
    core.update_catalog_preferences.assert_not_called()


def test_catalog_switches_views_with_the_same_filters(core, show_catalog):
    core.profile.hidden_achievement_states = {"achieved"}
    catalog = show_catalog()
    view = catalog.achievement_view
    combo = catalog.view_mode
    assert view.viewMode() == QListView.ViewMode.IconMode
    assert view.isWrapping()

    combo.setCurrentIndex(combo.findData("list"))
    assert view.viewMode() == QListView.ViewMode.ListMode
    assert not view.isWrapping()
    assert visible_uids(view) == {"not_owned", "owned_not_achieved"}

    combo.setCurrentIndex(combo.findData("grid"))
    assert view.viewMode() == QListView.ViewMode.IconMode
    assert view.isWrapping()
    assert visible_uids(view) == {"not_owned", "owned_not_achieved"}
    assert core.update_catalog_preferences.call_args_list == [
        call("list", {"achieved"}),
        call("grid", {"achieved"}),
    ]


@pytest.mark.parametrize("state", ["not_owned", "owned_not_achieved", "achieved"])
def test_catalog_hides_and_restores_each_status(core, show_catalog, state):
    catalog = show_catalog()
    view = catalog.achievement_view
    checkbox = catalog.status_filters[state]
    all_uids = set(core.achievements)
    assert checkbox.isChecked()
    assert visible_uids(view) == all_uids

    checkbox.click()
    assert not checkbox.isChecked()
    assert visible_uids(view) == all_uids - {state}
    assert view.count() == len(all_uids)

    checkbox.click()
    assert checkbox.isChecked()
    assert visible_uids(view) == all_uids
    assert core.update_catalog_preferences.call_args_list == [
        call("grid", {state}),
        call("grid", set()),
    ]


@pytest.mark.parametrize("control", ["view", "filter"])
def test_catalog_restores_controls_after_save_error_and_allows_retry(
    core, show_catalog, control
):
    core.profile = Profile(
        None, catalog={"view": "list", "hidden_states": ["not_owned"]}
    )
    save_preferences = core.update_catalog_preferences
    save_preferences.side_effect = [OSError("Profile is locked"), None]
    catalog = show_catalog()
    view = catalog.achievement_view
    combo = catalog.view_mode
    earned = catalog.status_filters["achieved"]

    if control == "view":
        change = partial(combo.setCurrentIndex, combo.findData("grid"))
        expected_call = call("grid", {"not_owned"})
        expected_mode = QListView.ViewMode.IconMode
        expected_visible = {"owned_not_achieved", "achieved"}
    else:
        change = earned.click
        expected_call = call("list", {"not_owned", "achieved"})
        expected_mode = QListView.ViewMode.ListMode
        expected_visible = {"owned_not_achieved"}

    change()
    assert save_preferences.call_args_list == [expected_call]
    assert combo.currentData() == "list"
    assert view.viewMode() == QListView.ViewMode.ListMode
    assert earned.isChecked()
    assert not catalog.status_filters["not_owned"].isChecked()
    assert visible_uids(view) == {"owned_not_achieved", "achieved"}
    assert catalog.preferences_feedback.isVisible()
    assert catalog.preferences_feedback.text() == UiTranslations("en").text(
        "catalog_save_error"
    )

    change()
    assert save_preferences.call_args_list == [expected_call, expected_call]
    assert view.viewMode() == expected_mode
    assert visible_uids(view) == expected_visible
    assert not catalog.preferences_feedback.isVisible()


def test_catalog_refresh_updates_filtering_and_artwork_as_state_changes(
    core, show_catalog, write_icon
):
    achievement = core.achievements["not_owned"]
    core.achievements = {achievement.uid: achievement}
    core.profile.hidden_achievement_states = {"owned_not_achieved"}
    colors = {
        "not_owned": "#b02020",
        "owned_not_achieved": "#1850b0",
        "achieved": "#208020",
    }
    achievement.images = {
        state: write_icon(f"{state}.png", color) for state, color in colors.items()
    }
    catalog = show_catalog()
    view = catalog.achievement_view
    item = view.item(0)

    def assert_row(hidden, state):
        assert view.count() == 1
        assert view.item(0) is item
        assert item.isHidden() is hidden
        image = item.icon().pixmap(view.iconSize()).toImage()
        assert not image.isNull()
        assert image.pixelColor(0, 0) == QColor(colors[state])

    assert_row(False, "not_owned")

    product = next(iter(achievement.game.products))
    product.check_ownership.return_value = True
    catalog.refresh_achievements()
    assert_row(True, "owned_not_achieved")

    achievement.done = True
    product.check_ownership.return_value = False
    catalog.refresh_achievements()
    assert_row(False, "achieved")
    core.update_catalog_preferences.assert_not_called()


@pytest.mark.parametrize("activation", ["mouse", "keyboard"])
def test_catalog_requests_the_selected_uid_with_identical_localized_titles(
    core, show_catalog, activation
):
    core.achievements["not_owned"].name.add_translation("fr", "Même titre")
    core.achievements["owned_not_achieved"].name.add_translation("fr", "Même titre")
    catalog = show_catalog("fr")
    view = catalog.achievement_view
    selected = view.item(1)
    assert [view.item(row).text() for row in range(view.count())] == [
        "Même titre",
        "Même titre",
        "achieved",
    ]
    assert catalog.view_mode.itemText(0) == UiTranslations("fr").text("view_grid")
    requested = QSignalSpy(catalog.achievement_requested)

    if activation == "mouse":
        position = view.visualItemRect(selected).center()
        QTest.mouseClick(
            view.viewport(), Qt.MouseButton.LeftButton, pos=position
        )
    else:
        view.setCurrentItem(selected)
        view.setFocus()
        QTest.keyClick(view, Qt.Key.Key_Return)

    assert requested.count() == 1
    assert requested.at(0) == ["owned_not_achieved"]
