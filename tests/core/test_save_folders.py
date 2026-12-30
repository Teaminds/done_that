import json
from pathlib import Path
from unittest.mock import Mock, call, patch

import pytest

from done_that.core.components import game as game_module
from done_that.core.components.platform import Platform


@pytest.mark.parametrize("method", ["manual", "autofill"])
def test_selecting_a_save_folder_persists_path_and_matching_local_ownership(
    core, game, product, achievement, save_folder, profile_path, make_product, method
):
    unmatched = make_product("different-edition")
    store = Platform()
    store.platform_name = "store"
    external = make_product("store-edition", platform=store)
    (save_folder / f"{external.id_at_platform}.save").touch()
    game.products.update({unmatched, external})

    if method == "autofill":
        product.potential_save_folder = (str(save_folder),)
        assert core.game_autofill_game_save_path(game.uid) == save_folder
    else:
        assert core.game_set_save_folder(game.uid, save_folder)

    assert game.save_folder == save_folder
    assert product.check_ownership()
    assert not unmatched.check_ownership()
    assert not external.check_ownership()
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["achievements"][achievement.uid] == {
        "save_folder": str(save_folder),
        "done": False,
    }
    assert product.id_at_platform in profile["owned_products_local"]
    assert unmatched.id_at_platform not in profile["owned_products_local"]
    assert external.id_at_platform not in profile["owned_products_local"]


@pytest.mark.parametrize(
    "has_saved_folder", [False, True], ids=["first-selection", "replacement"]
)
def test_rejecting_a_folder_preserves_path_ownership_and_profile(
    core,
    game,
    product,
    achievement,
    save_folder,
    profile_path,
    work_dir,
    has_saved_folder,
):
    invalid_folder = work_dir / "unrelated"
    invalid_folder.mkdir()
    if has_saved_folder:
        assert core.game_set_save_folder(game.uid, save_folder)
    previous_folder = game.save_folder
    previous_profile = profile_path.read_bytes()

    assert not core.game_set_save_folder(game.uid, invalid_folder)

    assert game.save_folder == previous_folder
    assert product.check_ownership() is has_saved_folder
    assert profile_path.read_bytes() == previous_profile


def test_autofill_reuses_valid_saved_path_and_records_missing_ownership(
    core, game, product, save_folder, profile_path, work_dir
):
    other_folder = work_dir / "other-saves"
    other_folder.mkdir()
    (other_folder / f"{product.id_at_platform}.save").touch()
    product.potential_save_folder = (str(other_folder),)
    game.save_folder = save_folder
    assert not product.check_ownership()

    assert core.game_autofill_game_save_path(game.uid) == save_folder

    assert game.save_folder == save_folder
    assert product.check_ownership()
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert product.id_at_platform in profile["owned_products_local"]


@pytest.mark.parametrize("force", [False, True], ids=["normal", "forced"])
def test_autofill_with_no_candidate_handles_the_saved_path(
    core, game, product, achievement, save_folder, profile_path, force
):
    assert core.game_set_save_folder(game.uid, save_folder)
    (save_folder / f"{product.id_at_platform}.save").unlink()

    assert core.game_autofill_game_save_path(game.uid, force=force) is None

    expected_folder = save_folder if force else None
    assert game.save_folder == expected_folder
    assert product.check_ownership()
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["achievements"][achievement.uid]["save_folder"] == str(
        expected_folder
    )
    assert product.id_at_platform in profile["owned_products_local"]


def test_failed_profile_replace_rolls_back_folder_and_new_ownership(
    core,
    game,
    product,
    achievement,
    save_folder,
    profile_path,
    make_product,
    work_dir,
):
    previously_owned = make_product("previous-edition")
    game.products.add(previously_owned)
    previous_folder = work_dir / "previous-saves"
    previous_folder.mkdir()
    (previous_folder / f"{previously_owned.id_at_platform}.save").touch()
    (save_folder / f"{previously_owned.id_at_platform}.save").touch()
    assert core.game_set_save_folder(game.uid, previous_folder)
    assert previously_owned.check_ownership()
    assert not product.check_ownership()
    previous_profile = profile_path.read_bytes()
    product.potential_save_folder = (str(save_folder),)

    with patch.object(
        Path, "replace", autospec=True, side_effect=PermissionError("Profile is locked")
    ) as replace:
        with pytest.raises(PermissionError, match="Profile is locked"):
            core.game_autofill_game_save_path(game.uid, force=True)
        replace.assert_called_once()
        assert replace.call_args.args[1] == profile_path

    assert game.save_folder == previous_folder
    assert previously_owned.check_ownership()
    assert not product.check_ownership()
    assert profile_path.read_bytes() == previous_profile

    assert core.game_autofill_game_save_path(game.uid, force=True) == save_folder
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["achievements"][achievement.uid]["save_folder"] == str(save_folder)
    assert product.id_at_platform in profile["owned_products_local"]
    assert previously_owned.id_at_platform in profile["owned_products_local"]


@pytest.mark.parametrize(
    "prefix",
    ["{GamesFolder}", "{UserFolder}", "{Documents}", "~", "${DONE_THAT_TEST_SAVES}"],
    ids=["games", "user", "documents", "home", "environment-variable"],
)
def test_autofill_expands_candidate_paths(
    game, product, save_folder, monkeypatch, prefix
):
    root = save_folder.parent
    monkeypatch.setattr(game, "_get_game_parent_dir", lambda: root)
    monkeypatch.setattr(game_module, "user_documents_path", lambda: root)
    monkeypatch.setenv("HOME", str(root))
    monkeypatch.setenv("USERPROFILE", str(root))
    monkeypatch.setenv("DONE_THAT_TEST_SAVES", str(root))
    product.potential_save_folder = (str(Path(prefix) / save_folder.name),)

    assert game.autofill_save_folder() == save_folder
    assert game.save_folder == save_folder


def test_autofill_ignores_relative_candidates(game, product, save_folder, monkeypatch):
    product.potential_save_folder = (save_folder.name,)

    with monkeypatch.context() as patch:
        patch.chdir(save_folder.parent)
        assert game.autofill_save_folder() is None

    assert game.save_folder is None


def test_autofill_continues_after_an_unreadable_candidate(
    game, product, save_folder, monkeypatch
):
    other_folder = save_folder.parent / "other-saves"
    product.potential_save_folder = (str(save_folder), str(other_folder))
    check_folder = Mock(side_effect=[PermissionError("Unreadable"), True])
    monkeypatch.setattr(product, "check_save_folder", check_folder)

    found = game.autofill_save_folder()

    assert found == check_folder.call_args.args[0]
    assert game.save_folder == found
    assert check_folder.call_count == 2
    check_folder.assert_has_calls(
        [call(save_folder), call(other_folder)], any_order=True
    )
