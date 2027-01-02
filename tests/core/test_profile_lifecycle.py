import json
from functools import partial
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from done_that.app_info import read_app_info
from done_that.core.components.save_system import SaveSystem
from done_that.core.components.utils import (
    ConfigError,
    load_toml,
    sign,
    validate_config,
)
from done_that.core.core import CONFIGS_DIR, Core


@pytest.fixture
def saved_core(synthetic_catalog_config, profile_path, work_dir):
    core = Core(synthetic_catalog_config)
    folder = work_dir / "Сохранения игры"
    folder.mkdir()
    product = core.products["sample_product"]
    (folder / f"{product.id_at_platform}.save").touch()
    assert core.game_set_save_folder("sample_game", folder)
    core.set_local_product_ownership(product.uid, True)
    core.evaluate_achievement("sample_achievement")
    assert core.achievements["sample_achievement"].done
    core.update_language("fr")
    core.update_catalog_preferences("list", {"not_owned", "achieved"})
    return core


def test_profile_restores_state_on_restart(saved_core, synthetic_catalog_config):
    saved_core.update_theme("dark")
    restored = Core(synthetic_catalog_config)

    assert restored.profile.uid == saved_core.profile.uid
    assert restored.profile.language == "fr"
    assert restored.profile.theme == "dark"
    assert restored.profile.catalog_view == "list"
    assert restored.profile.hidden_achievement_states == {"not_owned", "achieved"}
    assert restored.products["sample_product"].check_ownership()
    expected_folder = saved_core.games["sample_game"].save_folder
    assert restored.games["sample_game"].save_folder == expected_folder
    assert restored.achievements["sample_achievement"].done
    assert not restored.achievements["unearned_achievement"].done
    for achievement in restored.achievements.values():
        method = achievement.save_validation.evaluate_save_files
        assert isinstance(method, Mock)
        method.assert_not_called()


def test_profile_without_catalog_preferences_or_theme_loads_with_defaults(
    saved_core, synthetic_catalog_config, profile_path
):
    previous = json.loads(profile_path.read_text(encoding="utf-8"))
    del previous["profile"]["catalog"]
    del previous["profile"]["theme"]
    profile_path.write_text(json.dumps(previous), encoding="utf-8")

    restored = Core(synthetic_catalog_config)

    assert restored.profile.uid == saved_core.profile.uid
    assert restored.profile.language == "fr"
    assert restored.profile.theme == "light"
    assert restored.profile.catalog_view == "grid"
    assert restored.profile.hidden_achievement_states == set()
    assert restored.products["sample_product"].check_ownership()
    assert restored.achievements["sample_achievement"].done


def test_missing_save_folder_is_restored_without_probing_the_path(
    saved_core, synthetic_catalog_config, profile_path, monkeypatch
):
    folder = saved_core.games["sample_game"].save_folder
    product = saved_core.products["sample_product"]
    (folder / f"{product.id_at_platform}.save").unlink()
    folder.rmdir()
    check_folder = Mock(side_effect=AssertionError("Profile loading probed a path"))
    monkeypatch.setattr(type(product), "check_save_folder", check_folder)

    restored = Core(synthetic_catalog_config)

    check_folder.assert_not_called()
    assert restored.games["sample_game"].save_folder == folder
    written = json.loads(profile_path.read_bytes())
    assert written["achievements"]["sample_achievement"]["save_folder"] == str(folder)
    assert restored.products["sample_product"].check_ownership()
    assert restored.achievements["sample_achievement"].done


@pytest.mark.parametrize("excluded_section", ["achievements", "platforms", "products"])
def test_profile_retains_excluded_progress_until_content_is_enabled_again(
    saved_core, synthetic_catalog_config, profile_path, excluded_section
):
    original = json.loads(profile_path.read_text(encoding="utf-8"))
    product_uid = saved_core.products["sample_product"].uid
    product_excluded = excluded_section != "achievements"
    if product_excluded:
        restriction = {"mode": "none"}
        visible = set()
    else:
        restriction = {"mode": "except", "ids": ["sample_achievement"]}
        visible = {"unearned_achievement"}
    restricted_config = synthetic_catalog_config | {excluded_section: restriction}
    expected_inactive = {
        uid: record
        for uid, record in original["achievements"].items()
        if uid not in visible
    }

    for _ in range(2):
        limited = Core(restricted_config)
        assert limited.profile.uid == saved_core.profile.uid
        assert set(limited.achievements) == visible
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        assert profile["non_actual_save_data"]["achievements"] == expected_inactive
        assert set(profile["achievements"]) == visible
        if product_excluded:
            assert profile["owned_products_local"] == []
            assert profile["non_actual_save_data"]["owned_products_local"] == [
                product_uid
            ]
        else:
            assert profile["owned_products_local"] == [product_uid]
            assert profile["non_actual_save_data"]["owned_products_local"] == []

    restored = Core(synthetic_catalog_config)

    assert restored.profile.uid == saved_core.profile.uid
    assert restored.achievements["sample_achievement"].done
    assert not restored.achievements["unearned_achievement"].done
    assert restored.products["sample_product"].check_ownership()
    rewritten = json.loads(profile_path.read_text(encoding="utf-8"))
    assert rewritten["profile"] == original["profile"]
    assert rewritten["achievements"] == original["achievements"]
    assert rewritten["owned_products_local"] == original["owned_products_local"]
    assert rewritten["non_actual_save_data"] == {
        "achievements": {},
        "owned_products_local": [],
    }


@pytest.mark.parametrize("corruption", ["truncated-json", "invalid-signature"])
def test_corrupt_profile_is_backed_up_before_replacement(
    saved_core, synthetic_catalog_config, profile_path, corruption
):
    if corruption == "truncated-json":
        invalid = b'{"profile":'
    else:
        profile = json.loads(profile_path.read_bytes())
        profile["sig"] = "0" * 64
        invalid = json.dumps(profile).encode("utf-8")
    profile_path.write_bytes(invalid)

    recovered = Core(synthetic_catalog_config)

    (backup,) = profile_path.parent.glob("save_backup_*.json")
    assert backup.read_bytes() == invalid
    assert recovered.profile.uid != saved_core.profile.uid
    assert not recovered.products["sample_product"].check_ownership()
    assert not recovered.achievements["sample_achievement"].done
    replacement = json.loads(profile_path.read_bytes())
    assert replacement["profile"]["uid"] == str(recovered.profile.uid)
    assert replacement["save_version"] == 1


@pytest.mark.parametrize("field", ["achievements", "app_version"])
def test_profile_missing_required_field_is_rejected_without_overwriting(
    saved_core, synthetic_catalog_config, profile_path, field
):
    profile = json.loads(profile_path.read_bytes())
    del profile[field]
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    previous = profile_path.read_bytes()

    with pytest.raises(ConfigError, match=f"'{field}' is a required property"):
        Core(synthetic_catalog_config)

    assert profile_path.read_bytes() == previous


def test_unknown_save_version_is_rejected_without_overwriting(
    saved_core, synthetic_catalog_config, profile_path
):
    profile = json.loads(profile_path.read_bytes())
    profile["save_version"] = 2
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    previous = profile_path.read_bytes()

    with pytest.raises(KeyError):
        Core(synthetic_catalog_config)

    assert profile_path.read_bytes() == previous


def profile_signature(data, *, legacy=False):
    fields = {
        "profile_id": data["profile"]["uid"],
        "achievements": data["achievements"],
        "non_actual_save_data": data["non_actual_save_data"],
    }
    if legacy:
        fields["format"] = "done_that_save_v1"
    return sign(fields)


def test_new_profile_matches_current_schema_and_signature(core, profile_path):
    saved = json.loads(profile_path.read_bytes())
    assert validate_config(SaveSystem.validation_schemes[1], saved, str(profile_path))
    assert saved["save_version"] == 1
    assert saved["app_version"] == read_app_info()[0]
    assert saved["sig"] == profile_signature(saved)
    assert saved["owned_products_local"] == []


@pytest.fixture
def legacy_profile(profile_path, work_dir):
    data = {
        "profile": {
            "uid": "aab98940-0c51-448a-8c5a-d410c551522d",
            "language": "fr",
            "theme": "dark",
            "catalog": {"view": "list", "hidden_states": ["achieved"]},
        },
        "owned_products_local": ["7760", "15100", "unknown-active"],
        "achievements": {
            "x_com_ufo_defense_1994_done": {
                "save_folder": str(work_dir / "Sauvegardes"),
                "done": True,
            }
        },
        "non_actual_save_data": {
            "owned_products_local": ["10110", "7650", "1443430", "unknown-inactive"],
            "achievements": {
                "unavailable_achievement": {
                    "save_folder": str(work_dir / "Other saves"),
                    "done": True,
                }
            },
        },
    }
    data["sig"] = profile_signature(data, legacy=True)
    profile_path.write_text(json.dumps(data), encoding="utf-8")
    return data


def test_legacy_profile_migrates_on_startup_and_only_backs_up_once(
    legacy_profile, profile_path
):
    original = profile_path.read_bytes()
    config = load_toml(CONFIGS_DIR / "no-dclimplode.toml")
    core = Core(config)

    (backup,) = profile_path.parent.glob("save_backup_*.json")
    assert backup.read_bytes() == original
    saved = json.loads(profile_path.read_bytes())
    assert validate_config(SaveSystem.validation_schemes[1], saved, str(profile_path))
    assert saved["save_version"] == 1
    assert saved["app_version"] == read_app_info()[0]
    assert saved["sig"] == profile_signature(saved)
    assert saved["sig"] != legacy_profile["sig"]
    assert saved["profile"] == legacy_profile["profile"]
    # assert saved["achievements"] == legacy_profile["achievements"]
    for uid, achievement in legacy_profile["achievements"].items():
        assert saved["achievements"][uid] == achievement
    expected_owned = {
        "space_quest_collection_2016_steam",
        "x_com_ufo_defense_steam",
        "assassins_creed_steam",
        "x_com_terror_from_the_deep_steam",
        "rogue_steam",
        "unknown-active",
        "unknown-inactive",
    }
    active = expected_owned & core.products.keys()
    assert set(saved["owned_products_local"]) == active
    assert (
        set(saved["non_actual_save_data"]["owned_products_local"])
        == expected_owned - active
    )
    assert core.products["x_com_ufo_defense_steam"].check_ownership()
    assert core.products["space_quest_collection_2016_steam"].check_ownership()
    assert core.achievements["x_com_ufo_defense_1994_done"].done
    assert (
        saved["non_actual_save_data"]["achievements"]
        == legacy_profile["non_actual_save_data"]["achievements"]
    )

    with patch.object(SaveSystem, "backup_save_file") as backup_save:
        Core(config)
        backup_save.assert_not_called()
    assert json.loads(profile_path.read_bytes()) == saved


def test_legacy_profile_signature_is_checked_before_migration(
    legacy_profile, profile_path
):
    legacy_profile["profile"]["uid"] = "70abe587-4840-4272-955b-908922fb7585"
    invalid = json.dumps(legacy_profile).encode("utf-8")
    profile_path.write_bytes(invalid)

    assert SaveSystem(profile_path, 1).load() == {}

    assert profile_path.read_bytes() == invalid
    (backup,) = profile_path.parent.glob("save_backup_*.json")
    assert backup.read_bytes() == invalid


def test_failed_migration_leaves_legacy_profile_intact(legacy_profile, profile_path):
    original = profile_path.read_bytes()
    config = load_toml(CONFIGS_DIR / "no-dclimplode.toml")

    with patch.object(
        Path, "replace", side_effect=PermissionError("Profile is locked")
    ):
        with pytest.raises(PermissionError, match="Profile is locked"):
            Core(config)

    assert profile_path.read_bytes() == original
    (backup,) = profile_path.parent.glob("save_backup_*.json")
    assert backup.read_bytes() == original


def test_profile_with_a_non_object_root_is_rejected_without_overwriting(
    synthetic_catalog_config, profile_path
):
    profile_path.write_bytes(b"[]")

    with pytest.raises(ValueError):
        Core(synthetic_catalog_config)

    assert profile_path.read_bytes() == b"[]"


def test_unreadable_profile_is_left_intact(
    saved_core, synthetic_catalog_config, profile_path, monkeypatch
):
    previous = profile_path.read_bytes()
    open_file = Path.open

    def open_except_profile(path, *args, **kwargs):
        if path == profile_path:
            raise PermissionError("Profile is unreadable")
        return open_file(path, *args, **kwargs)

    with monkeypatch.context() as overrides:
        overrides.setattr(Path, "open", open_except_profile)
        with pytest.raises(PermissionError, match="Profile is unreadable"):
            Core(synthetic_catalog_config)

    assert profile_path.read_bytes() == previous


@pytest.mark.parametrize("setting", ["language", "theme", "catalog", "ownership"])
def test_failed_profile_replace_rolls_back_settings_and_allows_retry(
    saved_core, synthetic_catalog_config, profile_path, setting
):
    updates = {
        "language": partial(saved_core.update_language, "ru"),
        "theme": partial(saved_core.update_theme, "dark"),
        "catalog": partial(saved_core.update_catalog_preferences, "grid", set()),
        "ownership": partial(
            saved_core.set_local_product_ownership, "sample_product", False
        ),
    }
    update = updates[setting]
    previous = profile_path.read_bytes()
    preferences = saved_core.profile.export()

    with patch.object(
        Path, "replace", autospec=True, side_effect=PermissionError("Profile is locked")
    ) as replace:
        with pytest.raises(PermissionError, match="Profile is locked"):
            update()
        replace.assert_called_once()
        assert replace.call_args.args[1] == profile_path

    assert saved_core.profile.export() == preferences
    assert saved_core.products["sample_product"].check_ownership()
    assert profile_path.read_bytes() == previous

    update()
    restored = Core(synthetic_catalog_config)

    assert restored.profile.language == ("ru" if setting == "language" else "fr")
    assert restored.profile.theme == ("dark" if setting == "theme" else "light")
    assert restored.profile.catalog_view == ("grid" if setting == "catalog" else "list")
    assert restored.profile.hidden_achievement_states == (
        set() if setting == "catalog" else {"not_owned", "achieved"}
    )
    owned = restored.products["sample_product"].check_ownership()
    assert owned is (setting != "ownership")
    assert restored.achievements["sample_achievement"].done


def test_old_filename_is_imported_without_changing_it(legacy_profile, profile_path):
    old_path = profile_path.with_name("profile.json")
    profile_path.replace(old_path)
    original = old_path.read_bytes()
    config = load_toml(CONFIGS_DIR / "no-dclimplode.toml")
    core = Core(config)
    assert old_path.read_bytes() == original
    assert profile_path.is_file()
    assert str(core.profile.uid) == legacy_profile["profile"]["uid"]
    assert core.achievements["x_com_ufo_defense_1994_done"].done
    assert core.products["x_com_ufo_defense_steam"].check_ownership()
    assert len(list(profile_path.parent.glob("save_backup_*.json"))) == 1

    # An older executable may rewrite profile.json, but not save.json.
    old_path.write_text("{}", encoding="utf-8")
    restarted = Core(config)
    assert restarted.profile.uid == core.profile.uid
    assert restarted.achievements["x_com_ufo_defense_1994_done"].done
    assert len(list(profile_path.parent.glob("save_backup_*.json"))) == 1


def test_existing_version_one_old_filename_is_imported(
    saved_core, synthetic_catalog_config, profile_path
):
    old_path = profile_path.with_name("profile.json")
    profile_path.replace(old_path)
    original = old_path.read_bytes()
    restored = Core(synthetic_catalog_config)
    assert old_path.read_bytes() == original
    assert restored.get_save_dict() == saved_core.get_save_dict()
    assert json.loads(profile_path.read_bytes()) == json.loads(original)


def test_bad_new_save_does_not_fall_back_to_old_profile(
    saved_core, synthetic_catalog_config, profile_path
):
    old_path = profile_path.with_name("profile.json")
    old_path.write_bytes(profile_path.read_bytes())
    profile_path.write_text("{}", encoding="utf-8")
    with pytest.raises(ConfigError):
        Core(synthetic_catalog_config)
    assert profile_path.read_bytes() == b"{}"


def test_debug_hook_places_flag_before_end_of_options(monkeypatch):
    import argparse
    import runpy
    import sys

    monkeypatch.setattr(sys, "argv", ["DoneThat-debug.exe", "--", "argument"])
    runpy.run_path(str(Path(__file__).resolve().parents[2] / "debug_runtime.py"))
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug", action="store_true")
    args, _ = parser.parse_known_args()
    assert args.debug
