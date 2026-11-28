"""Behavior and tracemalloc memory-leak regression tests."""

from __future__ import annotations

import gc
import tracemalloc

from leak_lab.fixed import FixedSessionProcessor, FixedSubscriber, WeakEventBus
from leak_lab.leaky import LeakyEventBus, LeakySessionProcessor, LeakySubscriber


def test_session_processors_return_identical_scores() -> None:
    leaky = LeakySessionProcessor("s-1", payload_kb=64)
    fixed = FixedSessionProcessor("s-1", payload_kb=64)
    assert leaky.compute_score(3) == fixed.compute_score(3) == 192


def test_fixed_session_processor_does_not_leak_memory() -> None:
    gc.collect()
    tracemalloc.start()
    try:
        base_current, _ = tracemalloc.get_traced_memory()
        for i in range(300):
            proc = FixedSessionProcessor(f"s-{i}", payload_kb=64)
            assert proc.compute_score(2) == 128
        gc.collect()
        after_current, _ = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    growth_mb = (after_current - base_current) / (1024 * 1024)
    # 300 * 64 KB would be ~18.75 MB if leaked; fixed version stays near 0 MB.
    assert growth_mb < 0.5, f"Unexpected memory growth: {growth_mb:.2f} MB"


def test_weak_event_bus_prunes_dead_subscribers() -> None:
    bus = WeakEventBus()

    for i in range(200):
        sub = FixedSubscriber(bus, f"w-{i}", payload_kb=64)
        assert bus.publish("ping") >= 1
        assert sub.events_seen == 1
        del sub

    gc.collect()
    assert bus.subscriber_count == 0


def test_leaky_event_bus_retains_dead_subscribers() -> None:
    bus = LeakyEventBus()
    for i in range(50):
        LeakySubscriber(bus, f"w-{i}", payload_kb=16)

    gc.collect()
    # Demonstrates the bug: all 50 dead subscribers remain pinned in memory.
    assert bus.subscriber_count == 50
