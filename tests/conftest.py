from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@pytest.fixture
def work_dir():
    with TemporaryDirectory(prefix="done-that-test-") as directory:
        yield Path(directory)
