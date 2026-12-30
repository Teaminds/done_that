from textwrap import dedent

import pytest

from done_that import __main__ as cli
from done_that.core.components.utils import ConfigError
from done_that.core.core import Core


@pytest.mark.parametrize(
    ("rule", "expected"),
    [
        ({"mode": "all"}, {"sample_achievement", "unearned_achievement"}),
        ({"mode": "none"}, set()),
        ({"mode": "only", "ids": ["sample_achievement"]}, {"sample_achievement"}),
        ({"mode": "except", "ids": ["sample_achievement"]}, {"unearned_achievement"}),
        ({"mode": "only", "ids": []}, set()),
        ({"mode": "except", "ids": []}, {"sample_achievement", "unearned_achievement"}),
    ],
    ids=["all", "none", "only", "except", "only-empty", "except-empty"],
)
def test_catalog_applies_achievement_filters(synthetic_catalog_config, rule, expected):
    core = Core(synthetic_catalog_config | {"achievements": rule})

    assert set(core.achievements) == expected
    game = core.games["sample_game"]
    product = core.products["sample_product"]
    assert game.products == {product}
    assert product.platform is core.platforms["local"]
    assert all(achievement.game is game for achievement in core.achievements.values())


@pytest.mark.parametrize(
    ("excluded", "remaining"),
    [
        ("platforms", (set(), set(), set())),
        ("products", ({"local"}, set(), set())),
        ("games", ({"local"}, {"sample_product"}, set())),
    ],
)
def test_catalog_excludes_records_whose_dependencies_are_filtered_out(
    synthetic_catalog_config, excluded, remaining
):
    core = Core(synthetic_catalog_config | {excluded: {"mode": "none"}})

    assert (set(core.platforms), set(core.products), set(core.games)) == remaining
    assert core.achievements == {}


def test_catalog_keeps_a_game_with_a_product_and_skips_orphaned_records(
    synthetic_catalog, synthetic_catalog_config
):
    game_config = synthetic_catalog / "games/sample_game/config.toml"
    game_config.write_text(
        dedent(
            """
            name = "Sample game"
            products = ["missing_edition", "sample_product"]
            year = "2000"
            """
        ),
        encoding="utf-8",
    )
    orphan_game = synthetic_catalog / "games/orphan_game"
    orphan_game.mkdir()
    (orphan_game / "config.toml").write_text(
        dedent(
            """
            name = "Orphan game"
            products = ["missing_edition"]
            year = "2001"
            """
        ),
        encoding="utf-8",
    )
    orphan_achievement = synthetic_catalog / "achievements/orphan_achievement"
    orphan_achievement.mkdir()
    (orphan_achievement / "save_validation.py").touch()
    (orphan_achievement / "config.toml").write_text(
        dedent(
            """
            game = "orphan_game"
            name = "Orphan achievement"
            description = "Sample achievement"
            """
        ),
        encoding="utf-8",
    )

    core = Core(synthetic_catalog_config)

    assert set(core.games) == {"sample_game"}
    assert core.games["sample_game"].products == {core.products["sample_product"]}
    assert set(core.achievements) == {"sample_achievement", "unearned_achievement"}


def test_catalog_skips_drafts_with_missing_configs_or_implementations(
    synthetic_catalog, synthetic_catalog_config
):
    (synthetic_catalog / "platforms/draft").mkdir()
    (synthetic_catalog / "games/draft").mkdir()
    (synthetic_catalog / "achievements/README.txt").touch()
    for section, existing in (
        ("products", "sample_product"),
        ("achievements", "sample_achievement"),
    ):
        base = synthetic_catalog / section
        draft = base / "draft"
        draft.mkdir()
        config = (base / existing / "config.toml").read_bytes()
        (draft / "config.toml").write_bytes(config)

    core = Core(synthetic_catalog_config)

    assert set(core.platforms) == {"local"}
    assert set(core.products) == {"sample_product"}
    assert set(core.games) == {"sample_game"}
    assert set(core.achievements) == {"sample_achievement", "unearned_achievement"}


@pytest.mark.parametrize(
    ("section", "uid"),
    [
        ("platforms", "local"),
        ("products", "sample_product"),
        ("games", "sample_game"),
        ("achievements", "unearned_achievement"),
    ],
)
def test_excluded_catalog_config_is_skipped_before_its_toml_is_read(
    synthetic_catalog, synthetic_catalog_config, section, uid
):
    path = synthetic_catalog / section / uid / "config.toml"
    path.write_text("broken = [", encoding="utf-8")
    rule = {"mode": "except", "ids": [uid]}

    core = Core(synthetic_catalog_config | {section: rule})
    assert uid not in getattr(core, section)

    with pytest.raises(ConfigError) as error:
        Core(synthetic_catalog_config)
    assert f"{path} | Invalid TOML:" in str(error.value)


def test_achievement_metadata_is_skipped_when_its_game_is_filtered_out(
    synthetic_catalog, synthetic_catalog_config
):
    source = synthetic_catalog / "games/sample_game/config.toml"
    excluded = synthetic_catalog / "games/excluded_game/config.toml"
    excluded.parent.mkdir()
    excluded.write_bytes(source.read_bytes())
    achievement = synthetic_catalog / "achievements/unearned_achievement/config.toml"
    achievement.write_text('game = "excluded_game"\nname = 42\n', encoding="utf-8")

    rule = {"mode": "except", "ids": ["excluded_game"]}
    core = Core(synthetic_catalog_config | {"games": rule})
    assert set(core.achievements) == {"sample_achievement"}

    with pytest.raises(ConfigError) as error:
        Core(synthetic_catalog_config)
    assert f"{achievement} | $.name |" in str(error.value)


def test_catalog_filters_translations_and_preserves_the_english_fallback(
    synthetic_catalog, synthetic_catalog_config
):
    (synthetic_catalog / "config.toml").write_text(
        dedent(
            """
            [how_it_works_page.title]
            en = "Help"
            fr = "Aide"
            ru = "Help in Russian"

            [how_it_works_page.content]
            en = "Pick a save"
            fr = "Choisir une sauvegarde"
            ru = "Help text in Russian"
            """
        ),
        encoding="utf-8",
    )
    achievement_dir = synthetic_catalog / "achievements/sample_achievement"
    (achievement_dir / "config.toml").write_text(
        dedent(
            """
            game = "sample_game"
            description = "Sample achievement"

            [name]
            en = "Finish"
            fr = "Terminer"
            ru = "Finish in Russian"

            [unlock_instructions]
            en = "Finish the quest"
            fr = "Terminer la quête"
            ru = "Instructions in Russian"

            [images]
            achieved = "images/earned.png"
            """
        ),
        encoding="utf-8",
    )

    languages = {"mode": "only", "ids": ["fr"]}
    core = Core(synthetic_catalog_config | {"languages": languages})
    achievement = core.achievements["sample_achievement"]
    assert achievement.unlock_instructions is not None

    for text, english, french in (
        (core.how_it_works_title, "Help", "Aide"),
        (core.how_it_works_content, "Pick a save", "Choisir une sauvegarde"),
        (achievement.name, "Finish", "Terminer"),
        (achievement.unlock_instructions, "Finish the quest", "Terminer la quête"),
    ):
        assert text.get_localized_by_code("en") == english
        assert text.get_localized_by_code("fr") == french
        assert text.get_localized_by_code("ru") == english
    assert achievement.images == {"achieved": achievement_dir / "images/earned.png"}


@pytest.mark.parametrize(
    ("mode", "kept"),
    [("only", "manual"), ("except", "artwork")],
)
def test_catalog_applies_contribution_filter_to_project_and_achievement(
    synthetic_catalog, synthetic_catalog_config, mode, kept
):
    credits = dedent(
        """
        [contributions.manual]
        contribution_type = "source"
        who_name = "Sample manual"
        description = "Instructions"

        [contributions.artwork]
        contribution_type = "asset"
        who_name = "Sample artist"
        description = "Artwork"
        licenses = { License = "sample.txt" }
        """
    )
    (synthetic_catalog / "config.toml").write_text(credits, encoding="utf-8")
    achievement_dir = synthetic_catalog / "achievements/sample_achievement"
    achievement_config = achievement_dir / "config.toml"
    contents = achievement_config.read_text(encoding="utf-8")
    achievement_config.write_text(contents + credits, encoding="utf-8")

    rule = {"mode": mode, "ids": ["manual"]}
    core = Core(synthetic_catalog_config | {"contributions": rule})

    project_credits = core.credits["project"]
    assert [entry.uid for entry in project_credits] == [kept]
    achievement_credits = core.achievements["sample_achievement"].contributions
    assert achievement_credits is not None
    assert achievement_credits == core.credits["sample_achievement"]
    assert [entry.uid for entry in achievement_credits] == [kept]
    for entries, directory in (
        (project_credits, synthetic_catalog),
        (achievement_credits, achievement_dir),
    ):
        expected_licenses = (
            {"License": directory / "licenses/sample.txt"} if kept == "artwork" else {}
        )
        assert entries[0].licenses == expected_licenses


def test_component_credits_use_their_own_license_directories(
    synthetic_catalog, synthetic_catalog_config
):
    for component in ("core", "gui"):
        directory = synthetic_catalog.with_name(component)
        directory.mkdir()
        (directory / "contributions.toml").write_text(
            dedent(
                f"""
                [{component}_asset]
                contribution_type = "asset"
                who_name = "Sample asset"
                description = "Sample description"
                licenses = {{ MIT = "sample.txt" }}
                """
            ),
            encoding="utf-8",
        )

    core = Core(synthetic_catalog_config)
    assert {entry.uid: entry.licenses for entry in core.credits["project"]} == {
        f"{component}_asset": {
            "MIT": synthetic_catalog.with_name(component) / "licenses/sample.txt"
        }
        for component in ("core", "gui")
    }

    rule = {"mode": "only", "ids": ["gui_asset"]}
    filtered = Core(synthetic_catalog_config | {"contributions": rule})
    assert [entry.uid for entry in filtered.credits["project"]] == ["gui_asset"]


@pytest.mark.parametrize(
    ("rule", "field"),
    [
        ({"mode": "invalid"}, "$.achievements.mode"),
        ({"mode": "only"}, "$.achievements"),
        ({"mode": "except"}, "$.achievements"),
        ({"mode": "all", "ids": ["sample_achievement"]}, "$.achievements"),
        ({"mode": "none", "ids": []}, "$.achievements"),
        ({"mode": "only", "ids": [""]}, "$.achievements.ids[0]"),
    ],
    ids=[
        "unknown-mode",
        "only-no-ids",
        "except-no-ids",
        "all-with-ids",
        "none-with-ids",
        "empty-id",
    ],
)
def test_invalid_filter_reports_where_to_fix_it(
    synthetic_catalog_config, profile_path, rule, field
):
    with pytest.raises(ValueError) as error:
        Core(synthetic_catalog_config | {"achievements": rule})

    assert f"including_config | {field} |" in str(error.value)
    assert not profile_path.exists()


@pytest.mark.parametrize(
    ("filename", "old", "new", "field"),
    [
        (
            "config.toml",
            "",
            '[how_it_works_page]\ntitle = "Help"\n',
            "$.how_it_works_page",
        ),
        (
            "products/sample_product/config.toml",
            'platform = "local"',
            'platform = "unsupported"',
            "$.platform",
        ),
        ("games/sample_game/config.toml", 'year = "2000"', "year = 2000", "$.year"),
        (
            "achievements/sample_achievement/config.toml",
            "",
            '\n[images]\nunknown = "icon.png"\n',
            "$.images",
        ),
    ],
    ids=["catalog", "product", "game", "achievement"],
)
def test_invalid_catalog_metadata_reports_the_file_and_field(
    synthetic_catalog, synthetic_catalog_config, profile_path, filename, old, new, field
):
    path = synthetic_catalog / filename
    contents = path.read_text(encoding="utf-8")
    contents = contents.replace(old, new, 1) if old else contents + new
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError) as error:
        Core(synthetic_catalog_config)

    assert f"{path} | {field} |" in str(error.value)
    assert not profile_path.exists()


def test_malformed_toml_reports_the_source_file(
    synthetic_catalog, synthetic_catalog_config, profile_path
):
    path = synthetic_catalog / "products/sample_product/config.toml"
    path.write_text('name = "Sample edition"\nplatform = [', encoding="utf-8")

    with pytest.raises(ConfigError) as error:
        Core(synthetic_catalog_config)

    assert f"{path} | Invalid TOML:" in str(error.value)
    assert not profile_path.exists()


def test_cli_reports_the_selected_config_and_filter_errors(monkeypatch, capsys, work_dir):
    config_path = work_dir / "broken.toml"
    config_path.write_text(
        '[achievements]\nmode = "all"\nids = ["sample_achievement"]\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(cli, "CONFIGS_DIR", work_dir)
    monkeypatch.setattr("sys.argv", ["done_that", "--config", "broken"])

    assert cli.main() == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("Configuration error\n")
    assert f"{config_path} | $ | 'platforms' is a required property" in captured.err
    assert (
        f"{config_path} | $.achievements | "
        "'ids' is only allowed with mode 'only' or 'except'" in captured.err
    )


def test_cli_reports_syntax_error_with_file_and_line(monkeypatch, capsys, work_dir):
    config_path = work_dir / "all.toml"
    config_path.write_text('[achievements]\nmode = @\n', encoding="utf-8")
    monkeypatch.setattr(cli, "CONFIGS_DIR", work_dir)
    monkeypatch.setattr("sys.argv", ["done_that"])

    assert cli.main() == 1
    assert capsys.readouterr().err == (
        f"Configuration error\n{config_path} | Invalid TOML: "
        "Invalid value (at line 2, column 8)\n"
    )


def test_invalid_localized_text_reports_the_nested_field(
    synthetic_catalog, synthetic_catalog_config
):
    path = synthetic_catalog / "games/sample_game/config.toml"
    contents = path.read_text(encoding="utf-8")
    path.write_text(
        contents.replace(
            'name = "Sample game"', 'name = { en = "Sample game", ru = { en = "Wrong" } }'
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError) as error:
        Core(synthetic_catalog_config)

    assert str(error.value) == (
        f"{path} | $.name.ru | {{'en': 'Wrong'}} is not of type 'string'"
    )
