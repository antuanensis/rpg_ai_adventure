from __future__ import annotations

from collections.abc import Iterable

from backend.models.schemas import Event


class EventLog:
    """Append-only event log for a single game session."""

    def __init__(self, game_id: str, events: Iterable[Event] | None = None) -> None:
        self.game_id = game_id
        self._events: list[Event] = list(events or [])

    @property
    def events(self) -> list[Event]:
        return list(self._events)

    def append(
        self,
        event_type: str,
        actor_id: str = "player",
        target_id: str | None = None,
        payload: dict | None = None,
        narration: str = "",
    ) -> Event:
        event = Event(
            event_id=self.next_event_id(),
            game_id=self.game_id,
            actor_id=actor_id,
            event_type=event_type,
            target_id=target_id,
            payload=payload or {},
            narration=narration,
        )
        self._events.append(event)
        return event

    def extend(self, events: Iterable[Event]) -> None:
        self._events.extend(events)

    def next_event_id(self) -> str:
        return f"event_{len(self._events) + 1:06d}"

    def dependency_specs(self) -> set[str]:
        return {spec for event in self._events if (spec := event.dependency_spec())}

    def has_event(self, event_type: str, target_id: str | None = None) -> bool:
        for event in self._events:
            if event.event_type != event_type:
                continue
            if target_id is not None and event.target_id != target_id:
                continue
            return True
        return False
