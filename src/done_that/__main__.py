import sys
from argparse import ArgumentParser

from .core.components.utils import ConfigError, load_toml
from .core.core import CONFIGS_DIR, Core
from .gui.app import run_gui


def main() -> int:
    parser = ArgumentParser(allow_abbrev=False)
    configs = sorted(path.stem for path in CONFIGS_DIR.glob("*.toml"))
    default_config = "all"
    if getattr(sys, "frozen", False) and len(configs) == 1:
        default_config = configs[0]
    parser.add_argument(
        "--config",
        choices=configs,
        default=default_config,
        help=f"catalog configuration to load (default: {default_config})",
    )
    parser.add_argument("--debug", action="store_true", help="use debug profile")
    args, qt_args = parser.parse_known_args()
    config_path = CONFIGS_DIR / f"{args.config}.toml"
    try:
        config = load_toml(config_path)
        core = Core(config, config_path=config_path, debug=args.debug)
        return run_gui(core, [sys.argv[0], *qt_args])
    except ConfigError as error:
        print(f"Configuration error\n{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
