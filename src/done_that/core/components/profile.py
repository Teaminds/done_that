from uuid import UUID, uuid4


THEME_OPTIONS = ("light", "dark")
DEFAULT_THEME = "light"


class Profile:
    uid: UUID
    language: str
    theme: str
    catalog_view: str
    hidden_achievement_states: set[str]

    def __init__(
        self,
        uid: str | UUID | None,
        language: str | None = None,
        catalog: dict | None = None,
        *,
        theme: str | None = None,
    ):
        if isinstance(uid, str):
            self.uid = UUID(uid)
        elif isinstance(uid, UUID):
            self.uid = uid
        else:
            self.uid = uuid4()

        if language is not None:
            self.language = language
        else:
            self.language = "en"
        self.theme = (
            theme
            if isinstance(theme, str) and theme in THEME_OPTIONS
            else DEFAULT_THEME
        )

        if not isinstance(catalog, dict):
            catalog = {}
        match catalog.get("view"):
            case "list":
                self.catalog_view = "list"
            case "grid":
                self.catalog_view = "grid"
            case _:
                self.catalog_view = "grid"

        self.hidden_achievement_states = set(catalog.get("hidden_states", set()))

    def export(self) -> dict:
        result = {}
        result["uid"] = str(self.uid)
        result["language"] = str(self.language)
        result["theme"] = self.theme
        result["catalog"] = {
            "view": self.catalog_view,
            "hidden_states": sorted(self.hidden_achievement_states),
        }
        return result

    def update_language(self, language_code: str) -> None:
        self.language = language_code
