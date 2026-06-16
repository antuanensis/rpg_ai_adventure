from __future__ import annotations

from backend.core.rule_engine import RuleEngine
from backend.models.schemas import ActionRequest
from backend.storage.json_store import JsonStore


def test_json_store_saves_and_loads_game_snapshot(tmp_path, world):
    store = JsonStore()
    engine = RuleEngine(world)
    engine.handle(ActionRequest(action_type="take", target_id="item_candle_stub"))

    save_path = tmp_path / "save.json"
    store.save_game(save_path, engine.session, engine.event_log)
    session, event_log = store.load_game(save_path)

    assert session.game_id == engine.session.game_id
    assert len(event_log.events) == 1
    assert event_log.events[0].event_type == "ITEM_ACQUIRED"
    assert event_log.events[0].target_id == "item_candle_stub"


def test_json_store_round_trips_world(tmp_path, world):
    store = JsonStore()
    path = tmp_path / "world.json"

    store.save_world(path, world)
    loaded = store.load_world(path)

    assert loaded.world_id == world.world_id
    assert len(loaded.rooms) == 6
