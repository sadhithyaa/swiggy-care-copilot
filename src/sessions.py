"""Bounded, serialized, process-local agent sessions for the local CPU demo."""
from threading import Lock
from time import monotonic

from .agent import run_agent
from .memory import Memory


class CapacityError(Exception):
    """The session or conversation limit has been reached."""


class Sessions:
    """Serialize changes and inference. Never evict another active conversation."""

    def __init__(self, limit: int, ttl: int, max_turns: int):
        if min(limit, ttl, max_turns) < 1:
            raise ValueError("Session limits must be positive")
        self.limit, self.ttl, self.max_turns = limit, ttl, max_turns
        self._lock = Lock()
        self._entries: dict[str, tuple[float, Memory]] = {}

    def ask(self, key: str, message: str) -> dict:
        with self._lock:
            now = monotonic()
            expired = [k for k, (last, _) in self._entries.items() if now-last >= self.ttl]
            for k in expired:
                del self._entries[k]
            if key in self._entries:
                memory = self._entries[key][1]
            elif len(self._entries) < self.limit:
                memory = Memory()
            else:
                raise CapacityError
            if len(memory.vectors) >= self.max_turns:
                raise CapacityError
            # Part E only appends messages and updates scalar facts. Restore on failure.
            old = memory.facts.copy(), memory.order_blocked, len(memory.history), len(memory.vectors)
            try:
                result = run_agent(message, memory)
            except Exception:
                memory.facts, memory.order_blocked, messages, vectors = old
                del memory.history[messages:]
                del memory.vectors[vectors:]
                raise
            self._entries[key] = monotonic(), memory
            return result
