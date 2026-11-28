# Python Memory Leak Lab (`tracemalloc` + `weakref` + `pytest`)

A zero-dependency Python 3.12 laboratory reproducing two silent memory leaks that routinely pass code review in long-running Python services—and showing how to catch them automatically in CI with `tracemalloc` and `pytest`.

## Covered Anti-Patterns & Fixes

1. **`@functools.lru_cache` on an instance method** — pins `self` (and every buffer attached to it) inside the class-level cache. Fixed by delegating caching to a pure module-level function keyed on primitives.
2. **Global event bus holding strong references to bound methods** — keeps short-lived subscribers alive forever if they forget to unsubscribe. Fixed using `weakref.WeakMethod` with automatic pruning.

## Quickstart

```bash
# Requires Python 3.10+ (only pytest is needed for tests; benchmark uses stdlib only)
pip install pytest

# Run behavior + tracemalloc regression tests
pytest -v

# Run the 500-cycle memory leak benchmark
python benchmark_leaks.py
```

## Verified Benchmark Results (500 Short-Lived Objects x 64 KB)

| Scenario | Retained (MB) | Peak (MB) | Pinned Objects |
| :--- | ---: | ---: | ---: |
| **1a. `@lru_cache` on method (Leaky)** | 31.41 | 31.49 | 500 |
| **1b. Pure-function cache (Fixed)** | 0.00 | 0.08 | 0 |
| **2a. Strong-ref EventBus (Leaky)** | 31.38 | 31.38 | 500 |
| **2b. WeakMethod EventBus (Fixed)** | 0.00 | 0.06 | 0 |
