from importlib.metadata import PackageNotFoundError, distribution, metadata
from pathlib import Path

from .core.components.utils import load_toml, validate_config


APP_NAME = "Done That"
_PACKAGE_DIR = Path(__file__).resolve().parent
_PROJECT_DIR = (
    _PACKAGE_DIR.parent.parent if _PACKAGE_DIR.parent.name == "src" else _PACKAGE_DIR
)


PROJECT_APP_INFO_SCHEMA = {
    "type": "object",
    "required": ["project"],
    "properties": {
        "project": {
            "type": "object",
            "required": ["version"],
            "properties": {
                "version": {"type": "string", "minLength": 1},
                "urls": {
                    "type": "object",
                    "properties": {"Homepage": {"type": "string"}},
                },
            },
        },
    },
}


def read_app_info() -> tuple[str | None, str | None]:
    pyproject = _PROJECT_DIR / "pyproject.toml"
    if pyproject.is_file():
        config = load_toml(pyproject)
        validate_config(PROJECT_APP_INFO_SCHEMA, config, str(pyproject))
        project = config["project"]
        return project["version"], project.get("urls", {}).get("Homepage")

    try:
        project = metadata("done-that")
    except PackageNotFoundError:
        return None, None

    homepage = None
    for project_url in project.get_all("Project-URL") or ():
        name, _, url = project_url.partition(",")
        if name.strip().casefold() == "homepage" and url.strip():
            homepage = url.strip()
            break

    return project["Version"], homepage


def read_project_license() -> str:
    path = _PROJECT_DIR / "LICENSE"
    if path.is_file():
        return path.read_text(encoding="utf-8")

    content = distribution("done-that").read_text("licenses/LICENSE")
    if content is None:
        raise FileNotFoundError(path)
    return content
