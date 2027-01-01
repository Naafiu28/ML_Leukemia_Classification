"""Files in the form of 1999, with made-up patients: python -m tests.made_up_files web/example

150 genes, 20 of them really different between the two leukemias. Everything that is odd about
the real files is in here too: the "call" columns, commas inside names, and new patients that
aren't in order.
"""

import csv
import sys
from pathlib import Path

import numpy as np

from leukemia.chance import normal, uniform


def write(folder: Path, genes: int = 150, seed: int = 1999) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    kind = np.array([0] * 27 + [1] * 11 + [int(u < 0.41) for u in uniform(seed, 34)])
    level = 2.6 + 0.5 * normal(seed + 1, genes)
    values = level + 0.35 * normal(seed + 2, 72 * genes).reshape(72, genes)
    for g in range(20):
        values[:, g] += (kind - 0.5) * (0.36 if g % 2 else -0.36)
    values = np.round(10 ** values - 60).astype(int)  # the real files have values below zero as well
    order = {"data_set_ALL_AML_train.csv": list(range(38)), "data_set_ALL_AML_independent.csv": [38, 39, 41, 46, 47, 48, 40, *range(42, 46), *range(49, 72)]}
    for name, patients in order.items():
        with open(folder / name, "w", encoding="utf-8", newline="") as file:
            out = csv.writer(file)
            out.writerow(["Gene Description", "Gene Accession Number", *(part for i, p in enumerate(patients) for part in (p + 1, f"call.{i}" if i else "call"))])
            for g in range(genes):
                name = f"GENE {g}, made up" if g % 3 else f'"Odd" gene {g}'
                out.writerow([name, f"X{10000 + g}_at", *(part for p in patients for part in (values[p, g], "P" if values[p, g] > 200 else "A"))])
    with open(folder / "actual.csv", "w", encoding="utf-8", newline="") as file:
        out = csv.writer(file)
        out.writerow(["patient", "cancer"])
        out.writerows([i + 1, "AML" if k else "ALL"] for i, k in enumerate(kind))


if __name__ == "__main__":
    write(Path(sys.argv[1]))
