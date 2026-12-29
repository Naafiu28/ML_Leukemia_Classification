"""Synthetic benchmark microarray generator & optional Golub CSV loader.

NOTE: Default runs generate a clearly labeled synthetic ALL-vs-AML gene-expression
benchmark (inspired by the 72-patient Golub microarray structure) so the pipeline
reproduces cleanly without external dataset downloads. Real Golub CSVs can also
be supplied via `load_golub_csv()`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def generate_benchmark_gene_expression(
    n_train: int = 38,
    n_test: int = 34,
    n_genes: int = 500,
    n_informative: int = 24,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Generate realistic noisy microarray expression matrices for ALL (0) vs AML (1)."""
    rng = np.random.default_rng(seed)
    gene_names = [f"GENE_{i:04d}" for i in range(n_genes)]

    # Draw biological marker effect sizes & directions ONCE and share across train & test
    signal_strength = rng.uniform(0.75, 1.35, size=n_informative)
    signs = rng.choice([-1.0, 1.0], size=n_informative)

    def make_split(n_samples: int, aml_ratio: float, prefix: str):
        n_aml = int(round(n_samples * aml_ratio))
        n_all = n_samples - n_aml
        y = np.array([0] * n_all + [1] * n_aml, dtype=int)
        rng.shuffle(y)

        X = rng.normal(loc=0.0, scale=1.0, size=(n_samples, n_genes))
        for j in range(n_informative):
            X[:, j] += (2 * y - 1) * signal_strength[j] * signs[j]

        # Batch/measurement noise
        X += rng.normal(loc=0.0, scale=0.35, size=(n_samples, n_genes))
        index = [f"{prefix}_{i:02d}" for i in range(n_samples)]
        return pd.DataFrame(X, index=index, columns=gene_names), pd.Series(y, index=index, name="label")

    X_train, y_train = make_split(n_train, aml_ratio=0.30, prefix="TRAIN")
    X_test, y_test = make_split(n_test, aml_ratio=0.41, prefix="TEST")
    return X_train, y_train, X_test, y_test


def load_golub_csv(
    train_csv: Path | str,
    test_csv: Path | str,
    labels_csv: Path | str,
) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Load real Golub ALL/AML CSV files formatted as genes x patients."""
    labels_df = pd.read_csv(labels_csv)
    label_map = {str(r["patient"]): (1 if str(r["cancer"]).upper() == "AML" else 0) for _, r in labels_df.iterrows()}

    def parse_matrix(path: Path | str) -> tuple[pd.DataFrame, pd.Series]:
        raw = pd.read_csv(path)
        meta_cols = {"Gene Description", "Gene Accession Number"}
        sample_cols = [c for c in raw.columns if c not in meta_cols and not c.startswith("call")]
        genes = raw["Gene Accession Number"].astype(str).tolist()
        mat = raw[sample_cols].T
        mat.columns = genes
        mat.index = [str(c) for c in sample_cols]
        y = pd.Series([label_map[p] for p in mat.index], index=mat.index, name="label")
        return mat.astype(float), y

    X_train, y_train = parse_matrix(train_csv)
    X_test, y_test = parse_matrix(test_csv)
    return X_train, y_train, X_test, y_test
