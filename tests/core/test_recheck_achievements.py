import json
from unittest.mock import Mock

import pytest

from done_that.core.components.game import Game
from done_that.core.components.localized_text import LocalizedText


@pytest.mark.parametrize(
    ("save_is_valid", "owned", "earned"),
    [
        (True, True, True),
        (True, False, False),
        (False, True, False),
        (False, False, False),
    ],
    ids=["valid-owned", "valid-unowned", "invalid-owned", "invalid-unowned"],
)
def test_evaluate_requires_both_a_valid_save_and_ownership(
    core,
    game,
    product,
    achievement,
    save_folder,
    profile_path,
    save_is_valid,
    owned,
    earned,
):
    game.save_folder = save_folder
    core.set_local_product_ownership(product.uid, owned)
    evaluate = achievement.save_validation.evaluate_save_files
    evaluate.return_value = save_is_valid

    core.evaluate_achievement(achievement.uid)

    evaluate.assert_called_once_with(save_folder)
    assert achievement.done is earned
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["achievements"][achievement.uid]["done"] is earned


def test_evaluate_rolls_back_a_new_achievement_when_profile_write_fails(
    core, game, product, achievement, save_folder, profile_path, monkeypatch
):
    assert core.game_set_save_folder(game.uid, save_folder)
    core.set_local_product_ownership(product.uid, True)
    previous_profile = profile_path.read_bytes()
    with monkeypatch.context() as patch:
        patch.setattr(core, "place_save_in", Mock(side_effect=OSError("Write failed")))
        with pytest.raises(OSError, match="Write failed"):
            core.evaluate_achievement(achievement.uid)

    assert not achievement.done
    assert profile_path.read_bytes() == previous_profile

    core.evaluate_achievement(achievement.uid)
    assert achievement.done
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["achievements"][achievement.uid]["done"] is True


@pytest.mark.parametrize(
    "saved_path", ["valid", "unset", "empty", "stale", "stale-no-candidate"]
)
def test_recheck_searches_saved_and_candidate_paths(
    core,
    game,
    product,
    achievement,
    save_folder,
    profile_path,
    make_achievement,
    monkeypatch,
    saved_path,
):
    other = make_achievement("second-achievement", game)
    stale_folder = save_folder.parent / "stale"
    missing = saved_path == "stale-no-candidate"
    expected_folder = stale_folder if missing else save_folder
    if saved_path == "valid":
        assert core.game_set_save_folder(game.uid, save_folder)
    elif saved_path in ("stale", "stale-no-candidate"):
        assert core.game_set_save_folder(game.uid, stale_folder)
    elif saved_path == "empty":
        game.save_folder_text = ""
    for checked in (achievement, other):
        checked.save_validation.evaluate_save_files.return_value = not missing

    # The valid saved path is not in the configured candidate list.
    product.potential_save_folder = (
        () if saved_path == "valid" or missing else (str(save_folder),)
    )
    check_folder = Mock(wraps=product.check_save_folder)
    monkeypatch.setattr(product, "check_save_folder", check_folder)
    autofill = Mock(wraps=game.autofill_save_folder)
    monkeypatch.setattr(game, "autofill_save_folder", autofill)

    core.recheck_all_achievements()

    autofill.assert_called_once_with(force=True)
    check_folder.assert_called()
    assert game.save_folder == expected_folder
    assert product.check_ownership() is (not missing)
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert (product.uid in profile["owned_products_local"]) is (not missing)
    for checked in (achievement, other):
        checked.save_validation.evaluate_save_files.assert_called_once_with(
            expected_folder
        )
        assert checked.done is (not missing)
        assert profile["achievements"][checked.uid] == {
            "save_folder": str(expected_folder),
            "done": checked.done,
        }


def test_recheck_continues_after_validator_error_and_keeps_earned_achievements(
    core, game, product, achievement, save_folder, profile_path, make_achievement
):
    broken = achievement
    broken.save_validation.evaluate_save_files.side_effect = OSError("Unreadable save")
    earned = make_achievement("already-earned", game)
    earned.mark_it_done()
    earned.save_validation.evaluate_save_files.return_value = False
    pending = make_achievement("pending", game)
    assert core.game_set_save_folder(game.uid, save_folder)
    core.set_local_product_ownership(product.uid, True)

    core.recheck_all_achievements()

    for checked in (broken, earned, pending):
        checked.save_validation.evaluate_save_files.assert_called_once_with(save_folder)
    assert not broken.done
    assert earned.done
    assert pending.done
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["achievements"] == {
        broken.uid: {"save_folder": str(save_folder), "done": False},
        earned.uid: {"save_folder": str(save_folder), "done": True},
        pending.uid: {"save_folder": str(save_folder), "done": True},
    }


@pytest.mark.parametrize(
    "search_error", [False, True], ids=["no-folder", "search-error"]
)
def test_recheck_skips_an_unavailable_game_and_checks_later_games(
    core,
    game,
    product,
    achievement,
    save_folder,
    make_achievement,
    monkeypatch,
    search_error,
):
    if search_error:
        autofill = Mock(side_effect=ValueError("Invalid candidate"))
        monkeypatch.setattr(game, "autofill_save_folder", autofill)

    other_game = Game("other-game", {product}, LocalizedText("Other game"), "2001")
    core.games[other_game.uid] = other_game
    other = make_achievement("other-achievement", other_game)
    assert core.game_set_save_folder(other_game.uid, save_folder)
    core.set_local_product_ownership(product.uid, True)

    core.recheck_all_achievements()

    achievement.save_validation.evaluate_save_files.assert_not_called()
    assert not achievement.done
    assert game.save_folder is None
    other.save_validation.evaluate_save_files.assert_called_once_with(save_folder)
    assert other.done
