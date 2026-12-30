from done_that.core.components.save_validation import SaveValidation
from typing import Any
from pathlib import Path
import dclimplode


class SVSpaceQuestV(SaveValidation):

    uid: str = "sv_space_quest_v"
    done: bool = False
    goals: dict[str, bool] = {"room_240": False, "eureka.puke_7": False}

    @property
    def _save_folder_options(self) -> list[str]:
        return []

    def load(self):
        pass

    def save(self):
        pass

    def get_save_files_paths(self, save_folder_path: Path | None) -> list[Any]:
        if save_folder_path is not None:
            folder = save_folder_path
        else:
            return []
        save_paths = list()
        for folder_candidate in (folder, folder / "sq5"):
            save_paths.extend(
                sorted(
                    path
                    for path in folder_candidate.glob("SQ5SG.[0-9][0-9][0-9]")
                    if path.is_file()
                )
            )
        return save_paths

    def evaluate_save_files(self, save_folder_path: Path) -> bool:
        save_paths = self.get_save_files_paths(save_folder_path)
        for path in save_paths:
            local_goals: dict[str, bool] = self.goals.copy()
            data = path.read_bytes()
            first_size = int.from_bytes(data[9:11], "little")
            second_size_at = 11 + first_size

            second_start = second_size_at + 2
            second_size = int.from_bytes(data[second_size_at:second_start], "little")
            second_end = second_start + second_size

            second_block = data[second_start:second_end]

            heap = dclimplode.decompressobj().decompress(second_block)

            room = int.from_bytes(heap[0x186A:0x186C], "little")
            puke = int.from_bytes(heap[0x46EA:0x46EC], "little")

            local_goals["room_240"] = room == 240
            local_goals["eureka.puke_7"] = puke == 7

            if all(value is True for value in local_goals.values()):
                self.goals["room_240"] = local_goals["room_240"]
                self.goals["eureka.puke_7"] = local_goals["eureka.puke_7"]
                self._mark_it_done()
                return True
        return False


Implementation = SVSpaceQuestV
