"""Leak-free ANOVA-F gene selection + classifier benchmarking for ALL vs AML."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from src.data_loader import generate_benchmark_gene_expression


def build_pipelines(k_genes: int = 30, seed: int = 42) -> dict[str, Pipeline]:
    """Every transformer (Scaler + SelectKBest) lives INSIDE Pipeline -> zero leakage."""
    return {
        "LogReg": Pipeline([
            ("scaler", StandardScaler()),
            ("select", SelectKBest(f_classif, k=k_genes)),
            ("clf", LogisticRegression(max_iter=1000, random_state=seed)),
        ]),
        "LinearSVM": Pipeline([
            ("scaler", StandardScaler()),
            ("select", SelectKBest(f_classif, k=k_genes)),
            ("clf", LinearSVC(C=0.5, max_iter=3000, random_state=seed)),
        ]),
        "RandomForest": Pipeline([
            ("scaler", StandardScaler()),
            ("select", SelectKBest(f_classif, k=k_genes)),
            ("clf", RandomForestClassifier(n_estimators=200, random_state=seed)),
        ]),
    }


def run_benchmark(
    out_dir: Path | str = "results",
    k_genes: int = 30,
    seed: int = 42,
) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    X_train, y_train, X_test, y_test = generate_benchmark_gene_expression(seed=seed)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)

    results: dict[str, dict[str, Any]] = {}
    best_name = ""
    best_auc = -1.0
    best_pipe: Pipeline | None = None

    for name, pipe in build_pipelines(k_genes=k_genes, seed=seed).items():
        cv_f1 = float(np.mean(cross_val_score(pipe, X_train, y_train, cv=cv, scoring="f1")))
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        if hasattr(pipe, "predict_proba"):
            scores = pipe.predict_proba(X_test)[:, 1]
        else:
            scores = pipe.decision_function(X_test)

        auc = float(roc_auc_score(y_test, scores))
        cm = confusion_matrix(y_test, preds, labels=[0, 1]).tolist()
        results[name] = {
            "cv_f1_mean": round(cv_f1, 4),
            "test_accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "test_f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
            "test_roc_auc": round(auc, 4),
            "confusion_matrix": cm,
        }
        if auc > best_auc:
            best_auc = auc
            best_name = name
            best_pipe = pipe

    # Top selected marker genes from best pipeline's training fit
    assert best_pipe is not None
    selector: SelectKBest = best_pipe.named_steps["select"]
    mask = selector.get_support()
    selected_genes = X_train.columns[mask]
    f_scores = selector.scores_[mask]
    top_df = (
        pd.DataFrame({"gene": selected_genes, "f_score": f_scores})
        .sort_values("f_score", ascending=False)
        .head(15)
    )
    top_df.to_csv(out / "top_genes.csv", index=False)

    summary = {
        "data_source": "SYNTHETIC_GOLUB_BENCHMARK (supports real Golub CSV via load_golub_csv)",
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "n_genes_total": int(X_train.shape[1]),
        "k_selected": int(k_genes),
        "best_model": best_name,
        "models": results,
    }
    (out / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Save charts
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    names = list(results.keys())
    x = np.arange(len(names))
    ax.bar(x - 0.18, [results[n]["test_f1"] for n in names], width=0.35, label="Test F1", color="#0ea5e9")
    ax.bar(x + 0.18, [results[n]["test_roc_auc"] for n in names], width=0.35, label="Test ROC-AUC", color="#10b981")
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 1.12)
    ax.set_title("ALL vs AML Leukemia Classification (Leak-Free Pipeline)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "model_comparison.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.barh(top_df["gene"][::-1], top_df["f_score"][::-1], color="#6366f1")
    ax.set_xlabel("ANOVA F-score (training split only)")
    ax.set_title("Top 15 Selected Marker Genes (ALL vs AML)")
    fig.tight_layout()
    fig.savefig(out / "top_genes.png", dpi=150)
    plt.close(fig)

    return summary


if __name__ == "__main__":
    print(json.dumps(run_benchmark("results"), indent=2))
