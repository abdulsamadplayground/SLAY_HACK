"""In-memory repair-session store (spec §4, §7).

No database and no new dependency — sessions live in a process-local dict keyed
by id, exactly like ``demo_mode.DEMO_CASES``. The surface (``create`` / ``get``
/ ``save``) is deliberately the shape a SQLite-backed store would expose, so a
persistence backend can drop in later without touching callers. Access is
guarded by a lock so concurrent requests are safe.
"""

from __future__ import annotations

import threading

from fixfirst.repair.models import RepairSession


class InMemorySessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, RepairSession] = {}
        self._lock = threading.Lock()

    def save(self, session: RepairSession) -> RepairSession:
        with self._lock:
            self._sessions[session.id] = session
        return session

    # Alias kept so a future SQLite store can distinguish insert vs update.
    create = save

    def get(self, session_id: str) -> RepairSession | None:
        with self._lock:
            return self._sessions.get(session_id)

    def all_ids(self) -> list[str]:
        with self._lock:
            return list(self._sessions)

    def reset(self) -> None:
        """Test helper: clear all sessions."""
        with self._lock:
            self._sessions.clear()
