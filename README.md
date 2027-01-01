# Leukemia Classification

Two acute leukemias, ALL and AML, can be told apart by which genes are switched on. This project does that with the method of the study that first showed it, and it shows how easily such a model can fool you.

**[Open the live page](https://naafiu28.github.io/ML_Leukemia_Classification/)** and flip 38 coins. A model predicts them with 100% accuracy, until you test it properly.

![The same 38 made-up patients twice: with the genes picked from everybody the model gets 100% right, with the genes picked inside the test it gets 50%](docs/page.webp)

## The mistake

There are thousands of genes and only a few dozen patients, so a model first picks the genes that look most useful. If it picks them from all patients, and hides some of them only afterwards to test itself, the hidden patients have already helped to choose.

To see how much that matters, take 38 patients with 7,129 random genes and flip a coin for each diagnosis. There is nothing to learn:

| How the model is tested | Right, on average over 200 rounds |
| --- | ---: |
| Genes picked first, from everybody | 99.5% |
| Genes picked again inside each part of the test | 52% |

If 40 genes really differ a little, by three quarters of a standard deviation, every model makes the same mistake. These are averages over 100 simulated studies:

| Model | Claims, genes picked first | Claims, genes picked inside | True for new patients |
| --- | ---: | ---: | ---: |
| Logistic regression | 100% | 64% | 70% |
| Linear SVM | 100% | 63% | 69% |
| Random forest | 97% | 62% | 69% |
| Golub's vote | 100% | 65% | 73% |

Ambroise and McLachlan [described this in 2002](https://doi.org/10.1073/pnas.102102699), and Simon and others [in 2003](https://doi.org/10.1093/jnci/95.1.14).

**All patients in this project are made up.** The first version also used simulated patients and reported 100% for every model. That number said how easy the simulation was, and nothing about leukemia. [docs/METHOD.md](docs/METHOD.md) has the details.

## Run it

```bash
git clone https://github.com/Naafiu28/ML_Leukemia_Classification
cd ML_Leukemia_Classification
pip install -r requirements.txt
python -m leukemia coins
```

### With the real patients

Golub and others measured 72 people with acute leukemia in 1999. Their files are not part of this project. If you have them in the form they have [on Kaggle](https://www.kaggle.com/datasets/crawford/gene-expression) (`data_set_ALL_AML_train.csv`, `data_set_ALL_AML_independent.csv` and `actual.csv`), put them in one folder:

```bash
python -m leukemia golub FOLDER
```

It learns from the first 38 patients, tests itself among them, and then meets the other 34. The live page can read the same three files. So far this has only been tried with [made-up files](web/example) in the same form.

## What is where

| | |
| --- | --- |
| [`leukemia/vote.py`](leukemia/vote.py) | Golub's weighted vote, and both ways of testing it |
| [`leukemia/studies.py`](leukemia/studies.py) | Hundreds of simulated studies, also with models from scikit-learn |
| [`leukemia/golub.py`](leukemia/golub.py) | Reads the files of 1999 |
| [`web/`](web) | The page. `js/engine.js` does the same arithmetic as the Python code |
| [`tests/`](tests) | Tests for all of it, and one that compares Python with the page |

`python -m leukemia studies` simulates everything again in about ten minutes and writes `web/results.json`, where all the numbers above come from. To run the tests: `pip install pytest scikit-learn`, then `pytest`.

## What it is not

It is not a diagnosis. Real leukemia is found by doctors with a microscope, markers on the cells, and tests of their chromosomes and genes.

## Credits

The vote comes from T. R. Golub and others, “Molecular Classification of Cancer: Class Discovery and Class Prediction by Gene Expression Monitoring”, Science 286, pages 531 to 537 (1999). The idea of repeating it comes from [malifdev/machine-learning-leukemia-project](https://github.com/malifdev/machine-learning-leukemia-project). The typeface is [Sofia Sans](https://github.com/lettersoup/Sofia-Sans), under the SIL Open Font License. [MIT licence](LICENSE).
