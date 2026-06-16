from __future__ import annotations

import json
from pathlib import Path

from backend.core.event_log import EventLog
from backend.models.schemas import Event, GameSession, WorldContract


class JsonStore:
    """Readable JSON persistence for MVP worlds and save files."""

    def load_world(self, path: str | Path) -> WorldContract:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return WorldContract.model_validate(data)

    def save_world(self, path: str | Path, world: WorldContract) -> None:
        self._write_json(path, world.model_dump(mode="json"))

    def save_game(self, path: str | Path, session: GameSession, event_log: EventLog) -> None:
        data = {
            "session": session.model_dump(mode="json"),
            "events": [event.model_dump(mode="json") for event in event_log.events],
        }
        self._write_json(path, data)

    def load_game(self, path: str | Path) -> tuple[GameSession, EventLog]:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        session = GameSession.model_validate(data["session"])
        events = [Event.model_validate(event_data) for event_data in data.get("events", [])]
        return session, EventLog(session.game_id, events)

    def _write_json(self, path: str | Path, data: dict) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
