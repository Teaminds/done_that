from collections.abc import Iterator
from itertools import chain
from pathlib import Path

from done_that.core.components.product import Product

MISSION_RECORD_SIZE = 172


def _named_entries(folder: Path, names: tuple[str, ...]) -> Iterator[Path]:
    try:
        for entry in folder.iterdir():
            if entry.name.casefold() in names:
                yield entry
    except OSError:
        return


def find_mission_files(folder: Path, *names: str) -> Iterator[Path]:
    filenames = tuple(name.casefold() for name in names)
    for game_folder in chain((folder,), _named_entries(folder, ("tfd",))):
        for mission_folder in _named_entries(game_folder, ("missdat",)):
            for path in _named_entries(mission_folder, filenames):
                try:
                    if path.is_file() and path.stat().st_size == MISSION_RECORD_SIZE:
                        yield path
                except OSError:
                    continue


class ProductXComTerrorFromTheDeepSteam(Product):
    def check_save_folder(self, folder: Path) -> bool:
        return any(find_mission_files(folder, "MISSION.DAT", "MISSION2.DAT"))


Implementation = ProductXComTerrorFromTheDeepSteam
