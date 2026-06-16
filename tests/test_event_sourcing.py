from __future__ import annotations

from backend.core.event_log import EventLog
from backend.core.rule_engine import create_new_session
from backend.core.state_engine import StateEngine


def test_state_rebuilds_from_initial_session_and_events(world):
    session = create_new_session(world, game_id="game_test")
    log = EventLog(session.game_id)
    log.append("ITEM_ACQUIRED", target_id="item_candle_stub")
    log.append("PLAYER_MOVED", target_id="room_library", payload={"direction": "east"})
    log.append("CLUE_DISCOVERED", target_id="entity_steward_note")

    state = StateEngine(world).rebuild(session, log.events)

    assert state.current_room_id == "room_library"
    assert state.inventory == ["item_candle_stub"]
    assert state.discovered_clues == ["entity_steward_note"]
    assert state.event_count == 3


def test_event_ids_are_stable_and_ordered():
    log = EventLog("game_test")

    first = log.append("ITEM_ACQUIRED", target_id="item_candle_stub")
    second = log.append("PLAYER_MOVED", target_id="room_library")

    assert first.event_id == "event_000001"
    assert second.event_id == "event_000002"
    assert log.dependency_specs() == {
        "ITEM_ACQUIRED:item_candle_stub",
        "PLAYER_MOVED:room_library",
    }
