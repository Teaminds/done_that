from collections.abc import Iterator
from pathlib import Path
from struct import Struct

_RECORD = Struct("<38s4H")
_MAX_TABLE_SIZE = 10 * _RECORD.size


def iter_score_tables(
    folder: Path | None,
) -> Iterator[tuple[Path, list[tuple[int, int, int]]]]:
    """Yield readable DOS score tables and their entries as (gold, fate, depth)."""
    if folder is None:
        return

    for directory in (folder, folder / "c" / "ROGUE"):
        path = directory / "ROGUE.SCR"
        try:
            if not path.is_file():
                continue
            with path.open("rb") as score_file:
                data = score_file.read(_MAX_TABLE_SIZE + 1)
        except OSError:
            continue

        if not data or len(data) > _MAX_TABLE_SIZE or len(data) % _RECORD.size:
            continue

        entries = [
            (gold, fate, depth)
            for name, rank, gold, fate, depth in _RECORD.iter_unpack(data)
            if name.find(b"\0") > 0 and rank > 0
        ]
        if entries:
            yield path, entries
