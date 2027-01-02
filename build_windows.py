import shutil
import stat
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import mkdtemp

from packaging.version import Version

ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "DoneThat.spec"
BUILD_DIR = ROOT / "build"
RELEASE_DIR = BUILD_DIR / "release"


def build_name(config: str, version: Version, *, debug: bool = False) -> str:
    name = "DoneThat" if config == "all" else f"DoneThat-{config}"
    if debug:
        name += "-debug"
    version_label = str(version).replace("!", "-").replace("+", "_")
    return f"{name}-{version_label}"


def check_build_path(path: Path) -> None:
    if path.resolve() != path:
        raise SystemExit(f"Build path must not be a link: {path}")


def build(
    staging: Path, work_dir: Path, config: str, version: Version, *, debug: bool = False
) -> Path:
    check_build_path(work_dir / SPEC.stem)
    name = build_name(config, version, debug=debug)
    filename = f"{name}.exe"
    options = ["--debug"] if debug else []
    print(f"Building {name}", flush=True)
    try:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--noconfirm",
                "--distpath",
                str(staging),
                "--workpath",
                str(work_dir),
                str(SPEC),
                "--",
                "--config",
                config,
                *options,
            ],
            cwd=ROOT,
            check=True,
        )
    except subprocess.CalledProcessError as error:
        raise SystemExit(
            f"PyInstaller failed while building {name} (exit code {error.returncode})."
        ) from None

    output = staging / (name if debug else filename)
    executable = output / filename if debug else output
    if not executable.is_file():
        raise SystemExit(f"The build did not produce {executable}")
    return output


def replace_builds(outputs: list[Path], backup_dir: Path) -> None:
    RELEASE_DIR.mkdir(exist_ok=True)
    backup_dir.mkdir()
    for output in outputs:
        check_build_path(output)
        check_build_path(RELEASE_DIR / output.name)
        mode = output.stat().st_mode
        if not mode & stat.S_IWRITE:
            output.chmod(mode | stat.S_IWRITE)

    moved = []
    try:
        for output in outputs:
            target = RELEASE_DIR / output.name
            backup = backup_dir / output.name
            if target.exists():
                target.rename(backup)
            moved.append((output, target, backup))
            output.rename(target)
    except (OSError, KeyboardInterrupt):
        for output, target, backup in reversed(moved):
            if target.exists():
                target.rename(output)
            if backup.exists():
                backup.rename(target)
        raise


def retry_read_only_removal(remove, path, error_info):
    error = error_info[1]
    if not isinstance(error, PermissionError):
        raise error
    Path(path).chmod(stat.S_IWRITE)
    remove(path)


def main() -> None:
    check_build_path(RELEASE_DIR)
    with (ROOT / "pyproject.toml").open("rb") as file:
        version = Version(tomllib.load(file)["project"]["version"])
    print("Refreshing installed project metadata", flush=True)
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-e", ".", "--no-deps"],
            cwd=ROOT,
            check=True,
        )
    except subprocess.CalledProcessError as error:
        raise SystemExit(
            f"Could not refresh project metadata (exit code {error.returncode})."
        ) from None

    BUILD_DIR.mkdir(exist_ok=True)
    staging = Path(mkdtemp(prefix="release-", dir=BUILD_DIR))
    try:
        outputs = [
            build(staging, BUILD_DIR, "all", version, debug=True),
            build(staging, BUILD_DIR, "all", version),
            build(staging, BUILD_DIR / "no-dclimplode", "no-dclimplode", version),
        ]
        replace_builds(outputs, staging / "previous")
    except (OSError, SystemExit) as error:
        raise SystemExit(f"{error}\nBuild files kept in {staging}") from None

    print(f"All three builds are ready in {RELEASE_DIR}")
    check_build_path(staging)
    try:
        shutil.rmtree(staging, onerror=retry_read_only_removal)
    except OSError as error:
        print(
            f"Could not remove temporary build folder {staging}: {error}",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
