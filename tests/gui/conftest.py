from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QApplication

from done_that.core.components.achievement import Achievement
from done_that.core.components.game import Game
from done_that.core.components.localized_text import LocalizedText
from done_that.core.components.product import Product
from done_that.core.components.save_validation import SaveValidation


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(["done-that-tests", "-platform", "offscreen"])
    return app


@pytest.fixture
def show_widget(qapp):
    widgets = []

    def show(widget, width, height):
        widgets.append(widget)
        widget.resize(width, height)
        widget.show()
        qapp.processEvents()
        return widget

    yield show

    for widget in widgets:
        widget.close()
        widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


@pytest.fixture
def make_product():
    def make(uid, *, owned=False, platform_name="local"):
        product = Mock(spec=Product)
        product.uid = uid
        product.name = LocalizedText(uid)
        product.platform = SimpleNamespace(platform_name=platform_name)
        product.check_ownership.return_value = owned
        return product

    return make


@pytest.fixture
def make_achievement(make_product):
    def make(uid, *, owned=False, done=False):
        product = make_product(f"{uid}-product", owned=owned)
        game = Game(f"{uid}-game", {product}, LocalizedText("Sample game"), "2000")
        achievement = Achievement(
            uid, game, Mock(spec=SaveValidation), LocalizedText(uid), None, None
        )
        achievement.done = done
        return achievement

    return make


@pytest.fixture
def write_icon(qapp, work_dir):
    def write(filename, color):
        path = work_dir / filename
        pixmap = QPixmap(32, 32)
        pixmap.fill(QColor(color))
        assert pixmap.save(str(path))
        return path

    return write
