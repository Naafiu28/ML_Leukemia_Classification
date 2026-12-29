"""Tests verifying leak-free Leukemia gene-expression classification."""

from pathlib import Path

from src.data_loader import generate_benchmark_gene_expression
from src.train_evaluate import run_benchmark


def test_benchmark_shapes_and_balance() -> None:
    X_tr, y_tr, X_te, y_te = generate_benchmark_gene_expression(seed=42)
    assert X_tr.shape == (38, 500)
    assert X_te.shape == (34, 500)
    assert set(y_tr.unique()) == {0, 1}
    assert set(y_te.unique()) == {0, 1}


def test_leak_free_pipeline_produces_metrics_and_plots(tmp_path: Path) -> None:
    summary = run_benchmark(out_dir=tmp_path, k_genes=25, seed=42)
    assert summary["best_model"] in {"LogReg", "LinearSVM", "RandomForest"}
    assert (tmp_path / "benchmark_summary.json").exists()
    assert (tmp_path / "top_genes.csv").exists()
    assert (tmp_path / "model_comparison.png").exists()
    assert (tmp_path / "top_genes.png").exists()
    for metrics in summary["models"].values():
        assert 0.5 <= metrics["test_roc_auc"] <= 1.0
