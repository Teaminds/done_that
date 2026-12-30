from abc import ABC, abstractmethod
from enum import Enum
from os.path import expanduser, expandvars
from platformdirs import user_documents_path
from typing import Any
from pathlib import Path
from done_that.core.components.product import Product
import sys


class ProductXComUfoDefense1994(Product):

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


Implementation = ProductXComUfoDefense1994
