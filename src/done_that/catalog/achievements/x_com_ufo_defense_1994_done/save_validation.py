from done_that.core.components.save_validation import SaveValidation
from typing import Any
from pathlib import Path


class SVXComUfoDefense1994(SaveValidation):

    uid: str = "sv_x_com_ufo_defense_1994"
    done: bool = False
    goals: dict[str, bool] = {
        "last_mission_type_is_5": False,
        "last_mission_result_is_1": False,
    }

    @property
    def _save_folder_options(self) -> list[str]:
        return []

    def load(self):
        pass

    def save(self):
        pass

    def check_save_folder(self, folder: Path) -> bool:
        for folder_candidate in (folder, folder / "XCOM"):
            check: bool = (
                folder_candidate.is_dir()
                and (folder_candidate).is_dir()
                and (folder_candidate / "MISSDAT").is_dir()
                and (folder_candidate / "MISSDAT" / "MISSION2.dat").is_file()
            )
            if check:
                return check
        return False

    def get_save_files_paths(self, save_folder_path: Path | None) -> list[Any]:
        if save_folder_path is not None:
            folder = save_folder_path
        else:
            return []
        save_paths = list()
        for folder_candidate in (folder, folder / "XCOM"):
            check: bool = (
                folder_candidate.is_dir()
                and (folder_candidate).is_dir()
                and (folder_candidate / "MISSDAT").is_dir()
                and (folder_candidate / "MISSDAT" / "MISSION2.dat").is_file()
            )
            if check:
                save_paths.append(folder_candidate)
        return save_paths

    def evaluate_save_files(self, save_folder_path: Path | None) -> bool:
        for path in self.get_save_files_paths(save_folder_path):
            mission2 = path / "MISSDAT" / "MISSION2.dat"
            local_goals: dict[str, bool] = self.goals.copy()
            data = mission2.read_bytes()
            if len(data) == 170:
                mission_type = int.from_bytes(data[0x14:0x16], "little")
                mission_result = data[0x4E]

                local_goals["last_mission_type_is_5"] = mission_type == 5
                local_goals["last_mission_result_is_1"] = mission_result == 1

                if all(value is True for value in local_goals.values()):
                    self.goals["last_mission_type_is_5"] = local_goals[
                        "last_mission_type_is_5"
                    ]
                    self.goals["last_mission_result_is_1"] = local_goals[
                        "last_mission_result_is_1"
                    ]
                    self._mark_it_done()
                    return True
        return False


Implementation = SVXComUfoDefense1994
