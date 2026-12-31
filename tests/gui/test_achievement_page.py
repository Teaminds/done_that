from pathlib import Path
from unittest.mock import Mock, call, create_autospec

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QLabel, QPushButton

from done_that.core.components.contribution import Contribution
from done_that.core.components.localized_text import LocalizedText
from done_that.core.components.profile import Profile
from done_that.core.core import Core
from done_that.gui.achievement_page import AchievementPage
from done_that.gui.app import MainWindow
from done_that.gui.info_pages import CreditsPage, LicensePage
from done_that.gui.translations import UiTranslations


@pytest.fixture
def achievement(make_achievement):
    return make_achievement("sample-achievement")


@pytest.fixture
def product(achievement):
    return next(iter(achievement.game.products))


@pytest.fixture
def core(achievement, product):
    core = create_autospec(Core, instance=True)
    core.profile = Profile(None)
    core.achievements = {achievement.uid: achievement}
    core.credits = {}
    core.how_it_works_title = LocalizedText("How it works")
    core.how_it_works_content = LocalizedText("Sample help text")

    def save_folder(_game_uid, folder):
        achievement.game.save_folder = folder
        return True

    def set_ownership(_product_uid, owned):
        product.check_ownership.return_value = owned

    core.game_set_save_folder.side_effect = save_folder
    core.set_local_product_ownership.side_effect = set_ownership
    core.game_autofill_game_save_path.return_value = None
    return core


@pytest.fixture
def ui():
    return UiTranslations("en")


@pytest.fixture
def show_page(show_widget, core, achievement, ui):
    def show():
        page = AchievementPage(core, achievement, ui.language, ui)
        return show_widget(page, 680, 480)

    return show


def click_button(page, key):
    text = page.ui.text(key)
    (button,) = (
        button for button in page.findChildren(QPushButton) if button.text() == text
    )
    button.click()


def assert_status(page, key):
    assert page.status.text() == page.ui.text("status", status=page.ui.text(key))


def test_saving_an_edited_path_updates_folder_and_ownership(
    show_page, core, achievement, product, work_dir
):
    page = show_page()
    folder = work_dir / "Сохранения игры"
    original_save = core.game_set_save_folder.side_effect

    def save_with_ownership(game_uid, path):
        product.check_ownership.return_value = True
        return original_save(game_uid, path)

    core.game_set_save_folder.side_effect = save_with_ownership
    assert not page.product_checkboxes[product].isChecked()

    page.path_input.setFocus()
    page.path_input.setText(str(folder))
    QTest.keyClick(page.path_input, Qt.Key.Key_Return)

    core.game_set_save_folder.assert_called_once_with(achievement.game.uid, folder)
    core.evaluate_achievement.assert_not_called()
    assert achievement.game.save_folder == folder
    assert page.product_checkboxes[product].isChecked()
    assert page.ownership_status.text() == page.ui.text("game_owned")
    assert not page.feedback.isVisible()


@pytest.mark.parametrize(
    ("text", "result", "message"),
    [
        ("  ", None, "choose_save_folder_required"),
        ("unrelated", False, "no_game_saves"),
        ("unreadable", PermissionError("Unreadable folder"), "invalid_save_folder"),
        ("invalid-path", ValueError("Invalid path"), "invalid_save_folder"),
    ],
    ids=["blank", "no-saves", "unreadable", "invalid-path"],
)
def test_check_requires_a_usable_save_folder(
    show_page, core, achievement, work_dir, text, result, message
):
    previous_folder = work_dir / "previous"
    achievement.game.save_folder = previous_folder
    page = show_page()
    if isinstance(result, Exception):
        core.game_set_save_folder.side_effect = result
    else:
        core.game_set_save_folder.side_effect = None
        core.game_set_save_folder.return_value = result

    page.path_input.setText(text)
    click_button(page, "check")

    if result is None:
        core.game_set_save_folder.assert_not_called()
    else:
        core.game_set_save_folder.assert_called_once_with(
            achievement.game.uid, Path(text)
        )
    core.evaluate_achievement.assert_not_called()
    assert achievement.game.save_folder == previous_folder
    assert_status(page, "not_earned")
    assert page.feedback.isVisible()
    assert page.feedback.text() == page.ui.text(message)


@pytest.mark.parametrize("select_folder", [False, True], ids=["cancel", "select"])
def test_browse_persists_only_a_selected_folder(
    show_page, core, achievement, monkeypatch, work_dir, select_folder
):
    previous_folder = work_dir / "previous"
    new_folder = work_dir / "selected saves"
    achievement.game.save_folder = previous_folder
    page = show_page()
    assert page.path_input.text() == str(previous_folder)
    dialog = Mock(return_value=str(new_folder) if select_folder else "")
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", dialog)

    click_button(page, "browse")

    dialog.assert_called_once_with(
        page, page.ui.text("choose_save_folder"), str(previous_folder)
    )
    if select_folder:
        expected = new_folder
        core.game_set_save_folder.assert_called_once_with(
            achievement.game.uid, new_folder
        )
    else:
        expected = previous_folder
        core.game_set_save_folder.assert_not_called()
    assert page.path_input.text() == str(expected)
    assert achievement.game.save_folder == expected


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (None, "no_save_folder_found"),
        (OSError("Search failed"), "invalid_detected_folder"),
    ],
    ids=["no-folder", "search-error"],
)
def test_autodetect_keeps_the_current_path_until_a_retry_succeeds(
    show_page, core, achievement, work_dir, error, message
):
    previous_folder = work_dir / "previous"
    detected_folder = work_dir / "detected"
    achievement.game.save_folder = previous_folder
    page = show_page()
    autofill = core.game_autofill_game_save_path
    autofill.side_effect = error

    click_button(page, "autofill")

    autofill.assert_called_once_with(achievement.game.uid, force=True)
    assert page.path_input.text() == str(previous_folder)
    assert page.feedback.isVisible()
    assert page.feedback.text() == page.ui.text(message)

    def detect(_game_uid, *, force):
        achievement.game.save_folder = detected_folder
        return detected_folder

    autofill.side_effect = detect
    click_button(page, "autofill")

    assert autofill.call_args_list == [call(achievement.game.uid, force=True)] * 2
    assert page.path_input.text() == str(detected_folder)
    core.game_set_save_folder.assert_not_called()
    assert not page.feedback.isVisible()


@pytest.mark.parametrize("error", [OSError, RuntimeError, ValueError])
def test_check_shows_an_error_and_updates_status_after_retry(
    show_page, core, achievement, work_dir, error
):
    folder = work_dir / "saves"
    achievement.game.save_folder = folder
    page = show_page()
    core.evaluate_achievement.side_effect = error("Check failed")

    click_button(page, "check")

    assert core.mock_calls == [
        call.game_set_save_folder(achievement.game.uid, folder),
        call.evaluate_achievement(achievement.uid),
    ]
    assert_status(page, "not_earned")
    assert page.feedback.isVisible()
    assert page.feedback.text() == page.ui.text("check_error")

    def earn(_uid):
        achievement.mark_it_done()

    core.evaluate_achievement.side_effect = earn
    click_button(page, "check")

    assert core.evaluate_achievement.call_args_list == [call(achievement.uid)] * 2
    assert_status(page, "earned")
    assert page.image.accessibleName() == page.ui.text("earned")
    assert not page.feedback.isVisible()


@pytest.mark.parametrize(
    "previously_owned", [False, True], ids=["mark-owned", "unmark-owned"]
)
def test_ownership_checkbox_reverts_on_save_error_and_can_be_retried(
    show_page, core, product, previously_owned
):
    product.check_ownership.return_value = previously_owned
    page = show_page()
    checkbox = page.product_checkboxes[product]
    save_ownership = core.set_local_product_ownership
    persist = save_ownership.side_effect
    save_ownership.side_effect = OSError("Profile is locked")
    expected = not previously_owned
    assert checkbox.isChecked() is previously_owned

    checkbox.click()

    save_ownership.assert_called_once_with(product.uid, expected)
    assert checkbox.isChecked() is previously_owned
    label = "game_owned" if previously_owned else "game_not_owned"
    assert page.ownership_status.text() == page.ui.text(label)
    assert page.ownership_feedback.isVisible()
    assert page.ownership_feedback.text() == page.ui.text("ownership_save_error")

    save_ownership.side_effect = persist
    checkbox.click()

    assert save_ownership.call_args_list == [call(product.uid, expected)] * 2
    assert checkbox.isChecked() is expected
    label = "game_owned" if expected else "game_not_owned"
    assert page.ownership_status.text() == page.ui.text(label)
    assert not page.ownership_feedback.isVisible()


def test_nonlocal_product_ownership_is_displayed_but_not_editable(
    show_page, core, achievement, product, make_product
):
    remote = make_product("remote-edition", owned=True, platform_name="steam")
    achievement.game.products.add(remote)
    page = show_page()
    checkbox = page.product_checkboxes[remote]

    assert not checkbox.isEnabled()
    assert checkbox.isChecked()
    assert not page.product_checkboxes[product].isChecked()
    assert page.ownership_status.text() == page.ui.text("game_owned")

    checkbox.click()
    core.set_local_product_ownership.assert_not_called()
    assert checkbox.isChecked()


def test_earning_an_achievement_from_its_card_refreshes_the_main_window_catalog(
    show_widget, core, achievement, product, ui, work_dir
):
    folder = work_dir / "saves"
    core.game_autofill_game_save_path.return_value = folder
    product.check_ownership.return_value = True
    core.profile.hidden_achievement_states = {"achieved"}

    def earn(_uid):
        achievement.mark_it_done()

    core.evaluate_achievement.side_effect = earn
    window = show_widget(MainWindow(core, ui), 780, 520)
    catalog = window.catalog.achievement_view
    item = catalog.item(0)
    assert not item.isHidden()

    position = catalog.visualItemRect(item).center()
    QTest.mouseClick(catalog.viewport(), Qt.MouseButton.LeftButton, pos=position)

    page = window.modal.findChild(AchievementPage)
    assert page is not None
    assert page.isVisible()
    assert page.achievement is achievement
    assert page.path_input.text() == str(folder)
    assert_status(page, "not_earned")
    core.game_autofill_game_save_path.assert_called_once_with(
        achievement.game.uid, force=False
    )

    assert page.hasFocus()
    QTest.keyClick(page, Qt.Key.Key_Tab)
    assert page.path_input.hasFocus()
    click_button(page, "check")

    core.game_set_save_folder.assert_called_once_with(achievement.game.uid, folder)
    core.evaluate_achievement.assert_called_once_with(achievement.uid)
    assert_status(page, "earned")
    assert item.isHidden()


@pytest.mark.parametrize("source", ["project", "component", "achievement"])
def test_license_links_open_local_text_and_return_to_their_page(
    show_widget, core, achievement, ui, qapp, source
):
    repo = Path(__file__).resolve().parents[2]
    package = repo / "src/done_that"
    component_license = (
        package / "catalog/achievements/space_quest_v_done/licenses/dclimplode.txt"
        if source == "achievement"
        else package / "core/licenses/platformdirs.txt"
    )
    component = Contribution(
        "sample-component",
        "asset",
        LocalizedText("Sample component"),
        LocalizedText("Sample component description"),
        {"MIT": component_license},
    )
    core.credits = {"project": [component]}
    achievement.contributions = [component]
    if source == "project":
        title = "Done That · MIT License"
        license_file = repo / "LICENSE"
    else:
        title = "MIT"
        license_file = component_license

    window = show_widget(MainWindow(core, ui), 780, 520)
    if source == "achievement":
        window.open_achievement(achievement.uid)
        page = window.modal.findChild(AchievementPage)
    else:
        click_button(window, "credits")
        page = window.modal.findChild(CreditsPage)
    assert page is not None
    (link,) = (
        label for label in page.findChildren(QLabel) if f">{title}</a>" in label.text()
    )
    if source == "project":
        layout = page.widget().layout()
        assert layout.itemAt(layout.count() - 1).widget() is link
    page.ensureWidgetVisible(link)
    qapp.processEvents()

    for position in (
        QPoint(x, y)
        for y in range(3, link.height(), 5)
        for x in range(2, link.width(), 4)
    ):
        QTest.mouseMove(link, position)
        if link.cursor().shape() == Qt.CursorShape.PointingHandCursor:
            QTest.mouseClick(link, Qt.MouseButton.LeftButton, pos=position)
            break
    else:
        pytest.fail(f"Could not find the clickable area of {title!r}")

    viewer = window.modal.findChild(LicensePage)
    assert viewer is not None
    assert viewer.isVisible()
    assert viewer.toPlainText() == license_file.read_text(encoding="utf-8")

    QTest.keyClick(window.focusWidget(), Qt.Key.Key_Escape)
    assert page.isVisible()
    assert not viewer.isVisible()
    assert not window.content.isEnabled()

    QTest.keyClick(window.focusWidget(), Qt.Key.Key_Escape)
    assert not window.modal.isVisible()
    assert window.content.isEnabled()
