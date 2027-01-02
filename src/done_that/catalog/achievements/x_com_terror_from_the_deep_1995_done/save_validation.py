from pathlib import Path

from done_that.catalog.products.x_com_terror_from_the_deep_steam.product import (
    MISSION_RECORD_SIZE,
    find_mission_files,
)
from done_that.core.components.save_validation import SaveValidation


class SVXComTerrorFromTheDeep1995(SaveValidation):
    uid = "sv_x_com_terror_from_the_deep_1995"

    def __init__(self) -> None:
        self.goals = {
            "last_mission_type_is_6": False,
            "last_mission_result_is_1": False,
        }

    def get_save_files_paths(self, save_folder_path: Path | None) -> list[Path]:
        if save_folder_path is None:
            return []
        return list(find_mission_files(save_folder_path, "MISSION2.DAT"))

    def evaluate_save_files(self, save_folder_path: Path | None) -> bool:
        for path in self.get_save_files_paths(save_folder_path):
            try:
                with path.open("rb") as mission_file:
                    data = mission_file.read(MISSION_RECORD_SIZE + 1)
            except OSError:
                continue

            if len(data) != MISSION_RECORD_SIZE:
                continue

            goals = {
                "last_mission_type_is_6": int.from_bytes(data[0x14:0x16], "little")
                == 6,
                "last_mission_result_is_1": data[0x4E] == 1,
            }
            if all(goals.values()):
                self.goals = goals
                self._mark_it_done()
                return True
        return False


Implementation = SVXComTerrorFromTheDeep1995
