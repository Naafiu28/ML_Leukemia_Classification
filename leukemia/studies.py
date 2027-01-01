"""Hundreds of simulated studies: what does each way of testing claim, and what is true?

python -m leukemia studies   writes web/results.json, which the page and the readme show.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable

import numpy as np

from leukemia.patients import Patients, coin_flips, planted, strangers
from leukemia.vote import cross_validate, folds, learn

GENES_PICKED = 30
SIZES = (20, 38, 72, 150, 300)
STRENGTHS = (0, 0.25, 0.5, 0.75, 1, 1.25, 1.5)


def right(guess: np.ndarray, y: np.ndarray) -> float:
    return float((guess == y).mean())


def one_study(people: Patients, seed: int) -> dict[str, float]:
    """The same patients, tested in two ways, and the truth."""
    x, y, k = people.x, people.y, GENES_PICKED
    model = learn(x, y, k)
    new_x, new_y = strangers(seed, people, model.genes)
    votes = model.weight * (new_x - model.middle)
    return {"peek": right(cross_validate(x, y, k, peek=True), y), "honest": right(cross_validate(x, y, k), y),
            "truth": right((votes.sum(1) > 0).astype(int), new_y), "found": int((model.genes < people.markers).sum())}


def average(rows: list[dict[str, float]]) -> dict[str, float]:
    return {key: round(float(np.mean([row[key] for row in rows])), 4) for key in rows[0]}


def coins(times: int = 200) -> dict[str, list[float]]:
    rows = [one_study(coin_flips(seed), seed) for seed in range(1, times + 1)]
    return {key: [round(row[key], 4) for row in rows] for key in ("peek", "honest")}


def curves(times: int = 200, tell: Callable[[str], None] = print) -> dict[str, list[dict]]:
    found = {}
    for n in SIZES:
        found[str(n)] = [{"strength": s, **average([one_study(planted(1000 + seed, s, n), 1000 + seed) for seed in range(times)])} for s in STRENGTHS]
        tell(f"{n} patients: " + ", ".join(f"{row['strength']} SD {row['peek']:.0%} / {row['honest']:.0%} / {row['truth']:.0%}" for row in found[str(n)]))
    return found


def classifiers(times: int = 100, strength: float = 0.75, tell: Callable[[str], None] = print) -> dict[str, dict]:
    """The same two ways of testing with well-known classifiers from scikit-learn."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.feature_selection import SelectKBest, f_classif
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import LinearSVC

    warnings.filterwarnings("ignore", category=RuntimeWarning)
    kinds = {"Logistic regression": lambda: LogisticRegression(max_iter=2000), "Linear SVM": lambda: LinearSVC(C=0.5, max_iter=5000),
             "Random forest": lambda: RandomForestClassifier(100, random_state=0, n_jobs=-1)}
    found = {}
    for world, make in (("coins", coin_flips), ("planted", lambda seed: planted(seed, strength))):
        rows: dict[str, list] = {name: [] for name in (*kinds, "Golub's vote")}
        for seed in range(5001, 5001 + times):
            people = make(seed)
            x, y, group = people.x, people.y, folds(people.y, 5)
            rows["Golub's vote"].append(one_study(people, seed))
            first = SelectKBest(f_classif, k=GENES_PICKED).fit(x, y).get_support(indices=True)
            new_x, new_y = strangers(seed, people, first)
            for name, kind in kinds.items():
                peek, honest = np.empty(len(y), int), np.empty(len(y), int)
                for part in range(5):
                    hidden = group == part
                    peek[hidden] = make_pipeline(StandardScaler(), kind()).fit(x[~hidden][:, first], y[~hidden]).predict(x[hidden][:, first])
                    # The whole pipeline is fitted without the hidden patients, and picking the genes is part of it
                    honest[hidden] = make_pipeline(StandardScaler(), SelectKBest(f_classif, k=GENES_PICKED), kind()).fit(x[~hidden], y[~hidden]).predict(x[hidden])
                truth = make_pipeline(StandardScaler(), kind()).fit(x[:, first], y).predict(new_x)
                rows[name].append({"peek": right(peek, y), "honest": right(honest, y), "truth": right(truth, new_y), "found": int((first < people.markers).sum())})
        found[world] = {name: average(row) for name, row in rows.items()}
        for name, row in found[world].items():
            tell(f"{world}, {name}: {row}")
    return found
