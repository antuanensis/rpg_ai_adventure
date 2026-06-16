from __future__ import annotations

from pathlib import Path

import pytest

from backend.core.rule_engine import RuleEngine
from backend.core.validators import validate_world
from backend.storage.json_store import JsonStore


WORLD_PATH = Path(__file__).resolve().parents[1] / "backend" / "examples" / "gothic_manor_world.json"


@pytest.fixture
def world():
    return JsonStore().load_world(WORLD_PATH)


@pytest.fixture
def engine(world):
    report = validate_world(world)
    assert report.is_valid, report.errors
    return RuleEngine(world)
