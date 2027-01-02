from pathlib import Path

from PySide6.QtCore import QLocale

from done_that.core.components.utils import ConfigError, load_toml, validate_config

TRANSLATIONS_DIR = Path(__file__).resolve().parent / "locales"
DEFAULT_LANGUAGE = "en"
LOCALE_SCHEMA = {
    "type": "object",
    "required": ["language_name"],
    "properties": {"language_name": {"type": "string", "minLength": 1}},
    "additionalProperties": {"type": "string"},
}


def _load_locale(path: Path) -> dict[str, str]:
    catalog = load_toml(path)
    validate_config(LOCALE_SCHEMA, catalog, str(path))
    return catalog


class UiTranslations:
    def __init__(self, language: str):
        english = _load_locale(TRANSLATIONS_DIR / f"{DEFAULT_LANGUAGE}.toml")
        catalogs = {DEFAULT_LANGUAGE: english}
        for path in sorted(TRANSLATIONS_DIR.glob("*.toml")):
            if path.stem != DEFAULT_LANGUAGE:
                catalogs[path.stem] = _load_locale(path)

        self.languages = {
            code: QLocale(code).nativeLanguageName() for code in ("en", "ru", "fr")
        }
        self.languages.update(
            (code, catalog["language_name"]) for code, catalog in catalogs.items()
        )

        self.language = language
        if language not in self.languages:
            base_language = QLocale.languageToCode(QLocale(language).language())
            if base_language in self.languages:
                self.language = base_language
        self._localized_messages = catalogs.get(self.language, {})
        self._messages = {**english, **self._localized_messages}

    def text(self, key: str, **values: str) -> str:
        message = self._messages.get(key)
        if message is None:
            path = TRANSLATIONS_DIR / f"{DEFAULT_LANGUAGE}.toml"
            raise ConfigError(f"{path} | $.{key} | Missing UI message")
        if not values:
            return message
        try:
            return message.format(**values)
        except (AttributeError, IndexError, KeyError, ValueError) as error:
            code = (
                self.language if key in self._localized_messages else DEFAULT_LANGUAGE
            )
            path = TRANSLATIONS_DIR / f"{code}.toml"
            raise ConfigError(
                f"{path} | $.{key} | Invalid UI message format: {error}"
            ) from error

    def platform_name(self, code: str) -> str:
        return self._messages.get(f"platform_{code}", code)
