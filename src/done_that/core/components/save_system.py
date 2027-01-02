from pathlib import Path
import json
from datetime import datetime
from shutil import copy2

from done_that.app_info import read_app_info

from .utils import ConfigError, sign, validate_config


class SaveSystem:
    antisipated_save_data_format_version: int
    save_file_path: Path
    validation_schemes: dict = {
        0: {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": [
                "profile",
                "owned_products_local",
                "achievements",
                "non_actual_save_data",
                "sig",
            ],
            "additionalProperties": False,
            "properties": {
                "profile": {
                    "type": "object",
                    "required": ["uid"],
                    "additionalProperties": False,
                    "properties": {
                        "uid": {"type": "string", "format": "uuid"},
                        "language": {"type": "string", "minLength": 1},
                        "theme": {"enum": ["light", "dark"]},
                        "catalog": {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {
                                "view": {"enum": ["grid", "list"]},
                                "hidden_states": {
                                    "type": "array",
                                    "items": {
                                        "enum": [
                                            "not_owned",
                                            "owned_not_achieved",
                                            "achieved",
                                        ]
                                    },
                                    "uniqueItems": True,
                                },
                            },
                        },
                    },
                },
                "owned_products_local": {"$ref": "#/$defs/product_ids"},
                "achievements": {"$ref": "#/$defs/achievement_map"},
                "non_actual_save_data": {
                    "type": "object",
                    "required": ["owned_products_local", "achievements"],
                    "additionalProperties": False,
                    "properties": {
                        "owned_products_local": {"$ref": "#/$defs/product_ids"},
                        "achievements": {"$ref": "#/$defs/achievement_map"},
                    },
                },
                "sig": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
            },
            "$defs": {
                "product_ids": {"type": "array", "items": {"type": "string"}},
                "achievement_map": {
                    "type": "object",
                    "propertyNames": {"minLength": 1},
                    "additionalProperties": {
                        "type": "object",
                        "required": ["save_folder", "done"],
                        "additionalProperties": False,
                        "properties": {
                            "save_folder": {"type": "string"},
                            "done": {"type": "boolean"},
                        },
                    },
                },
            },
        }
    }

    validation_schemes[1] = {
        **validation_schemes[0],
        "required": [*validation_schemes[0]["required"], "save_version", "app_version"],
        "properties": {
            **validation_schemes[0]["properties"],
            "save_version": {"type": "integer", "const": 1},
            "app_version": {"type": "string"},
        },
    }

    def __init__(
        self, save_file_path: Path, antisipated_save_data_format_version: int
    ) -> None:
        self.save_file_path = save_file_path
        self.antisipated_save_data_format_version = antisipated_save_data_format_version

    def load(self) -> dict:
        source_path = self.save_file_path
        try:
            try:
                file = source_path.open("r", encoding="utf-8")
            except FileNotFoundError:
                # Only import the old filename when the new save does not exist.
                source_path = self.save_file_path.with_name("profile.json")
                file = source_path.open("r", encoding="utf-8")
            with file:
                data = json.load(file)
        except FileNotFoundError:
            return {}
        except json.JSONDecodeError:
            self.backup_save_file(source_path)
            data = None
        if not isinstance(data, dict) and data != None:
            raise ValueError("Профиль должен быть JSON-объектом")

        if isinstance(data, dict):
            profile_ver = data.get("save_version", 0)
            finished: bool = False
            if validate_config(self.validation_schemes[profile_ver], data, "save_file"):
                while not finished:
                    profile_ver = data.get("save_version", 0)
                    match profile_ver:
                        case 0:
                            if sign(
                                {
                                    "format": "done_that_save_v1",
                                    "profile_id": data.get("profile", {}).get("uid"),
                                    "achievements": data.get("achievements"),
                                    "non_actual_save_data": data.get(
                                        "non_actual_save_data"
                                    ),
                                }
                            ) != data.get("sig"):
                                self.backup_save_file(source_path)
                                return {}
                            else:
                                self.backup_save_file(source_path)
                                legacy_ids = {
                                    "10110": "space_quest_collection_2016_steam",
                                    "7760": "x_com_ufo_defense_steam",
                                    "7650": "x_com_terror_from_the_deep_steam",
                                    "15100": "assassins_creed_steam",
                                    "1443430": "rogue_steam",
                                }
                                if isinstance(data.get("owned_products_local"), list):
                                    data["owned_products_local"] = [
                                        legacy_ids.get(uid, uid)  # type: ignore
                                        for uid in data["owned_products_local"]
                                    ]
                                if isinstance(
                                    data.get("non_actual_save_data", {}).get(
                                        "owned_products_local"
                                    ),
                                    list,
                                ):
                                    data["non_actual_save_data"][
                                        "owned_products_local"
                                    ] = [
                                        legacy_ids.get(uid, uid)
                                        for uid in data["non_actual_save_data"][
                                            "owned_products_local"
                                        ]
                                    ]
                                data["save_version"] = 1
                                data["app_version"] = read_app_info()[0]
                                data["sig"] = sign(
                                    {
                                        "profile_id": str(
                                            data.get("profile", {}).get("uid")
                                        ),
                                        "achievements": data.get("achievements"),
                                        "non_actual_save_data": data.get(
                                            "non_actual_save_data"
                                        ),
                                    }
                                )
                        case 1:
                            if sign(
                                {
                                    "profile_id": str(
                                        data.get("profile", {}).get("uid")
                                    ),
                                    "achievements": data.get("achievements"),
                                    "non_actual_save_data": data.get(
                                        "non_actual_save_data"
                                    ),
                                }
                            ) != data.get("sig"):
                                self.backup_save_file(source_path)
                                return {}
                        case _:
                            raise ValueError("Unknows save data format '{profile_ver}'")
                    if (
                        data.get("save_version", 0)
                        == self.antisipated_save_data_format_version
                    ):
                        finished = True
            else:
                self.backup_save_file(source_path)
                return {}
        else:
            return {}
        validate_config(
            self.validation_schemes[self.antisipated_save_data_format_version],
            data,
            "final load check",
        )
        return data

    def backup_save_file(self, source_path: Path | None = None) -> Path | None:
        source_path = self.save_file_path if source_path is None else source_path
        if not source_path.is_file():
            return None

        timestamp = datetime.now().strftime("%Y_%m_%d_%H%M%S%f")[:-4]
        backup_path = source_path.with_name(f"save_backup_{timestamp}.json")

        copy2(source_path, backup_path)
        return backup_path

    def place_in_save_file(self, save_data_dict):
        payload = json.dumps(save_data_dict, ensure_ascii=False, indent=2)
        self.save_file_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.save_file_path.with_suffix(".json.tmp")
        temp_path.write_text(payload, encoding="utf-8")
        temp_path.replace(self.save_file_path)
