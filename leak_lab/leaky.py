"""Two realistic Python memory leaks that slip past normal code review."""

from __future__ import annotations

from functools import lru_cache
from typing import Callable


class LeakySessionProcessor:
    """Anti-pattern #1: @lru_cache on an instance method pins `self` in memory."""

    def __init__(self, session_id: str, payload_kb: int = 64) -> None:
        self.session_id = session_id
        # Simulates a parsed request payload / document buffer attached to the instance.
        self._buffer = bytearray(payload_kb * 1024)

    @lru_cache(maxsize=1024)
    def compute_score(self, factor: int) -> int:
        return (len(self._buffer) // 1024) * factor


class LeakyEventBus:
    """Anti-pattern #2: Global subscriber list holding strong references to bound methods."""

    def __init__(self) -> None:
        self._listeners: list[Callable[[str], None]] = []

    def subscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(callback)

    def publish(self, event: str) -> int:
        for cb in self._listeners:
            cb(event)
        return len(self._listeners)

    @property
    def subscriber_count(self) -> int:
        return len(self._listeners)


class LeakySubscriber:
    """Short-lived worker holding a buffer that forgets to unsubscribe."""

    def __init__(self, bus: LeakyEventBus, worker_id: str, payload_kb: int = 64) -> None:
        self.worker_id = worker_id
        self._buffer = bytearray(payload_kb * 1024)
        self.events_seen = 0
        bus.subscribe(self.on_event)

    def on_event(self, _event: str) -> None:
        self.events_seen += 1
