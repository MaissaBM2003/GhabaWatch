import pytest

from scripts.config import load_settings


@pytest.fixture
def settings():
    return load_settings()
