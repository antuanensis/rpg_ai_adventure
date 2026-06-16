from __future__ import annotations

from backend.models.schemas import ActionRequest


def test_locked_movement_is_rejected_without_event(engine):
    result = engine.handle(ActionRequest(action_type="move", direction="north"))

    assert not result.success
    assert "locked" in result.message
    assert result.events == []
    assert engine.state.current_room_id == "room_foyer"
    assert any(action.command == "go north" for action in result.available_actions)


def test_action_result_lists_available_actions(engine):
    result = engine.handle(ActionRequest(action_type="look"))

    commands = {action.command for action in result.available_actions}
    assert "look" in commands
    assert "inventory" in commands
    assert "go east" in commands
    assert "go west" in commands
    assert "take Candle Stub" in commands
    assert "inspect Gallery Door" in commands


def test_container_opening_reveals_key_and_take_commits_event(engine):
    engine.handle(ActionRequest(action_type="move", direction="east"))

    take_before_open = engine.handle(ActionRequest(action_type="take", target_id="item_tarnished_key"))
    assert not take_before_open.success

    opened = engine.handle(ActionRequest(action_type="open", target_id="entity_rolltop_desk"))
    taken = engine.handle(ActionRequest(action_type="take", target_id="item_tarnished_key"))

    assert opened.events[0].event_type == "CONTAINER_OPENED"
    assert taken.events[0].event_type == "ITEM_ACQUIRED"
    assert "item_tarnished_key" in taken.player_state.inventory


def test_non_item_entities_cannot_enter_inventory(engine):
    result = engine.handle(ActionRequest(action_type="take", target_id="entity_gallery_door"))

    assert not result.success
    assert result.events == []
    assert "not an inventory item" in result.message


def test_inspecting_clue_discovers_it(engine):
    engine.handle(ActionRequest(action_type="move", direction="east"))

    result = engine.handle(ActionRequest(action_type="inspect", target_id="entity_steward_note"))

    assert [event.event_type for event in result.events] == ["ENTITY_INSPECTED", "CLUE_DISCOVERED"]
    assert "entity_steward_note" in result.player_state.discovered_clues


def test_full_example_world_playthrough_completes(engine):
    commands = [
        ActionRequest(action_type="move", direction="east"),
        ActionRequest(action_type="open", target_id="entity_rolltop_desk"),
        ActionRequest(action_type="take", target_id="item_tarnished_key"),
        ActionRequest(action_type="inspect", target_id="entity_steward_note"),
        ActionRequest(action_type="move", direction="west"),
        ActionRequest(action_type="move", direction="west"),
        ActionRequest(action_type="take", target_id="item_bell_clapper"),
        ActionRequest(action_type="move", direction="east"),
        ActionRequest(action_type="use_item_on", item_id="item_tarnished_key", target_id="entity_gallery_door"),
        ActionRequest(action_type="move", direction="north"),
        ActionRequest(action_type="solve_puzzle", puzzle_id="puzzle_portrait_name", answer="Eleanor"),
        ActionRequest(action_type="move", direction="east"),
        ActionRequest(action_type="talk", target_id="npc_elias_crow"),
        ActionRequest(action_type="use_item_on", item_id="item_bell_clapper", target_id="entity_chapel_bell"),
        ActionRequest(action_type="move", direction="down"),
        ActionRequest(action_type="finish"),
    ]

    for command in commands:
        result = engine.handle(command)
        assert result.success, result.message

    state = engine.state
    assert state.status == "completed"
    assert "item_mourning_locket" in state.inventory
    assert "puzzle_portrait_name" in state.solved_puzzles
    assert "puzzle_chapel_bell" in state.solved_puzzles
    assert state.triggered_endings == ["ending_seal_manor"]
    assert state.completed_quests == ["quest_escape_manor"]


def test_use_item_on_altar_can_trigger_ending(engine):
    for command in [
        ActionRequest(action_type="move", direction="east"),
        ActionRequest(action_type="open", target_id="entity_rolltop_desk"),
        ActionRequest(action_type="take", target_id="item_tarnished_key"),
        ActionRequest(action_type="inspect", target_id="entity_steward_note"),
        ActionRequest(action_type="move", direction="west"),
        ActionRequest(action_type="move", direction="west"),
        ActionRequest(action_type="take", target_id="item_bell_clapper"),
        ActionRequest(action_type="move", direction="east"),
        ActionRequest(action_type="use_item_on", item_id="item_tarnished_key", target_id="entity_gallery_door"),
        ActionRequest(action_type="move", direction="north"),
        ActionRequest(action_type="solve_puzzle", puzzle_id="puzzle_portrait_name", answer="eleanor"),
        ActionRequest(action_type="move", direction="east"),
        ActionRequest(action_type="use_item_on", item_id="item_bell_clapper", target_id="entity_chapel_bell"),
        ActionRequest(action_type="move", direction="down"),
    ]:
        assert engine.handle(command).success

    result = engine.handle(
        ActionRequest(action_type="use_item_on", item_id="item_mourning_locket", target_id="entity_black_altar")
    )

    assert result.success
    assert result.player_state.status == "completed"
    assert [event.event_type for event in result.events] == [
        "ITEM_USED",
        "ENDING_TRIGGERED",
        "QUEST_ADVANCED",
    ]


def test_debug_state_includes_events_puzzles_quests_and_available_actions(engine):
    engine.handle(ActionRequest(action_type="move", direction="east"))

    result = engine.handle(ActionRequest(action_type="debug"))

    assert result.success
    assert "Event log:" in result.message
    assert "event_000001 PLAYER_MOVED target=room_library" in result.message
    assert "Puzzle state:" in result.message
    assert "puzzle_portrait_name status=unsolved" in result.message
    assert "Quest state:" in result.message
    assert "quest_escape_manor status=blocked" in result.message
    assert "Available actions:" in result.message
    assert "open Rolltop Desk (open)" in result.message
