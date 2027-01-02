from pathlib import Path

from done_that.catalog.products.rogue_steam.score_table import iter_score_tables
from done_that.core.components.save_validation import SaveValidation

_TOTAL_VICTORY = 2
_AMULET_LEVEL = 26


class SVRogueDone(SaveValidation):
    uid = "sv_rogue_done"

    def get_save_files_paths(self, save_folder_path: Path | None) -> list[Path]:
        return [path for path, _ in iter_score_tables(save_folder_path)]

    def evaluate_save_files(self, save_folder_path: Path | None) -> bool:
        for _, entries in iter_score_tables(save_folder_path):
            for gold, fate, depth in entries:
                if gold > 0 and fate == _TOTAL_VICTORY and depth >= _AMULET_LEVEL:
                    self._mark_it_done()
                    return True
        return False


Implementation = SVRogueDone
