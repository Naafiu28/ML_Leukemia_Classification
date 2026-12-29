<p align="center">
  <img src="assets/images/hero-banner.png" alt="ML Leukemia Classification" width="100%" />
</p>

<p align="center">
  <img src="assets/badges/python.svg" alt="Python 3.10+" />
  <img src="assets/badges/sklearn.svg" alt="scikit-learn" />
  <img src="assets/badges/tests.svg" alt="pytest 2 passed" />
  <img src="assets/badges/license.svg" alt="MIT License" />
</p>

<p align="center">
  <a href="https://naafiu28.github.io/ML_Leukemia_Classification/"><strong>Live Report (GitHub Pages) ↗</strong></a>
</p>

## Overview

**`ML_Leukemia_Classification`** is a clean, **leak-free bioinformatics ML pipeline** for **ALL (Acute Lymphoblastic Leukemia) vs AML (Acute Myeloid Leukemia)** gene-expression classification — inspired by the workflow of [malifdev/machine-learning-leukemia-project](https://github.com/malifdev/machine-learning-leukemia-project) and refactored so all scaling and feature selection (`SelectKBest` ANOVA-F) happen strictly **inside** `scikit-learn` `Pipeline` objects.

> **Dataset Notice:** Default runs use a clearly labeled **synthetic Golub-shaped benchmark** (38 train / 34 test / 500 genes) with biological marker directions shared across splits. Real Golub ALL/AML CSVs can be loaded directly with `src.data_loader.load_golub_csv()`.

<p align="center">
  <img src="results/model_comparison.png" width="48%" alt="Model comparison" />
  <img src="results/top_genes.png" width="48%" alt="Top 15 selected marker genes" />
</p>

## Quick Start

```bash
pip install -r requirements.txt
python -m src.train_evaluate
python -m pytest tests -v
```

## License

MIT License — see [LICENSE](LICENSE). Inspired by [malifdev/machine-learning-leukemia-project](https://github.com/malifdev/machine-learning-leukemia-project).
