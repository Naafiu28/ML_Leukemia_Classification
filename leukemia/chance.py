"""Random numbers that come out the same in Python and in the page (web/js/engine.js)."""

from __future__ import annotations

import numpy as np

STEP = 0x6D2B79F5


def uniform(seed: int, n: int, start: int = 0) -> np.ndarray:
    """n numbers between 0 and 1 (mulberry32). "start" skips that many, so parts can be made on their own."""
    with np.errstate(over="ignore"):
        a = np.uint32(seed) + (np.arange(start + 1, start + n + 1, dtype=np.uint64) * STEP).astype(np.uint32)
        t = (a ^ (a >> np.uint32(15))) * (a | np.uint32(1))
        t = (t + (t ^ (t >> np.uint32(7))) * (t | np.uint32(61))) ^ t
        return ((t ^ (t >> np.uint32(14))).astype(np.float64)) / 4294967296.0


def normal(seed: int, n: int) -> np.ndarray:
    """n numbers from a bell curve (Box-Muller), two at a time."""
    pairs = (n + 1) // 2
    u = uniform(seed, 2 * pairs).reshape(pairs, 2)
    size, turn = np.sqrt(-2 * np.log(1 - u[:, 0])), 2 * np.pi * u[:, 1]
    return np.stack([size * np.cos(turn), size * np.sin(turn)], 1).ravel()[:n]
