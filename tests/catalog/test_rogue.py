import os
from pathlib import Path
from struct import pack

import pytest

from done_that.catalog.achievements.rogue_done.save_validation import (
    Implementation as RogueValidator,
)
from done_that.core.core import CONFIGS_DIR, Core, load_toml


def score_record(
    *, name=b"Adventurer\0\xff\x02\0", rank=3, gold=2000, fate=2, depth=26
):
    return pack("<38sHHHH", name, rank, gold, fate, depth)


@pytest.fixture
def rogue_core(profile_path):
    return Core(load_toml(CONFIGS_DIR / "no-dclimplode.toml"))


@pytest.mark.parametrize("config_name", ["all", "no-dclimplode"])
def test_rogue_catalog_entry(config_name, profile_path):
    if config_name == "all":
        pytest.importorskip("dclimplode")
    core = Core(load_toml(CONFIGS_DIR / f"{config_name}.toml"))

    game = core.games["rogue"]
    product = core.products["rogue_steam"]
    achievement = core.achievements["rogue_done"]
    assert (game.name.en, game.year, game.products) == ("Rogue", "1980", {product})
    assert (
        product.name.en,
        product.id_at_platform,
        product.platform.platform_name,
    ) == (
        "Rogue (Epyx DOS edition)",
        "1443430",
        "local",
    )
    assert achievement.game is game
    assert achievement.name.en == '"Rogue (1980)" is done!'
    assert isinstance(achievement.save_validation, RogueValidator)
    for text in (
        game.description,
        achievement.description,
        achievement.unlock_instructions,
    ):
        assert text is not None
        assert text.en
        assert set(text.translations) == {"ru", "fr"}


@pytest.mark.parametrize("preceding_scores", [0, 9])
def test_detects_winning_record(work_dir, preceding_scores):
    score_file = work_dir / "ROGUE.SCR"
    data = score_record(fate=ord("H"), depth=2) * preceding_scores + score_record()
    score_file.write_bytes(data)
    validator = RogueValidator()

    assert validator.get_save_files_paths(work_dir) == [score_file]
    assert validator.evaluate_save_files(work_dir) is True
    assert validator.done
    assert score_file.read_bytes() == data


@pytest.mark.parametrize(
    "record",
    [
        score_record(fate=ord("K"), depth=1),
        score_record(fate=1),
        score_record(fate=ord("H")),
        score_record(depth=25),
        score_record(name=b"\0unused"),
        score_record(name=b"A" * 38),
        score_record(rank=0),
        score_record(gold=0),
    ],
    ids=[
        "death",
        "quit",
        "death-at-amulet-level",
        "too-shallow",
        "empty-name",
        "unterminated-name",
        "zero-rank",
        "zero-gold",
    ],
)
def test_rejects_nonwinning_entries(work_dir, record):
    (work_dir / "ROGUE.SCR").write_bytes(record)
    validator = RogueValidator()

    assert validator.evaluate_save_files(work_dir) is False
    assert not validator.done


@pytest.mark.parametrize(
    "data",
    [None, b"", score_record() + b"x", score_record() * 11, bytes(46)],
    ids=["missing", "empty", "partial", "too-large", "corrupt-record"],
)
def test_rejects_invalid_score_tables(rogue_core, work_dir, data):
    if data is not None:
        (work_dir / "ROGUE.SCR").write_bytes(data)
    validator = RogueValidator()

    assert not rogue_core.products["rogue_steam"].check_save_folder(work_dir)
    assert validator.get_save_files_paths(work_dir) == []
    assert validator.evaluate_save_files(work_dir) is False
    assert not validator.done


def test_handles_unreadable_score_table(rogue_core, work_dir, monkeypatch):
    score_file = work_dir / "ROGUE.SCR"
    score_file.write_bytes(score_record())
    original_open = Path.open

    def deny_score_file(path, *args, **kwargs):
        if path == score_file:
            raise PermissionError("Unreadable score table")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", deny_score_file)
    validator = RogueValidator()
    assert not rogue_core.products["rogue_steam"].check_save_folder(work_dir)
    assert validator.get_save_files_paths(work_dir) == []
    assert validator.evaluate_save_files(work_dir) is False


def test_selects_score_folder_or_installation_root(rogue_core, work_dir):
    install = work_dir / "custom_library" / "Rogue"
    score_folder = install / "c" / "ROGUE"
    score_folder.mkdir(parents=True)
    score_file = score_folder / "ROGUE.SCR"
    score_file.write_bytes(score_record(fate=ord("H"), depth=2))
    (work_dir / "ROGUE.SAV").write_bytes(score_record())
    validator = rogue_core.achievements["rogue_done"].save_validation

    product = rogue_core.products["rogue_steam"]
    assert not product.check_save_folder(work_dir)
    assert not product.check_save_folder(install / "c")
    assert rogue_core.game_set_save_folder("rogue", work_dir)
    assert rogue_core.game_set_save_folder("rogue", install / "c")
    assert not product.check_ownership()
    assert validator.get_save_files_paths(None) == []
    assert validator.evaluate_save_files(None) is False
    assert validator.evaluate_save_files(work_dir) is False
    for folder in (score_folder, install):
        assert rogue_core.game_set_save_folder("rogue", folder)
        assert rogue_core.games["rogue"].save_folder == folder
        assert validator.get_save_files_paths(folder) == [score_file]
        assert validator.evaluate_save_files(folder) is False


@pytest.mark.skipif(os.name != "nt", reason="Windows Steam paths")
@pytest.mark.parametrize("env_var", ["ProgramFiles(x86)", "ProgramFiles"])
def test_finds_default_steam_folder(rogue_core, work_dir, monkeypatch, env_var):
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        monkeypatch.setenv(variable, str(work_dir / variable))
    score_folder = work_dir / env_var / "Steam/steamapps/common/Rogue/c/ROGUE"
    score_folder.mkdir(parents=True)
    (score_folder / "ROGUE.SCR").write_bytes(score_record(fate=ord("H"), depth=2))

    assert rogue_core.game_autofill_game_save_path("rogue") == score_folder
    assert rogue_core.products["rogue_steam"].check_ownership()


def test_keeps_earned_achievement_after_score_is_replaced_or_deleted(
    rogue_core, work_dir
):
    score_file = work_dir / "ROGUE.SCR"
    score_file.write_bytes(score_record(depth=27))
    achievement = rogue_core.achievements["rogue_done"]
    validator = achievement.save_validation
    assert rogue_core.game_set_save_folder("rogue", work_dir)
    rogue_core.set_local_product_ownership("rogue_steam", True)

    rogue_core.evaluate_achievement("rogue_done")
    assert achievement.done
    assert validator.done

    score_file.write_bytes(score_record(fate=1))
    rogue_core.evaluate_achievement("rogue_done")
    assert validator.evaluate_save_files(work_dir) is False
    assert validator.done
    assert achievement.done

    score_file.unlink()
    rogue_core.evaluate_achievement("rogue_done")
    assert validator.evaluate_save_files(work_dir) is False
    assert validator.done
    assert achievement.done
    assert Core(rogue_core.config).achievements["rogue_done"].done
