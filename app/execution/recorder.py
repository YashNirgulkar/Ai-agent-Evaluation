from typing import Any, List
from datetime import datetime
from app.db.models import TraceEvent

class TraceRecorder:
    """
    Handles recording of events during an agent's execution.
    In Phase 1, this can be a simple in-memory list or direct DB writes.
    """
    def __init__(self, attempt_id: str):
        self.attempt_id = attempt_id
        self.events: List[dict] = []
        self._sequence = 0

    async def record(self, event_type: str, payload: Any, status: str = "success"):
        self._sequence += 1
        event = {
            "attempt_id": self.attempt_id,
            "sequence_number": self._sequence,
            "event_type": event_type,
            "timestamp": datetime.utcnow(),
            "payload": payload,
            "status": status
        }
        self.events.append(event)
        # In a real system, we would write to the DB here or buffer them.
        print(f"[{self._sequence}] {event_type}: {payload}")

    def get_all_events(self) -> List[dict]:
        return self.events
