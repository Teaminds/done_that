from enum import Enum
from pathlib import Path

from .localized_text import LocalizedText


class ContributionType(Enum):
    SOURCE = "source"
    ASSET = "asset"
    PROJECT_CONTRIBUTION = "project_contribution"


CONTRIBUTION_CONFIG_SCHEMA = {
    "type": "object",
    "required": ["contribution_type", "who_name", "description"],
    "additionalProperties": False,
    "properties": {
        "contribution_type": {"enum": [kind.value for kind in ContributionType]},
        "who_name": {
            "anyOf": [
                {"type": "string", "minLength": 1, "maxLength": 60},
                {
                    "type": "object",
                    "required": ["en"],
                    "additionalProperties": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 60,
                    },
                },
            ],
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
            ],
        },
        "licenses": {
            "type": "object",
            "propertyNames": {"minLength": 1},
            "additionalProperties": {
                "type": "string",
                "pattern": r"^[A-Za-z0-9][A-Za-z0-9_.-]*\.txt\Z",
            },
        },
    },
}

CONTRIBUTIONS_CONFIG_SCHEMA = {
    "type": "object",
    "propertyNames": {"type": "string", "minLength": 1, "maxLength": 30},
    "additionalProperties": CONTRIBUTION_CONFIG_SCHEMA,
}


class Contribution:
    uid: str
    contribution_type: ContributionType
    who_name: LocalizedText
    description: LocalizedText
    licenses: dict[str, Path]

    def __init__(
        self,
        uid: str,
        contribution_type: str,
        who_name: LocalizedText,
        description: LocalizedText,
        licenses: dict[str, Path] | None = None,
    ):
        self.uid = uid
        self.contribution_type = ContributionType(contribution_type)
        self.who_name = who_name
        self.description = description
        self.licenses = {} if licenses is None else licenses
