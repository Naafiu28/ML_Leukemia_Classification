"""Made-up patients. Their genes are random numbers, so the truth about them is known."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from leukemia.chance import normal, uniform

GENES = 7129     # as many as on the chip of 1999
PATIENTS = 38    # as many as in the first group of that study


@dataclass
class Patients:
    x: np.ndarray        # one row for each patient, one column for each gene
    y: np.ndarray        # 0 for ALL (acute lymphoblastic), 1 for AML (acute myeloid)
    markers: int = 0     # the first genes really differ, this many of them
    strength: float = 0  # by this many standard deviations


def coin_flips(seed: int, n: int = PATIENTS, genes: int = GENES) -> Patients:
    """Nothing to find: every gene is noise, and every diagnosis is a coin flip."""
    y = (uniform(seed ^ 0xC01, n) < 0.5).astype(int)
    return Patients(normal(seed, n * genes).reshape(n, genes), y)


def planted(seed: int, strength: float, n: int = PATIENTS, markers: int = 40, genes: int = GENES) -> Patients:
    """Something to find: the two kinds differ in some genes, half of them upwards and half downwards."""
    x, y = normal(seed, n * genes).reshape(n, genes), np.arange(n) % 2
    x[:, :markers] += shift(y, np.arange(markers), strength)
    return Patients(x, y, markers, strength)


def shift(y: np.ndarray, genes: np.ndarray, strength: float) -> np.ndarray:
    return np.outer(y - 0.5, np.where(genes % 2 == 0, 1, -1) * strength)


def strangers(seed: int, of: Patients, genes: np.ndarray, n: int = 1000) -> tuple[np.ndarray, np.ndarray]:
    """New patients of the same sort, to see how good a model really is. Only the genes that are asked for."""
    x, y = normal(seed ^ 0x57A, n * len(genes)).reshape(n, len(genes)), np.arange(n) % 2
    real = genes < of.markers
    x[:, real] += shift(y, genes[real], of.strength)
    return x, y
