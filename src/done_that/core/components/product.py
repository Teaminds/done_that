from abc import ABC, abstractmethod
from enum import Enum
from os.path import expanduser, expandvars
from platformdirs import user_documents_path
from typing import Any
from pathlib import Path
from .platform import Platform
from .localized_text import LocalizedText
from .utils import validate_config
import sys


class Product(ABC):
    uid: str
    platform: Platform
    id_at_platform: str
    ownership: bool = False
    potential_save_folder: tuple[str, ...]
    name: LocalizedText

    def __init__(
        self,
        uid: str,
        platform: Platform,
        id_at_platform: str,
        potential_save_folder: tuple[str, ...],
        name: LocalizedText,
    ):
        self.platform = platform
        self.uid = uid
        self.id_at_platform = id_at_platform
        self.potential_save_folder = potential_save_folder
        self.name = name

    def check_ownership(self) -> bool:
        product_id = (
            self.uid if self.platform.platform_name == "local" else self.id_at_platform
        )
        ownership: bool = self.platform.ownership_check({product_id})
        self.ownership = ownership
        return ownership

    @abstractmethod
    def check_save_folder(self, folder: Path) -> bool:
        return False

    @classmethod
    def validate_config(cls, config_dict: dict, config_id: str) -> bool:

        product_config = {
            "type": "object",
            "required": ["id_at_platform", "name", "platform", "potential_save_folder"],
            "additionalProperties": False,
            "properties": {
                "name": {
                    "anyOf": [
                        {"type": "string", "minLength": 1, "maxLength": 60},
                        {
                            "type": "object",
                            "required": ["en"],
                            "additionalProperties": {
                                "type": "string",
                                "minLength": 1,
                            },
                        },
                    ]
                },
                "potential_save_folder": {
                    "type": "array",
                    "items": {"type": "string", "minLength": 1, "maxLength": 200},
                    "minItems": 1,
                },
                "id_at_platform": {"type": "string", "minLength": 1, "maxLength": 60},
                "platform": {"enum": ["local"]},
            },
        }
        return validate_config(product_config, config_dict, config_id)
