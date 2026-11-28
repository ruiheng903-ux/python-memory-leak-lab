"""Leak-free equivalents using pure-function caching and weakref.WeakMethod."""

from __future__ import annotations

import weakref
from functools import lru_cache
from typing import Callable


@lru_cache(maxsize=1024)
def _compute_score_pure(buffer_kb: int, factor: int) -> int:
    """Cache primitive inputs instead of `self` so instances can be garbage-collected."""
    return buffer_kb * factor


class FixedSessionProcessor:
    """Delegates caching to a module-level pure function keyed on primitives."""

    def __init__(self, session_id: str, payload_kb: int = 64) -> None:
        self.session_id = session_id
        self._buffer = bytearray(payload_kb * 1024)

    def compute_score(self, factor: int) -> int:
        return _compute_score_pure(len(self._buffer) // 1024, factor)


class WeakEventBus:
    """Stores weak references to bound methods so dead subscribers are pruned automatically."""

    def __init__(self) -> None:
        self._listeners: list[weakref.WeakMethod[Callable[[str], None]]] = []

    def subscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(weakref.WeakMethod(callback))

    def publish(self, event: str) -> int:
        alive: list[weakref.WeakMethod[Callable[[str], None]]] = []
        delivered = 0
        for ref in self._listeners:
            cb = ref()
            if cb is not None:
                cb(event)
                alive.append(ref)
                delivered += 1
        self._listeners = alive
        return delivered

    @property
    def subscriber_count(self) -> int:
        self._listeners = [ref for ref in self._listeners if ref() is not None]
        return len(self._listeners)


class FixedSubscriber:
    """Short-lived worker that is collected as soon as callers drop references."""

    def __init__(self, bus: WeakEventBus, worker_id: str, payload_kb: int = 64) -> None:
        self.worker_id = worker_id
        self._buffer = bytearray(payload_kb * 1024)
        self.events_seen = 0
        bus.subscribe(self.on_event)

    def on_event(self, _event: str) -> None:
        self.events_seen += 1
