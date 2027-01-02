from collections.abc import Iterator
from pathlib import Path

from done_that.core.components.product import Product

SAVE_SIGNATURE = bytes.fromhex("12 34 FE DC")
COMPLETION_FLAG_OFFSET = 0x1F9


def iter_save_files(folder: Path) -> Iterator[Path]:
    for path in folder.glob("*.sav"):
        try:
            size = path.stat().st_size
            if size <= COMPLETION_FLAG_OFFSET or not path.is_file():
                continue
            with path.open("rb") as file:
                header = file.read(8)
            if (
                header[4:8] == SAVE_SIGNATURE
                and int.from_bytes(header[:4], "big") == size
            ):
                yield path
        except OSError:
            continue


class ProductAssassinsCreedSteam(Product):
    def check_save_folder(self, folder: Path) -> bool:
        return next(iter_save_files(folder), None) is not None


Implementation = ProductAssassinsCreedSteam
