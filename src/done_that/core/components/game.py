from enum import Enum
from pathlib import Path
from os.path import expanduser, expandvars
from platformdirs import user_documents_path
from .save_validation import SaveValidation
from .localized_text import LocalizedText
from .product import Product
from .utils import validate_config
import sys


class Game:
    uid: str
    products: set[Product]
    name: LocalizedText
    year: str
    description: LocalizedText | None
    save_folder: Path | None = None

    def __init__(
        self,
        uid: str,
        products: set[Product],
        name: LocalizedText,
        year: str,
        description: LocalizedText | None = None,
    ) -> None:
        self.uid = uid
        self.products = products
        self.name = name
        self.year = year
        self.description = description

    def _get_game_parent_dir(self) -> Path:
        entry_path = sys.executable if getattr(sys, "frozen", False) else __file__
        return Path(entry_path).parent.parent

    def _generate_save_folder_candidates(self) -> set[str]:
        result = set()
        for product in self.products:
            result.update(product.potential_save_folder)
        result = set(result)
        return result

    def _find_save_folder(self) -> Path | None:
        save_folder_candidates = self._generate_save_folder_candidates()
        for candidate in save_folder_candidates:
            try:
                folder = Path(expanduser(expandvars(candidate)))

                if folder.parts[:1] == ("{GamesFolder}",):
                    folder = self._get_game_parent_dir().joinpath(*folder.parts[1:])

                if folder.parts[:1] == ("{UserFolder}",):
                    folder = Path.home().joinpath(*folder.parts[1:])

                if folder.parts[:1] == ("{Documents}",):
                    folder = user_documents_path().joinpath(*folder.parts[1:])

                if folder.is_absolute() and self.check_save_folder(folder):
                    return folder
            except OSError:
                continue

        return None

    def set_save_folder(self, folder: Path) -> bool:
        if not self.check_save_folder(folder):
            return False
        self.save_folder = folder
        return True

    def remove_save_folder(self):
        self.save_folder = None

    def autofill_save_folder(self, *, force: bool = False) -> Path | None:
        """Return None when the search fails.

        A forced search preserves the saved path if no folder is found.
        """
        if (
            not force
            and self.save_folder is not None
            and self.check_save_folder(self.save_folder)
        ):
            return self.save_folder

        found_folder = self._find_save_folder()
        if force and found_folder is None:
            return None

        self.save_folder = found_folder
        return found_folder

    def check_save_folder(self, folder: Path) -> bool:
        for product in self.products:
            if product.check_save_folder(folder):
                return True
        return False

    @classmethod
    def validate_config(cls, config_dict: dict, config_id: str) -> bool:

        game_config = {
            "type": "object",
            "required": ["name", "products", "year"],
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
                "description": {
                    "anyOf": [
                        {"type": "string", "minLength": 1, "maxLength": 400},
                        {
                            "type": "object",
                            "required": ["en"],
                            "additionalProperties": {
                                "type": "string",
                                "minLength": 1,
                                "maxLength": 400,
                            },
                        },
                    ]
                },
                "products": {
                    "type": "array",
                    "items": {"type": "string", "minLength": 1, "maxLength": 60},
                    "minItems": 1,
                },
                "year": {"type": "string", "minLength": 4, "maxLength": 4},
            },
        }
        return validate_config(game_config, config_dict, config_id)
