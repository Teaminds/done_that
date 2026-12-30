from dataclasses import dataclass, field


@dataclass
class LocalizedText:
    en: str
    translations: dict[str, str] = field(default_factory=dict)

    def get_localized_by_code(self, language_code: str) -> str:
        return self.translations.get(language_code, self.en)

    def add_translation(self, language_code: str, translation: str):
        self.translations[language_code] = translation

    def __str__(self) -> str:
        return self.en
