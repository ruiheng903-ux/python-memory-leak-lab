"""Reproducible tracemalloc benchmark comparing leaky vs fixed Python patterns."""

from __future__ import annotations

import gc
import tracemalloc
from typing import Callable

from leak_lab.fixed import FixedSessionProcessor, FixedSubscriber, WeakEventBus
from leak_lab.leaky import LeakyEventBus, LeakySessionProcessor, LeakySubscriber

CYCLES = 500
PAYLOAD_KB = 64


def measure(label: str, fn: Callable[[], int]) -> dict[str, float | int | str]:
    gc.collect()
    tracemalloc.start()
    try:
        base_cur, _ = tracemalloc.get_traced_memory()
        live_after = fn()
        gc.collect()
        after_cur, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    return {
        "label": label,
        "retained_mb": round((after_cur - base_cur) / (1024 * 1024), 2),
        "peak_mb": round(peak / (1024 * 1024), 2),
        "live_objects": live_after,
    }


def run_leaky_lru() -> int:
    LeakySessionProcessor.compute_score.cache_clear()
    for i in range(CYCLES):
        proc = LeakySessionProcessor(f"s-{i}", payload_kb=PAYLOAD_KB)
        proc.compute_score(3)
    gc.collect()
    return sum(1 for obj in gc.get_objects() if isinstance(obj, LeakySessionProcessor))


def run_fixed_lru() -> int:
    for i in range(CYCLES):
        proc = FixedSessionProcessor(f"s-{i}", payload_kb=PAYLOAD_KB)
        proc.compute_score(3)
        del proc
    gc.collect()
    return sum(1 for obj in gc.get_objects() if isinstance(obj, FixedSessionProcessor))


# Long-lived global buses simulating application-wide singletons.
GLOBAL_LEAKY_BUS = LeakyEventBus()
GLOBAL_WEAK_BUS = WeakEventBus()


def run_leaky_bus() -> int:
    GLOBAL_LEAKY_BUS._listeners.clear()
    for i in range(CYCLES):
        LeakySubscriber(GLOBAL_LEAKY_BUS, f"w-{i}", payload_kb=PAYLOAD_KB)
    gc.collect()
    return GLOBAL_LEAKY_BUS.subscriber_count


def run_fixed_bus() -> int:
    GLOBAL_WEAK_BUS._listeners.clear()
    for i in range(CYCLES):
        sub = FixedSubscriber(GLOBAL_WEAK_BUS, f"w-{i}", payload_kb=PAYLOAD_KB)
        GLOBAL_WEAK_BUS.publish("tick")
        del sub
    gc.collect()
    return GLOBAL_WEAK_BUS.subscriber_count


def main() -> None:
    results = [
        measure("1a. @lru_cache on method (Leaky)", run_leaky_lru),
        measure("1b. Pure-function cache (Fixed)", run_fixed_lru),
        measure("2a. Strong-ref EventBus (Leaky)", run_leaky_bus),
        measure("2b. WeakMethod EventBus (Fixed)", run_fixed_bus),
    ]

    print(f"\n=== Memory Leak Benchmark ({CYCLES} short-lived objects x {PAYLOAD_KB} KB) ===")
    print(f"{'Scenario':<36} {'Retained (MB)':>14} {'Peak (MB)':>12} {'Pinned Objects':>16}")
    print("-" * 82)
    for r in results:
        print(
            f"{r['label']:<36} {r['retained_mb']:>14.2f} {r['peak_mb']:>12.2f} {r['live_objects']:>16}"
        )


if __name__ == "__main__":
    main()
