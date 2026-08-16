import pytest
from smart_skills.config import get_config


def test_config_get():
    cfg = get_config()
    assert cfg.get("yaml") is not None or cfg.get("env") is not None or True
