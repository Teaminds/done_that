from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from done_that.core import core as core_module


@pytest.fixture
def work_dir():
    with TemporaryDirectory(prefix="done-that-test-") as directory:
        yield Path(directory)


@pytest.fixture
def profile_path(monkeypatch, work_dir):
    path = work_dir / "save.json"
    monkeypatch.setattr(core_module, "SAVE_PATH", path)
    return path
