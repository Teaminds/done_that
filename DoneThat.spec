# -*- mode: python ; coding: utf-8 -*-

import sys
from argparse import ArgumentParser
from pathlib import Path

from packaging.version import Version
from PyInstaller.utils.hooks import copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

root = Path(SPECPATH).resolve()
source = root / "src"
sys.path[:0] = [str(root), str(source)]

from build_windows import build_name
from done_that.app_info import APP_NAME
from done_that.core.components.utils import config_includes_uid, load_toml
from done_that.core.core import CATALOG_DIR, CONFIGS_DIR, Core

parser = ArgumentParser()
parser.add_argument(
    "--config",
    choices=sorted(path.stem for path in CONFIGS_DIR.glob("*.toml")),
    default="all",
    help="catalog configuration to bundle (default: all)",
)
parser.add_argument("--debug", action="store_true", help="build a folder with a console")
options = parser.parse_args()

config_path = CONFIGS_DIR / f"{options.config}.toml"
config = load_toml(config_path)
Core.validate_including_config(config, str(config_path))

pyproject_path = root / "pyproject.toml"
project = load_toml(pyproject_path)["project"]
product_version = project["version"]
version = Version(product_version)
release = version.release
if len(release) > 4 or any(part > 65535 for part in release):
    raise SystemExit(
        f"Version {product_version!r} cannot be represented in a Windows executable."
    )
version_tuple = release + (0,) * (4 - len(release))
author = ", ".join(entry["name"] for entry in project["authors"])
name = build_name(options.config, version, debug=options.debug)

version_strings = {
    "CompanyName": author,
    "FileDescription": APP_NAME,
    "FileVersion": ".".join(map(str, version_tuple)),
    "InternalName": name,
    "LegalCopyright": f"© 2026 {author}",
    "OriginalFilename": f"{name}.exe",
    "ProductName": APP_NAME,
    "ProductVersion": product_version,
}
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=version_tuple, prodvers=version_tuple),
    kids=[
        StringFileInfo(
            [
                StringTable(
                    "040904B0",
                    [StringStruct(key, value) for key, value in version_strings.items()],
                )
            ]
        ),
        VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
    ],
)


def bundle_file(path):
    return str(path), path.parent.relative_to(source).as_posix()


package = source / "done_that"
datas = [
    (str(pyproject_path), "done_that"),
    (str(root / "LICENSE"), "done_that"),
    bundle_file(config_path),
    bundle_file(CATALOG_DIR / "config.toml"),
    *(bundle_file(path) for path in sorted((CATALOG_DIR / "licenses").glob("*.txt"))),
    (str(package / "gui" / "assets"), "done_that/gui/assets"),
    (str(package / "gui" / "locales"), "done_that/gui/locales"),
    *copy_metadata("done-that"),
]
for component in ("core", "gui"):
    component_dir = package / component
    contributions_file = component_dir / "contributions.toml"
    if contributions_file.is_file():
        datas.append(bundle_file(contributions_file))
    datas.extend(
        bundle_file(path)
        for path in sorted((component_dir / "licenses").glob("*.txt"))
    )

hidden_imports = []
implementations = {
    "platforms": "platform.py",
    "products": "product.py",
    "games": None,
    "achievements": "save_validation.py",
}
for section, filename in implementations.items():
    for entry in sorted((CATALOG_DIR / section).iterdir()):
        if not entry.is_dir() or not config_includes_uid(config[section], entry.name):
            continue
        entry_config = entry / "config.toml"
        if section != "platforms" and not entry_config.is_file():
            continue
        if filename is not None:
            implementation = entry / filename
            if not implementation.is_file():
                continue
            module = ".".join(implementation.relative_to(source).with_suffix("").parts)
            hidden_imports.append(module)
        datas.extend(
            bundle_file(path)
            for path in sorted(entry.rglob("*"))
            if path.is_file() and path.suffix not in {".py", ".pyc", ".pyo"}
        )

analysis = Analysis(
    [str(root / "main.py")],
    pathex=[str(source)],
    datas=datas,
    hiddenimports=hidden_imports,
    runtime_hooks=[str(root / "debug_runtime.py")] if options.debug else [],
    # Core uses the physical implementation files to distinguish catalog drafts.
    module_collection_mode=dict.fromkeys(hidden_imports, "pyz+py"),
)

# PyInstaller collects the virtual keyboard as a Qt input context plugin.
# Done That uses Qt Widgets and does not need the plugin or its Qt library.
virtual_keyboard_dlls = {"qtvirtualkeyboardplugin.dll", "qt6virtualkeyboard.dll"}
analysis.binaries = [
    entry
    for entry in analysis.binaries
    if Path(entry[0]).name.lower() not in virtual_keyboard_dlls
]

pyz = PYZ(analysis.pure)

if options.debug:
    exe = EXE(
        pyz,
        analysis.scripts,
        exclude_binaries=True,
        name=name,
        version=version_info,
        console=True,
        upx=False,
    )
    bundle = COLLECT(
        exe,
        analysis.binaries,
        analysis.datas,
        name=name,
        upx=False,
    )
else:
    exe = EXE(
        pyz,
        analysis.scripts,
        analysis.binaries,
        analysis.datas,
        name=name,
        version=version_info,
        console=False,
        upx=False,
    )
