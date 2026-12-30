from pathlib import Path
from .game import Game
from .save_validation import SaveValidation
from .localized_text import LocalizedText
from .contribution import CONTRIBUTIONS_CONFIG_SCHEMA, Contribution
from .utils import validate_config


class Achievement:
    uid: str
    done: bool
    game: Game
    save_validation: SaveValidation
    platform_ownership: dict[str, bool]
    name: LocalizedText
    description: LocalizedText
    images: dict[str, Path]
    contributions: list[Contribution] | None
    unlock_instructions: LocalizedText | None

    def __init__(
        self,
        uid: str,
        game: Game,
        save_validation: SaveValidation,
        name: LocalizedText,
        contributions: list[Contribution] | None,
        unlock_instructions: LocalizedText | None,
        description: LocalizedText | None = None,
        images: dict[str, Path] | None = None,
    ):
        self.uid = uid
        self.game = game
        self.save_validation = save_validation
        self.done = False
        self.name = name
        if isinstance(description, LocalizedText):
            self.description = description
        else:
            self.description = LocalizedText("")
        if isinstance(images, dict):
            self.images = images
        else:
            self.images = {}
        self.unlock_instructions = unlock_instructions
        self.contributions = contributions
        self.platform_ownership = dict()
        for product in self.game.products:
            self.platform_ownership[product.platform.platform_name] = False

    def mark_it_done(self):
        if not self.done:
            self.done = True

    def evaluate(self) -> bool:
        if self.game.save_folder != None:
            save_validation_result = self.save_validation.evaluate_save_files(
                self.game.save_folder
            )
            self.platform_ownership = dict.fromkeys(self.platform_ownership, False)
            for product in self.game.products:
                ownership = product.check_ownership()
                if ownership:
                    self.platform_ownership[product.platform.platform_name] = ownership
            if save_validation_result and any(self.platform_ownership.values()):
                self.mark_it_done()
                return True
        return False

    def autofill_save_folder(self):
        self.game.autofill_save_folder()

    def export(self) -> dict:
        result = {}
        result["save_folder"] = str(self.game.save_folder)
        result["done"] = self.done
        return result

    def update(self, save_dict: dict):
        self.game.set_save_folder(Path(save_dict["save_folder"]))
        self.done = save_dict["done"]

    @classmethod
    def validate_config(cls, config_dict: dict, config_id: str) -> bool:
        achievement_config = {
            "type": "object",
            "required": ["game", "name", "description"],
            "additionalProperties": False,
            "properties": {
                "game": {"type": "string", "minLength": 1, "maxLength": 30},
                "images": {
                    "type": "object",
                    "propertyNames": {
                        "enum": ["achieved", "owned_not_achieved", "not_owned"]
                    },
                    "additionalProperties": {"type": "string", "minLength": 1},
                },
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
                            },
                        },
                    ]
                },
                "unlock_instructions": {
                    "anyOf": [
                        {"type": "string", "minLength": 1, "maxLength": 400},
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
                "contributions": CONTRIBUTIONS_CONFIG_SCHEMA,
            },
        }
        return validate_config(achievement_config, config_dict, config_id)
