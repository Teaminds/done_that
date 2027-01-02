import json
from pathlib import Path

import pytest

from done_that.catalog.achievements.x_com_terror_from_the_deep_1995_done.save_validation import (
    SVXComTerrorFromTheDeep1995,
)
from done_that.core import core as core_module

GAME_UID = "x_com_terror_from_the_deep_1995"
PRODUCT_UID = "x_com_terror_from_the_deep_steam"
ACHIEVEMENT_UID = "x_com_terror_from_the_deep_1995_done"


def mission_record(mission_type=6, result=1, size=172):
    record = bytearray(size)
    record[0x14:0x16] = mission_type.to_bytes(2, "little")
    record[0x4E] = result
    return bytes(record)


@pytest.fixture
def mission_folder(work_dir):
    folder = work_dir / "X-COM Terror from the Deep" / "tFd" / "mIsSdAt"
    folder.mkdir(parents=True)
    (folder / "mission.dat").write_bytes(mission_record())
    return folder


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        pytest.param(mission_record(), True, id="final-stage-won"),
        pytest.param(mission_record(4), False, id="first-stage-won"),
        pytest.param(mission_record(5), False, id="second-stage-won"),
        pytest.param(mission_record(0x106), False, id="full-mission-type-field"),
        pytest.param(mission_record(result=0), False, id="aborted-with-units"),
        pytest.param(mission_record(result=2), False, id="lost"),
        pytest.param(mission_record(result=3), False, id="aborted-without-units"),
        pytest.param(mission_record(5, size=170), False, id="ufo-defense"),
        pytest.param(mission_record(size=170), False, id="wrong-size-with-tftd-fields"),
        pytest.param(mission_record()[:0x4E], False, id="truncated"),
        pytest.param(mission_record(size=173), False, id="oversized"),
        pytest.param(None, False, id="missing"),
    ],
)
def test_validates_only_a_winning_final_stage(mission_folder, data, expected):
    result_path = mission_folder / "MiSsIoN2.dAt"
    if data is not None:
        result_path.write_bytes(data)
    (mission_folder / "MISDATA.DAT").write_bytes(mission_record())
    validator = SVXComTerrorFromTheDeep1995()

    assert validator.evaluate_save_files(mission_folder.parent) is expected
    assert validator.done is expected
    if data is not None:
        assert result_path.read_bytes() == data


def test_unreadable_result_does_not_unlock_achievement(mission_folder, monkeypatch):
    result_path = mission_folder / "MISSION2.DAT"
    result_path.write_bytes(mission_record())
    original_open = Path.open

    def deny_result_read(path, *args, **kwargs):
        if path == result_path:
            raise PermissionError("The mission result is locked")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", deny_result_read)
    validator = SVXComTerrorFromTheDeep1995()

    assert not validator.evaluate_save_files(mission_folder.parent)
    assert not validator.done


@pytest.mark.parametrize("config_name", ["all.toml", "no-dclimplode.toml"])
def test_tftd_catalog_entry_persists_achievement_after_negative_recheck(
    config_name, mission_folder, profile_path
):
    if config_name == "all.toml":
        pytest.importorskip("dclimplode")
    config = core_module.load_toml(core_module.CONFIGS_DIR / config_name)
    core = core_module.Core(config)
    game = core.games[GAME_UID]
    product = core.products[PRODUCT_UID]
    achievement = core.achievements[ACHIEVEMENT_UID]
    game_folder = mission_folder.parent.parent

    assert product.id_at_platform == "7650"
    assert achievement.game is game
    assert product in game.products
    assert not product.check_save_folder(game_folder.parent)
    assert core.game_set_save_folder(game.uid, mission_folder.parent)
    assert core.game_set_save_folder(game.uid, game_folder)
    assert not product.check_ownership()
    core.set_local_product_ownership(PRODUCT_UID, True)
    assert product.check_ownership()
    core.evaluate_achievement(achievement.uid)
    assert not achievement.done

    result_path = mission_folder / "MiSsIoN2.dAt"
    result_path.write_bytes(mission_record())
    core.evaluate_achievement(achievement.uid)
    assert achievement.done

    result_path.unlink()
    assert not achievement.save_validation.evaluate_save_files(game_folder)
    assert achievement.save_validation.done
    core.recheck_all_achievements()
    saved_achievement = json.loads(profile_path.read_text(encoding="utf-8"))[
        "achievements"
    ][achievement.uid]
    assert saved_achievement == {"save_folder": str(game_folder), "done": True}
    assert core_module.Core(config).achievements[achievement.uid].done


def test_autofill_uses_games_folder_before_first_battle(
    mission_folder, profile_path, monkeypatch
):
    config = core_module.load_toml(core_module.CONFIGS_DIR / "no-dclimplode.toml")
    core = core_module.Core(config)
    game = core.games[GAME_UID]
    product = core.products[PRODUCT_UID]
    game_folder = mission_folder.parent.parent
    monkeypatch.setattr(game, "_get_game_parent_dir", lambda: game_folder.parent)
    monkeypatch.setattr(
        product,
        "potential_save_folder",
        tuple(
            path
            for path in product.potential_save_folder
            if path.startswith("{GamesFolder}")
        ),
    )

    assert core.game_autofill_game_save_path(game.uid) in (
        game_folder,
        mission_folder.parent,
    )
    assert product.check_ownership()
    assert not core.recheck_achievement(ACHIEVEMENT_UID)


def test_autodetect_rejects_first_xcom_and_finds_tftd(
    work_dir, mission_folder, profile_path, monkeypatch
):
    config = core_module.load_toml(core_module.CONFIGS_DIR / "no-dclimplode.toml")
    core = core_module.Core(config)
    game = core.games[GAME_UID]
    product = core.products[PRODUCT_UID]
    achievement = core.achievements[ACHIEVEMENT_UID]
    wrong = work_dir / "UFO Defense"
    wrong_missdat = wrong / "MISSDAT"
    wrong_missdat.mkdir(parents=True)
    (wrong_missdat / "MISSION.DAT").write_bytes(mission_record(5, size=170))
    (wrong_missdat / "MISSION2.DAT").write_bytes(mission_record(5, size=170))
    right = mission_folder.parent
    assert not product.check_save_folder(wrong)
    assert not achievement.save_validation.get_save_files_paths(wrong)
    assert not achievement.save_validation.evaluate_save_files(wrong)
    assert product.check_save_folder(right)
    core.game_set_save_folder(game.uid, wrong)
    monkeypatch.setattr(product, "potential_save_folder", [str(right)])
    core.recheck_all_achievements()
    assert game.save_folder == right
    assert product.check_ownership()
    assert not achievement.done
    (mission_folder / "MISSION2.DAT").write_bytes(mission_record())
    core.recheck_all_achievements()
    assert achievement.done
