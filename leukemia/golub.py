"""The real patients of 1999, if you have the files: python -m leukemia golub FOLDER

T. R. Golub and others measured 7,129 genes of 72 people with acute leukemia (Science 286,
pages 531 to 537). The files are not part of this project. This reads them in the form they
have on Kaggle (crawford/gene-expression), three CSV files in one folder:

    data_set_ALL_AML_train.csv          patients 1 to 38
    data_set_ALL_AML_independent.csv    patients 39 to 72
    actual.csv                          patient, cancer (ALL or AML)
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from leukemia.vote import Vote, cross_validate, learn

TRAIN, TEST, LABELS = "data_set_ALL_AML_train.csv", "data_set_ALL_AML_independent.csv", "actual.csv"
GENES_PICKED = 50  # like in the paper
SURE = 0.3         # Golub gave no answer when the votes were closer than this


def read_labels(path: Path) -> dict[str, int]:
    with open(path, encoding="utf-8-sig", newline="") as file:
        return {row["patient"].strip(): int(row["cancer"].strip().upper() == "AML") for row in csv.DictReader(file)}


def read_chip(path: Path) -> tuple[list[str], list[str], list[str], np.ndarray]:
    """Patients, gene numbers, gene names, and the values with one row for each patient."""
    with open(path, encoding="utf-8-sig", newline="") as file:
        names, *rows = csv.reader(file)
    # Every patient has two columns: the value, and a "call" that says if the gene was seen at all
    columns = [i for i, name in enumerate(names) if name.strip().isdigit()]
    if not columns or "Gene Accession Number" not in names:
        raise ValueError(f"{path.name} doesn't look like the file from 1999: it needs the column “Gene Accession Number” and one numbered column for each patient")
    number, name = names.index("Gene Accession Number"), names.index("Gene Description") if "Gene Description" in names else names.index("Gene Accession Number")
    rows = [row for row in rows if len(row) > max(columns)]
    return ([names[i].strip() for i in columns], [row[number].strip() for row in rows], [row[name].strip() for row in rows],
            np.array([[float(row[i]) for row in rows] for i in columns]))


def prepare(train: np.ndarray, test: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The usual preparation: cap the values, keep genes that vary, take the logarithm.

    Which genes vary is decided from the first 38 patients alone. Gives back both groups and
    the genes that were kept.
    """
    train, test = np.clip(train, 100, 16000), np.clip(test, 100, 16000)
    low, high = train.min(0), train.max(0)
    keep = np.flatnonzero((high / low > 5) & (high - low > 500))
    return np.log10(train[:, keep]), np.log10(test[:, keep]), keep


def study(folder: Path) -> dict:
    missing = [name for name in (TRAIN, TEST, LABELS) if not (folder / name).is_file()]
    if missing:
        raise ValueError(f"{folder} has no {' and no '.join(missing)}")
    labels = read_labels(folder / LABELS)
    people, numbers, names, train = read_chip(folder / TRAIN)
    strangers, other_numbers, _, test = read_chip(folder / TEST)
    if numbers != other_numbers:
        raise ValueError("The two files don't have the same genes in the same order")
    y, new_y = np.array([labels[p] for p in people]), np.array([labels[p] for p in strangers])
    x, new_x, kept = prepare(train, test)
    model = learn(x, y, GENES_PICKED)
    margin = model.margin(new_x)
    return {"patients": len(y), "genes": len(numbers), "genes_kept": len(kept),
            "cross_validation": {"genes_picked_first": right(cross_validate(x, y, GENES_PICKED, peek=True), y), "genes_picked_inside": right(cross_validate(x, y, GENES_PICKED), y)},
            "new_patients": {"patients": len(new_y), "right": int(((margin > 0) == new_y).sum()), "sure": int((abs(margin) >= SURE).sum()),
                             "sure_and_right": int((((margin > 0) == new_y) & (abs(margin) >= SURE)).sum())},
            "people": [{"patient": p, "is": int(t), "margin": round(float(m), 4)} for p, t, m in zip(strangers, new_y, margin, strict=True)],
            "chosen": [{"number": numbers[kept[g]], "name": names[kept[g]], "speaks_for": "AML" if w > 0 else "ALL", "weight": round(float(w), 4)} for g, w in strongest(model)]}


def right(guess: np.ndarray, y: np.ndarray) -> int:
    return int((guess == y).sum())


def strongest(model: Vote) -> list[tuple[int, float]]:
    order = np.argsort(-np.abs(model.weight), kind="stable")
    return [(int(model.genes[i]), float(model.weight[i])) for i in order]
