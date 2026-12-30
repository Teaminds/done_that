from abc import ABC, abstractmethod
from enum import Enum
from os.path import expanduser, expandvars
from platformdirs import user_documents_path
from typing import Any
from pathlib import Path
from done_that.core.components.product import Product
import sys


class ProductSpaceQuestV(Product):

    def check_save_folder(self, folder: Path) -> bool:
        for folder_candidate in (folder, folder / "sq5"):
            check: bool = (
                folder_candidate.is_dir()
                and (folder_candidate).is_dir()
                and (folder_candidate / "SQ5SG.DIR").is_file()
                and any(
                    path.is_file()
                    for path in folder_candidate.glob("SQ5SG.[0-9][0-9][0-9]")
                )
            )
            if check:
                return check
        return False


Implementation = ProductSpaceQuestV
