from pathlib import Path

from done_that.catalog.products.assassins_creed_steam.product import (
    COMPLETION_FLAG_OFFSET,
    SAVE_SIGNATURE,
    iter_save_files,
)
from done_that.core.components.save_validation import SaveValidation

# These fields were identified in PC Director's Cut saves by comparison with RAW data.
_EVENT_PREFIX = bytes.fromhex("00 00 00 03 00 00 00 00 01 34 97 9A 81 FF FF")
_FINAL_FIGHT_EVENT_ID = bytes.fromhex("AE 77 FE 88")
_CREDITS_EVENT_ID = bytes.fromhex("E1 90 EC 14")


def _event_is_completed(data: bytes, event_id: bytes) -> bool:
    signature = event_id + _EVENT_PREFIX
    offset = data.find(signature)
    if offset == -1 or data.find(signature, offset + 1) != -1:
        return False

    length_offset = offset + 69
    status_offset = offset + 76
    # Replaying an older memory can reset MissionStatus while preserving IsCompleted.
    status = data[status_offset : status_offset + 3]
    return data[
        length_offset : length_offset + 4
    ] == b"\x00\x00\x00\x06" and status in (b"\x03\x01\x00", b"\x00\x01\x00")


def _save_is_completed(data: bytes) -> bool:
    return (
        len(data) > COMPLETION_FLAG_OFFSET
        and int.from_bytes(data[:4], "big") == len(data)
        and data[4:8] == SAVE_SIGNATURE
        and data[COMPLETION_FLAG_OFFSET] == 1
        and _event_is_completed(data, _FINAL_FIGHT_EVENT_ID)
        and _event_is_completed(data, _CREDITS_EVENT_ID)
    )


class SVAssassinsCreed(SaveValidation):
    uid = "sv_assassins_creed"

    def get_save_files_paths(self, save_folder_path: Path | None) -> list[Path]:
        if save_folder_path is None:
            return []
        return list(iter_save_files(save_folder_path))

    def evaluate_save_files(self, save_folder_path: Path | None) -> bool:
        for path in self.get_save_files_paths(save_folder_path):
            try:
                data = path.read_bytes()
            except OSError:
                continue

            if _save_is_completed(data):
                self._mark_it_done()
                return True
        return False


Implementation = SVAssassinsCreed
