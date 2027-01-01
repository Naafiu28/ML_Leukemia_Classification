"""Golub's weighted vote, from the 1999 paper this project goes back to.

Every chosen gene votes for one of two leukemias. Its vote counts for more when the
gene separates the two better, and when this patient is further from the middle.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Vote:
    genes: np.ndarray    # which genes vote
    weight: np.ndarray   # signal to noise: above 0 speaks for kind 1
    middle: np.ndarray   # halfway between the two means

    def margin(self, patients: np.ndarray) -> np.ndarray:
        """-1 (all votes for kind 0) to 1 (all votes for kind 1). Golub calls the size of it prediction strength."""
        votes = self.weight * (patients[:, self.genes] - self.middle)
        return votes.sum(1) / np.maximum(np.abs(votes).sum(1), 1e-12)

    def predict(self, patients: np.ndarray) -> np.ndarray:
        return (self.margin(patients) > 0).astype(int)


def separation(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For every gene: how well it separates the two kinds, and the middle between them."""
    zero, one = x[y == 0], x[y == 1]
    m0, m1 = zero.mean(0), one.mean(0)
    return (m1 - m0) / (zero.std(0, ddof=1) + one.std(0, ddof=1) + 1e-12), (m0 + m1) / 2


def pick(strength: np.ndarray, k: int) -> np.ndarray:
    """Half of the genes speak for each kind, like in the paper."""
    order = np.argsort(strength, kind="stable")
    return np.concatenate([order[: k // 2], order[::-1][: k - k // 2]])


def learn(x: np.ndarray, y: np.ndarray, k: int = 30, genes: np.ndarray | None = None) -> Vote:
    """Without "genes", it picks them itself, from these patients only."""
    strength, middle = separation(x, y)
    genes = pick(strength, k) if genes is None else genes
    return Vote(genes, strength[genes], middle[genes])


def folds(y: np.ndarray, n: int) -> np.ndarray:
    """Deals the patients of each kind over n groups, in the order they come."""
    group = np.empty(len(y), int)
    at = 0
    for kind in (0, 1):
        for i in np.flatnonzero(y == kind):
            group[i] = at % n
            at += 1
    return group


def cross_validate(x: np.ndarray, y: np.ndarray, k: int = 30, n: int = 5, peek: bool = False) -> np.ndarray:
    """Hides one group of patients at a time and predicts it from the others.

    peek=True is the mistake this project is about: the genes are picked once, with the
    hidden patients still in the room. Everything after that is done properly.
    """
    genes = learn(x, y, k).genes if peek else None
    group, guess = folds(y, n), np.empty(len(y), int)
    for part in range(n):
        hidden = group == part
        guess[hidden] = learn(x[~hidden], y[~hidden], k, genes).predict(x[hidden])
    return guess
