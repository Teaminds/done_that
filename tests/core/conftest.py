from pathlib import Path
from textwrap import dedent
from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest

from done_that.catalog.platforms.local.platform import PlatformLocal
from done_that.core import core as core_module
from done_that.core.components.achievement import Achievement
from done_that.core.components.game import Game
from done_that.core.components.localized_text import LocalizedText
from done_that.core.components.product import Product
from done_that.core.components.save_validation import SaveValidation


class MarkerProduct(Product):
    def check_save_folder(self, folder: Path) -> bool:
        return (folder / f"{self.id_at_platform}.save").is_file()


def make_passing_validator():
    validator = create_autospec(SaveValidation, instance=True)
    validator.evaluate_save_files.return_value = True
    return validator


@pytest.fixture
def profile_path(monkeypatch, work_dir):
    path = work_dir / "profile.json"
    monkeypatch.setattr(core_module, "PROFILE_PATH", path)
    return path


@pytest.fixture
def core(profile_path):
    config = core_module.load_toml(
        core_module.CONFIGS_DIR / "local_with_nothing_else.toml"
    )
    return core_module.Core(config)


@pytest.fixture
def synthetic_catalog(monkeypatch, work_dir, profile_path):
    catalog = work_dir / "catalog"

    def write_catalog_file(relative_path, contents=""):
        path = catalog / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dedent(contents), encoding="utf-8")

    write_catalog_file("config.toml")
    write_catalog_file("platforms/local/platform.py")
    write_catalog_file("products/sample_product/product.py")
    write_catalog_file(
        "products/sample_product/config.toml",
        """
        name = "Sample edition"
        platform = "local"
        id_at_platform = "sample-edition"
        potential_save_folder = ["{GamesFolder}/sample-saves"]
        """,
    )
    write_catalog_file(
        "games/sample_game/config.toml",
        """
        name = "Sample game"
        products = ["sample_product"]
        year = "2000"
        """,
    )
    modules = {
        "done_that.catalog.platforms.local.platform": SimpleNamespace(
            Implementation=PlatformLocal
        ),
        "done_that.catalog.products.sample_product.product": SimpleNamespace(
            Implementation=MarkerProduct
        ),
    }
    for uid in ("sample_achievement", "unearned_achievement"):
        write_catalog_file(f"achievements/{uid}/save_validation.py")
        write_catalog_file(
            f"achievements/{uid}/config.toml",
            f"""
            game = "sample_game"
            name = "{uid}"
            description = "Sample achievement"
            """,
        )
        module_name = f"done_that.catalog.achievements.{uid}.save_validation"
        modules[module_name] = SimpleNamespace(Implementation=make_passing_validator)

    monkeypatch.setattr(core_module, "CATALOG_DIR", catalog)
    monkeypatch.setattr(core_module, "import_module", modules.__getitem__)
    return catalog


@pytest.fixture
def synthetic_catalog_config(synthetic_catalog):
    return core_module.load_toml(core_module.CONFIGS_DIR / "all.toml")


@pytest.fixture
def make_product(core):
    def make(uid, *, platform=None):
        if platform is None:
            platform = core.platforms["local"]
        product = MarkerProduct(uid, platform, f"{uid}-id", (), LocalizedText(uid))
        core.products[uid] = product
        return product

    return make


@pytest.fixture
def product(make_product):
    return make_product("sample-product")


@pytest.fixture
def game(core, product):
    game = Game("sample-game", {product}, LocalizedText("Sample game"), "2000")
    core.games[game.uid] = game
    return game


@pytest.fixture
def make_achievement(core):
    def make(uid, game):
        achievement = Achievement(
            uid, game, make_passing_validator(), LocalizedText(uid), None, None
        )
        core.achievements[uid] = achievement
        return achievement

    return make


@pytest.fixture
def achievement(make_achievement, game):
    return make_achievement("sample-achievement", game)


@pytest.fixture
def save_folder(work_dir, product):
    folder = work_dir / "sample-saves"
    folder.mkdir()
    (folder / f"{product.id_at_platform}.save").touch()
    return folder
