from collections.abc import Iterator
from pathlib import Path
from typing import Any
import json
import tomllib
import hashlib
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


class ConfigError(ValueError):
    """A configuration file could not be read, parsed, or validated."""


def config_includes_uid(section: dict, uid: str) -> bool:
    mode = section["mode"]
    if mode == "all":
        return True
    if mode == "none":
        return False
    if mode == "only":
        return uid in section["ids"]
    return uid not in section["ids"]


def load_toml(path: Path) -> dict:
    try:
        with path.open("rb") as file:
            return tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path} | Invalid TOML: {error}") from error
    except UnicodeDecodeError as error:
        raise ConfigError(f"{path} | Invalid UTF-8: {error}") from error
    except OSError as error:
        reason = error.strerror or str(error)
        raise ConfigError(f"{path} | Cannot read TOML: {reason}") from error


def load_check(load_dict: dict) -> bool:
    if (
        len(load_dict) == 5
        and "profile" in load_dict
        and "owned_products_local" in load_dict
        and "achievements" in load_dict
        and "sig" in load_dict
        and "non_actual_save_data" in load_dict
    ):
        load_profile_uid = str(load_dict["profile"].get("uid", " "))
        if (
            sign(
                load_profile_uid,
                load_dict["achievements"],
                load_dict["non_actual_save_data"],
            )
            == load_dict["sig"]
        ):
            return True
    return False


def load_save_from(save_path: Path) -> dict | None:
    try:
        with save_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        raise ValueError("Профиль должен быть JSON-объектом")
    return data


def sign(
    profile_id: str, achievements_save_block: dict, non_actual_save_data: dict
) -> str:
    data = {
        "format": "done_that_save_v1",
        "profile_id": profile_id,
        "achievements": achievements_save_block,
        "non_actual_save_data": non_actual_save_data,
    }
    payload = json.dumps(
        data, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    sig = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return sig


def _schema_error_details(error: ValidationError) -> Iterator[tuple[str, str]]:
    if error.validator == "anyOf":
        # A type mismatch at the branch root is irrelevant when another branch fits.
        relevant_errors = [
            cause
            for cause in error.context
            if cause.validator != "type" or cause.relative_path
        ]
        if relevant_errors:
            for cause in relevant_errors:
                yield from _schema_error_details(cause)
        else:
            expected = " or ".join(str(cause.validator_value) for cause in error.context)
            yield error.json_path, f"Expected {expected}, got {error.instance!r}"
        return

    message = error.message
    if error.validator == "not":
        message = error.schema.get("description", message)
    yield error.json_path, message


def validate_config(validation_schema: dict, config_dict: dict, config_id: str) -> bool:
    validator = Draft202012Validator(validation_schema)
    errors = [
        f"{config_id} | {field} | {message}"
        for error in validator.iter_errors(config_dict)
        for field, message in _schema_error_details(error)
    ]
    if errors:
        raise ConfigError("\n".join(errors))
    return True
