from pathlib import Path

import pytest

from done_that.catalog.achievements.assassins_creed_done.save_validation import (
    Implementation,
)

FIGHT_OFFSET = 560
CREDITS_OFFSET = 740
EVENT_PREFIX = bytes.fromhex("00 00 00 03 00 00 00 00 01 34 97 9A 81 FF FF")
FIGHT_SIGNATURE = bytes.fromhex("AE 77 FE 88") + EVENT_PREFIX
CREDITS_SIGNATURE = bytes.fromhex("E1 90 EC 14") + EVENT_PREFIX


def make_save(
    *,
    flag=1,
    fight=True,
    credits=True,
    size=1024,
    fight_offset=FIGHT_OFFSET,
    credits_offset=CREDITS_OFFSET,
):
    data = bytearray(size)
    data[:4] = size.to_bytes(4, "big")
    data[4:8] = bytes.fromhex("12 34 FE DC")
    data[505] = flag
    for offset, signature, completed in (
        (fight_offset, FIGHT_SIGNATURE, fight),
        (credits_offset, CREDITS_SIGNATURE, credits),
    ):
        data[offset : offset + len(signature)] = signature
        data[offset + 69 : offset + 73] = b"\x00\x00\x00\x06"
        if completed:
            data[offset + 76 : offset + 79] = b"\x03\x01\x00"
    return data


@pytest.mark.parametrize(
    ("flag", "fight", "credits", "expected"),
    [
        (0, False, False, False),
        (1, True, False, False),
        (1, False, True, False),
        (0, True, True, False),
        (2, True, True, False),
        (1, True, True, True),
    ],
    ids=[
        "early",
        "after-fight",
        "credits-only",
        "no-flag",
        "invalid-flag",
        "completed",
    ],
)
def test_completion_requires_all_three_markers(
    work_dir, flag, fight, credits, expected
):
    save = make_save(flag=flag, fight=fight, credits=credits)
    (work_dir / "profile.sav").write_bytes(save)

    validator = Implementation()

    assert validator.evaluate_save_files(work_dir) is expected
    assert validator.done is expected


@pytest.mark.parametrize(
    "credits", [True, False], ids=["credits-watched", "credits-pending"]
)
def test_replayed_memory_still_requires_both_events_to_be_completed(work_dir, credits):
    save = make_save(credits=credits)
    save[FIGHT_OFFSET + 76] = 0
    save[CREDITS_OFFSET + 76] = 0
    (work_dir / "profile.sav").write_bytes(save)

    assert Implementation().evaluate_save_files(work_dir) is credits


def test_completion_accepts_different_file_sizes_and_record_offsets(work_dir):
    save = make_save(size=940, fight_offset=810, credits_offset=520)
    (work_dir / "profile.sav").write_bytes(save)

    assert Implementation().evaluate_save_files(work_dir)


@pytest.mark.parametrize(
    ("offset", "replacement"),
    [
        (0, b"\x00\x00\x04\x01"),
        (4, b"\x00"),
        (FIGHT_OFFSET + 4, b"\xff"),
        (CREDITS_OFFSET + 69, b"\x06\x00\x00\x00"),
        (CREDITS_OFFSET + 76, b"\x02\x01\x00"),
        (CREDITS_OFFSET + 77, b"\x00"),
        (CREDITS_OFFSET + 78, b"\x01"),
        (880, FIGHT_SIGNATURE),
        (880, CREDITS_SIGNATURE),
    ],
    ids=[
        "wrong-file-size",
        "wrong-save-signature",
        "wrong-event-prefix",
        "wrong-event-length",
        "wrong-mission-status",
        "incomplete-mission",
        "wrong-status-trailer",
        "duplicate-fight",
        "duplicate-credits",
    ],
)
def test_rejects_malformed_headers_and_events(work_dir, offset, replacement):
    save = make_save()
    save[offset : offset + len(replacement)] = replacement
    (work_dir / "profile.sav").write_bytes(save)

    assert not Implementation().evaluate_save_files(work_dir)


@pytest.mark.parametrize("size", [0, 7, 505, CREDITS_OFFSET + 71, CREDITS_OFFSET + 78])
def test_rejects_truncated_saves(work_dir, size):
    save = make_save()
    save[:4] = size.to_bytes(4, "big")
    (work_dir / "profile.sav").write_bytes(save[:size])

    assert not Implementation().evaluate_save_files(work_dir)


def test_missing_folder_and_non_save_entries(work_dir):
    validator = Implementation()
    assert not validator.evaluate_save_files(None)
    assert not validator.evaluate_save_files(work_dir / "missing")

    (work_dir / "directory.sav").mkdir()
    (work_dir / "profile.hdr").write_bytes(make_save())
    assert not validator.evaluate_save_files(work_dir)


def test_profiles_cannot_supply_each_others_markers(work_dir):
    (work_dir / "fight.sav").write_bytes(make_save(credits=False))
    (work_dir / "credits.sav").write_bytes(make_save(fight=False))

    assert not Implementation().evaluate_save_files(work_dir)


def test_unreadable_profile_does_not_hide_a_completed_profile(work_dir, monkeypatch):
    unreadable = work_dir / "unreadable.sav"
    completed = work_dir / "completed.sav"
    unreadable.touch()
    completed.write_bytes(make_save())
    validator = Implementation()
    monkeypatch.setattr(
        validator, "get_save_files_paths", lambda folder: [unreadable, completed]
    )
    read_bytes = Path.read_bytes

    def read_save(path):
        if path == unreadable:
            raise PermissionError(path)
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", read_save)

    assert validator.evaluate_save_files(work_dir)


@pytest.mark.parametrize(
    "malformed", [b"not an AC save", bytes(1024), make_save()[:-1]]
)
def test_unrelated_saves_are_not_valid_folders(work_dir, malformed, profile_path):
    from done_that.core import core as core_module

    config = core_module.load_toml(core_module.CONFIGS_DIR / "no-dclimplode.toml")
    product = core_module.Core(config).products["assassins_creed_steam"]

    (work_dir / "other.sav").write_bytes(malformed)
    assert not product.check_save_folder(work_dir)
    assert not Implementation().get_save_files_paths(work_dir)
    assert not Implementation().evaluate_save_files(work_dir)


def test_autodetect_skips_unrelated_sav_and_accepts_real_format(
    work_dir, profile_path, monkeypatch
):
    from done_that.core import core as core_module

    config = core_module.load_toml(core_module.CONFIGS_DIR / "no-dclimplode.toml")
    core = core_module.Core(config)
    game = core.games["assassins_creed"]
    product = core.products["assassins_creed_steam"]
    achievement = core.achievements["assassins_creed_done"]
    wrong = work_dir / "other"
    right = work_dir / "correct"
    wrong.mkdir()
    right.mkdir()
    (wrong / "unrelated.sav").write_bytes(b"other game")
    (right / "valid.sav").write_bytes(make_save(flag=0, fight=False, credits=False))
    assert product.check_save_folder(right)
    assert not product.check_save_folder(wrong)
    core.game_set_save_folder(game.uid, wrong)
    monkeypatch.setattr(product, "potential_save_folder", [str(right)])
    core.recheck_all_achievements()
    assert game.save_folder == right
    assert product.check_ownership()
    assert not achievement.done
    (right / "valid.sav").write_bytes(make_save())
    core.recheck_all_achievements()
    assert achievement.done
