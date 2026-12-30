from abc import ABC, abstractmethod
from typing import Any
from pathlib import Path


class SaveValidation(ABC):

    uid: str
    done: bool = False
    goals: dict[str, bool]

    def _mark_it_done(self):
        self.done = True

    @abstractmethod
    def get_save_files_paths(self, save_folder_path: Path) -> list[Any]:
        return []

    @abstractmethod
    def evaluate_save_files(self, save_folder_path: Path) -> bool:
        return False
