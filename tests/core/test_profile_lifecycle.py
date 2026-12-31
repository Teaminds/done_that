import json
from functools import partial
from pathlib import Path
from unittest.mock import patch

import pytest

from done_that.core.core import Core


@pytest.fixture
def saved_core(synthetic_catalog_config, profile_path, work_dir):
    core = Core(synthetic_catalog_config)
    folder = work_dir / "Сохранения игры"
    folder.mkdir()
    product = core.products["sample_product"]
    (folder / f"{product.id_at_platform}.save").touch()
    assert core.game_set_save_folder("sample_game", folder)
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
        achievement.save_validation.evaluate_save_files.assert_not_called()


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


def test_missing_save_folder_does_not_revoke_restored_progress(
    saved_core, synthetic_catalog_config
):
    folder = saved_core.games["sample_game"].save_folder
    product_id = saved_core.products["sample_product"].id_at_platform
    (folder / f"{product_id}.save").unlink()
    folder.rmdir()

    restored = Core(synthetic_catalog_config)

    assert restored.games["sample_game"].save_folder is None
    assert restored.products["sample_product"].check_ownership()
    assert restored.achievements["sample_achievement"].done


@pytest.mark.parametrize("excluded_section", ["achievements", "platforms"])
def test_profile_retains_excluded_progress_until_content_is_enabled_again(
    saved_core, synthetic_catalog_config, profile_path, excluded_section
):
    original = json.loads(profile_path.read_text(encoding="utf-8"))
    product_id = saved_core.products["sample_product"].id_at_platform
    if excluded_section == "achievements":
        restriction = {"mode": "except", "ids": ["sample_achievement"]}
        visible = {"unearned_achievement"}
    else:
        restriction = {"mode": "none"}
        visible = set()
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
        if excluded_section == "platforms":
            assert profile["owned_products_local"] == []
            assert product_id in profile["non_actual_save_data"]["owned_products_local"]
        else:
            assert product_id in profile["owned_products_local"]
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


@pytest.mark.parametrize(
    "corruption", ["truncated-json", "missing-field", "invalid-signature"]
)
def test_profile_recovers_defaults_from_corrupt_data(
    saved_core, synthetic_catalog_config, profile_path, corruption
):
    if corruption == "truncated-json":
        invalid = '{"profile":'
    else:
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        if corruption == "missing-field":
            del profile["achievements"]
        else:
            profile["sig"] = ""
        invalid = json.dumps(profile)
    profile_path.write_text(invalid, encoding="utf-8")

    recovered = Core(synthetic_catalog_config)

    assert recovered.profile.uid != saved_core.profile.uid
    assert recovered.profile.language == "en"
    assert recovered.profile.catalog_view == "grid"
    assert recovered.profile.hidden_achievement_states == set()
    assert not recovered.products["sample_product"].check_ownership()
    assert not recovered.achievements["sample_achievement"].done
    assert Core(synthetic_catalog_config).profile.uid == recovered.profile.uid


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
