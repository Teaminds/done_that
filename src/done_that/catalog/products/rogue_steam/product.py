from pathlib import Path

from done_that.core.components.product import Product

from .score_table import iter_score_tables


class ProductRogueSteam(Product):
    def check_save_folder(self, folder: Path) -> bool:
        return next(iter_score_tables(folder), None) is not None


Implementation = ProductRogueSteam
