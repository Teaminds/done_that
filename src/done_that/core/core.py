from pathlib import Path
from importlib import import_module
from typing import cast, Any
import json
import os
from .components.platform import Platform
from .components.product import Product
from .components.game import Game
from .components.achievement import Achievement
from .components.profile import THEME_OPTIONS, Profile
from .components.utils import (
    config_includes_uid,
    load_toml,
    sign,
    load_check,
    load_save_from,
    validate_config,
)
from .components.save_validation import SaveValidation
from .components.localized_text import LocalizedText
from .components.contribution import CONTRIBUTIONS_CONFIG_SCHEMA, Contribution

CONFIGS_DIR = Path(__file__).resolve().parent / "configs"
CATALOG_DIR = Path(__file__).resolve().parent.parent / "catalog"
PROFILE_PATH = Path(os.environ["LOCALAPPDATA"]) / "DoneThat" / "profile.json"
# PROFILE_PATH = Path(__file__).resolve().parent.parent / "profile" / "profile.json"


class Core:
    profile: Profile
    platforms: dict[str, Platform]
    products: dict[str, Product]
    games: dict[str, Game]
    save_validations: dict[str, SaveValidation]
    achievements: dict[str, Achievement]
    config: dict
    non_actual_save_data: dict
    credits: dict[str, list[Contribution]]
    how_it_works_title: LocalizedText
    how_it_works_content: LocalizedText

    def __init__(self, config, *, config_path: Path | None = None):
        config_id = str(config_path) if config_path is not None else "including_config"
        self.validate_including_config(config, config_id)
        self.config = config
        self.platforms = {}
        self.products = {}
        self.games = {}
        self.save_validations = {}
        self.achievements = {}
        self.credits = {}
        self.how_it_works_title = LocalizedText("How it works")
        self.how_it_works_content = LocalizedText("")
        self.non_actual_save_data = {
            "owned_products_local": [],
            "achievements": {},
        }

        def check_if_uid_is_included(section_name: str, uid: str) -> bool:
            return config_includes_uid(config[section_name], uid)

        def get_uids_from_catalog_subfolder_names(section_name: str) -> list[str]:
            directory = CATALOG_DIR / section_name
            if not directory.is_dir():
                return []
            elements: list[str] = []
            for subfolder in directory.iterdir():
                if not subfolder.is_dir():
                    continue
                name = subfolder.name
                elements.append(name)
            return elements

        def get_localized_text_from_config(config_field: Any) -> LocalizedText:
            if isinstance(config_field, str):
                localized_field = LocalizedText(config_field)
            elif isinstance(config_field, dict):
                localized_field = LocalizedText(
                    config_field.get("en", "NO_ENGLISH_TEXT")
                )
                for language_code, translation in config_field.items():
                    if language_code != "en" and check_if_uid_is_included(
                        "languages", language_code
                    ):
                        localized_field.add_translation(language_code, translation)
            else:
                localized_field = LocalizedText("NO_ENGLISH_TEXT")
            return localized_field

        def load_contributions(entries: dict, directory: Path) -> list[Contribution]:
            return [
                Contribution(
                    uid,
                    data["contribution_type"],
                    get_localized_text_from_config(data["who_name"]),
                    get_localized_text_from_config(data["description"]),
                    licenses={
                        title: directory / "licenses" / filename
                        for title, filename in data.get("licenses", {}).items()
                    },
                )
                for uid, data in entries.items()
                if check_if_uid_is_included("contributions", uid)
            ]

        load_dict = load_save_from(PROFILE_PATH)

        catalog_config_path = CATALOG_DIR / "config.toml"
        catalog_config = load_toml(catalog_config_path)
        if Core.validate_catalog_config(catalog_config, str(catalog_config_path)):
            how_it_works_page = catalog_config.get("how_it_works_page")
            if how_it_works_page is not None:
                self.how_it_works_title = get_localized_text_from_config(
                    how_it_works_page["title"]
                )
                self.how_it_works_content = get_localized_text_from_config(
                    how_it_works_page["content"]
                )

            project_contributions = catalog_config.get("contributions", {})
            if project_contributions:
                self.credits["project"] = load_contributions(
                    project_contributions, CATALOG_DIR
                )

        for component in ("core", "gui"):
            directory = CATALOG_DIR.with_name(component)
            path = directory / "contributions.toml"
            if not path.is_file():
                continue
            entries = load_toml(path)
            validate_config(CONTRIBUTIONS_CONFIG_SCHEMA, entries, str(path))
            if entries:
                self.credits.setdefault("project", []).extend(
                    load_contributions(entries, directory)
                )

        if load_dict and not load_check(load_dict):
            load_dict = None

        profile_data = load_dict["profile"] if load_dict else {}
        self.profile = Profile(
            profile_data.get("uid"),
            profile_data.get("language"),
            catalog=profile_data.get("catalog"),
            theme=profile_data.get("theme"),
        )

        platform_names = get_uids_from_catalog_subfolder_names("platforms")
        for platform_name in platform_names:
            if check_if_uid_is_included("platforms", platform_name):
                platform_dir = CATALOG_DIR / "platforms" / platform_name
                if (platform_dir / "platform.py").is_file():
                    platform_config_path = platform_dir / "config.toml"
                    if platform_config_path.is_file():
                        load_toml(platform_config_path)
                    module = import_module(
                        f"done_that.catalog.platforms.{platform_name}.platform"
                    )
                    cls = cast(type[Platform], getattr(module, "Implementation"))
                    self.platforms[platform_name] = cls()

        if load_dict:
            if "local" in self.platforms:
                self.platforms["local"].mark_as_owned(load_dict["owned_products_local"])
                self.platforms["local"].mark_as_owned(
                    load_dict["non_actual_save_data"]["owned_products_local"]
                )

            else:
                self.non_actual_save_data["owned_products_local"].extend(
                    load_dict["owned_products_local"]
                )
                self.non_actual_save_data["owned_products_local"].extend(
                    load_dict["non_actual_save_data"]["owned_products_local"]
                )

        product_names = (
            get_uids_from_catalog_subfolder_names("products") if self.platforms else []
        )
        excluded_platforms = set(platform_names) - self.platforms.keys()

        for product_name in product_names:
            if check_if_uid_is_included("products", product_name):
                product_config_path = (
                    CATALOG_DIR / "products" / product_name / "config.toml"
                )
                if product_config_path.is_file() and product_config_path.with_name(
                    "product.py"
                ).is_file():
                    product_config = load_toml(product_config_path)
                    platform = product_config.get("platform")
                    if isinstance(platform, str) and platform in excluded_platforms:
                        continue
                    if Product.validate_config(
                        product_config, str(product_config_path)
                    ) and product_config["platform"] in self.platforms:
                        module = import_module(
                            f"done_that.catalog.products.{product_name}.product"
                        )
                        cls = cast(type[Product], getattr(module, "Implementation"))
                        product_localized_name = get_localized_text_from_config(
                            product_config["name"]
                        )
                        self.products[product_name] = cls(
                            product_name,
                            self.platforms[product_config["platform"]],
                            product_config["id_at_platform"],
                            tuple(product_config["potential_save_folder"]),
                            product_localized_name,
                        )

        game_names = (
            get_uids_from_catalog_subfolder_names("games") if self.products else []
        )
        excluded_products = set(product_names) - self.products.keys()

        for game_name in game_names:
            if check_if_uid_is_included("games", game_name):

                game_config_path = CATALOG_DIR / "games" / game_name / "config.toml"
                if (game_config_path).is_file():
                    game_config = load_toml(game_config_path)
                    product_ids = game_config.get("products")
                    if isinstance(product_ids, list) and product_ids and all(
                        isinstance(uid, str) and uid in excluded_products
                        for uid in product_ids
                    ):
                        continue
                    if Game.validate_config(game_config, str(game_config_path)):
                        common_products: set = set(self.products.keys()).intersection(
                            game_config["products"]
                        )
                        game_localized_name = get_localized_text_from_config(
                            game_config["name"]
                        )
                        if len(common_products) > 0:
                            products_for_game = set()
                            for common_product in common_products:
                                products_for_game.add(self.products[common_product])
                            description = game_config.get("description")
                            self.games[game_name] = Game(
                                game_name,
                                products_for_game,
                                game_localized_name,
                                game_config["year"],
                                description=(
                                    get_localized_text_from_config(description)
                                    if description is not None
                                    else None
                                ),
                            )

        achievement_names = (
            get_uids_from_catalog_subfolder_names("achievements") if self.games else []
        )
        excluded_games = set(game_names) - self.games.keys()
        for achievement_name in achievement_names:
            if not check_if_uid_is_included("achievements", achievement_name):
                continue
            achievement_dir = CATALOG_DIR / "achievements" / achievement_name
            achievement_config_path = achievement_dir / "config.toml"
            if not achievement_config_path.is_file() or not (
                achievement_dir / "save_validation.py"
            ).is_file():
                continue
            achievement_config = load_toml(achievement_config_path)
            game = achievement_config.get("game")
            if isinstance(game, str) and game in excluded_games:
                continue
            Achievement.validate_config(achievement_config, str(achievement_config_path))
            if achievement_config["game"] not in self.games:
                continue

            module = import_module(
                f"done_that.catalog.achievements.{achievement_name}.save_validation"
            )
            cls = cast(type[SaveValidation], getattr(module, "Implementation"))
            unlock_instructions = achievement_config.get("unlock_instructions")
            contribution_entries = achievement_config.get("contributions", {})
            contributions = load_contributions(contribution_entries, achievement_dir)
            if contribution_entries:
                self.credits[achievement_name] = contributions.copy()
            achievement = Achievement(
                achievement_name,
                self.games[achievement_config["game"]],
                cls(),
                get_localized_text_from_config(achievement_config["name"]),
                contributions,
                (
                    get_localized_text_from_config(unlock_instructions)
                    if unlock_instructions is not None
                    else None
                ),
                description=get_localized_text_from_config(
                    achievement_config["description"]
                ),
                images={
                    state: achievement_dir / path
                    for state, path in achievement_config.get("images", {}).items()
                },
            )
            self.achievements[achievement_name] = achievement
            if load_dict:
                saved = load_dict["achievements"].get(achievement_name)
                if not saved:
                    saved = load_dict["non_actual_save_data"]["achievements"].get(
                        achievement_name
                    )
                if saved:
                    achievement.update(saved)

        if load_dict:
            achievement_names_transfered_to_non_actual = []
            for achievement_name in load_dict["achievements"]:
                if achievement_name not in self.achievements:
                    self.non_actual_save_data["achievements"][achievement_name] = (
                        load_dict["achievements"][achievement_name]
                    )
                    achievement_names_transfered_to_non_actual.append(achievement_name)
            for achievement_name in load_dict["non_actual_save_data"]["achievements"]:
                if (
                    achievement_name not in self.achievements
                    and achievement_name
                    not in achievement_names_transfered_to_non_actual
                ):
                    self.non_actual_save_data["achievements"][achievement_name] = (
                        load_dict["non_actual_save_data"]["achievements"][
                            achievement_name
                        ]
                    )
        self.place_save_in()

    def get_save_dict(self):
        result = {}

        result["non_actual_save_data"] = self.non_actual_save_data

        result["profile"] = self.profile.export()

        result["owned_products_local"] = []

        if "local" in self.platforms:
            result["owned_products_local"] = sorted(self.platforms["local"].owned_ids)

        result["achievements"] = {}
        for achievement_name, achievement in self.achievements.items():
            result["achievements"][achievement_name] = achievement.export()

        result["sig"] = sign(
            str(self.profile.uid),
            result["achievements"],
            result["non_actual_save_data"],
        )

        return result

    @classmethod
    def validate_including_config(cls, config_dict: dict, config_id: str) -> bool:
        filter_section = {
            "type": "object",
            "required": ["mode"],
            "additionalProperties": False,
            "properties": {
                "mode": {"enum": ["all", "none", "only", "except"]},
                "ids": {
                    "type": "array",
                    "items": {"type": "string", "minLength": 1},
                },
            },
            "allOf": [
                {
                    "if": {
                        "required": ["mode"],
                        "properties": {"mode": {"enum": ["only", "except"]}},
                    },
                    "then": {"required": ["ids"]},
                },
                {
                    "if": {
                        "required": ["mode"],
                        "properties": {"mode": {"enum": ["all", "none"]}},
                    },
                    "then": {
                        "not": {"required": ["ids"]},
                        "description": "'ids' is only allowed with mode 'only' or 'except'",
                    },
                },
            ],
        }

        required_sections = [
            "platforms",
            "games",
            "products",
            "achievements",
            "languages",
            "contributions",
        ]
        config_schema = {
            "type": "object",
            "required": required_sections,
            "additionalProperties": False,
            "properties": dict.fromkeys(required_sections, filter_section),
        }
        return validate_config(config_schema, config_dict, config_id)

    @classmethod
    def validate_catalog_config(cls, config_dict: dict, config_id: str) -> bool:
        text_schema = {"type": "string", "minLength": 1}
        localized_text_schema = {
            "anyOf": [
                text_schema,
                {
                    "type": "object",
                    "required": ["en"],
                    "additionalProperties": text_schema,
                },
            ],
        }
        catalog_config = {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "contributions": CONTRIBUTIONS_CONFIG_SCHEMA,
                "how_it_works_page": {
                    "type": "object",
                    "required": ["title", "content"],
                    "additionalProperties": False,
                    "properties": {
                        "title": localized_text_schema,
                        "content": localized_text_schema,
                    },
                },
            },
        }
        return validate_config(catalog_config, config_dict, config_id)

    def place_save_in(self):
        data = self.get_save_dict()
        payload = json.dumps(data, ensure_ascii=False, indent=2)
        PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        temp_path = PROFILE_PATH.with_suffix(".json.tmp")
        temp_path.write_text(payload, encoding="utf-8")
        temp_path.replace(PROFILE_PATH)

    def hard_load(self, config: dict | None):
        load_dict = load_save_from(PROFILE_PATH)
        if load_dict and load_check(load_dict):
            if not config:
                config = self.config
            self.__init__(config)

    def _mark_achievement_done(self, achievement_uid: str):
        if achievement_uid in self.achievements:
            self.achievements[achievement_uid].mark_it_done()
            self.place_save_in()

    def evaluate_achievement(self, achievement_uid: str):
        achievement = self.achievements.get(achievement_uid)
        if achievement is None:
            return
        previous = achievement.done
        achievement.evaluate()
        try:
            self.place_save_in()
        except OSError:
            achievement.done = previous
            raise

    def recheck_all_achievements(self) -> None:
        achievements_by_game: dict[Game, list[Achievement]] = {}
        for achievement in self.achievements.values():
            achievements_by_game.setdefault(achievement.game, []).append(achievement)

        for game, achievements in achievements_by_game.items():
            try:
                folder = self._recheck_save_folder(game)
            except (OSError, RuntimeError, ValueError):
                continue
            if folder is None:
                continue

            for achievement in achievements:
                try:
                    self.evaluate_achievement(achievement.uid)
                except (OSError, RuntimeError, ValueError):
                    continue

    def _recheck_save_folder(self, game: Game) -> Path | None:
        folder = game.save_folder
        if folder is not None:
            try:
                valid = game.check_save_folder(folder)
            except (OSError, ValueError):
                valid = False
            if valid:
                self._persist_save_folder_and_ownership(game, folder, folder)
                return folder
        return self.game_autofill_game_save_path(game.uid, force=True)

    def game_set_save_folder(self, game_uid: str, save_folder: Path) -> bool:
        game = self.games.get(game_uid)
        if game is None:
            return False
        previous = game.save_folder
        if not game.set_save_folder(save_folder):
            return False
        self._persist_save_folder_and_ownership(game, previous, save_folder)
        return True

    def game_remove_save_folder(
        self,
        game_uid: str,
    ):
        if game_uid in self.games:
            self.games[game_uid].remove_save_folder()
            self.place_save_in()

    def game_autofill_game_save_path(
        self, game_uid: str, *, force: bool = False
    ) -> Path | None:
        game = self.games.get(game_uid)
        if game is None:
            return None
        previous = game.save_folder
        folder = game.autofill_save_folder(force=force)
        self._persist_save_folder_and_ownership(game, previous, folder)
        return folder

    def _persist_save_folder_and_ownership(
        self, game: Game, previous: Path | None, validated_folder: Path | None
    ):
        newly_owned: list[Product] = []
        try:
            if validated_folder is not None:
                for product in game.products:
                    if (
                        product.platform.platform_name == "local"
                        and not product.check_ownership()
                        and product.check_save_folder(validated_folder)
                    ):
                        product.platform.set_ownership(product.id_at_platform, True)
                        newly_owned.append(product)
            if game.save_folder != previous or newly_owned:
                self.place_save_in()
        except (OSError, ValueError):
            game.save_folder = previous
            for product in newly_owned:
                product.platform.set_ownership(product.id_at_platform, False)
            raise

    def mark_local_product_as_owned(self, local_product_uid: str):
        self.set_local_product_ownership(local_product_uid, True)

    def set_local_product_ownership(self, product_uid: str, owned: bool):
        product = self.products.get(product_uid)
        if product is None or product.platform.platform_name != "local":
            return
        previous = product.check_ownership()
        if owned == previous:
            return

        product.platform.set_ownership(product.id_at_platform, owned)
        try:
            self.place_save_in()
        except OSError:
            product.platform.set_ownership(product.id_at_platform, previous)
            raise

    def update_language(self, language_code: str) -> None:
        previous = self.profile.language
        self.profile.update_language(language_code)
        try:
            self.place_save_in()
        except OSError:
            self.profile.update_language(previous)
            raise

    def update_theme(self, theme: str) -> None:
        if theme not in THEME_OPTIONS:
            raise ValueError(f"Unknown theme: {theme}")
        previous = self.profile.theme
        if theme == previous:
            return

        self.profile.theme = theme
        try:
            self.place_save_in()
        except OSError:
            self.profile.theme = previous
            raise

    def update_catalog_preferences(self, view: str, hidden_states: set[str]) -> None:
        previous_view = self.profile.catalog_view
        previous_hidden_states = self.profile.hidden_achievement_states
        if view == previous_view and hidden_states == previous_hidden_states:
            return

        self.profile.catalog_view = view
        self.profile.hidden_achievement_states = set(hidden_states)
        try:
            self.place_save_in()
        except OSError:
            self.profile.catalog_view = previous_view
            self.profile.hidden_achievement_states = previous_hidden_states
            raise

    def recheck_achievement(self, achievemnt_uid: str) -> bool:
        return self.achievements[achievemnt_uid].evaluate()
