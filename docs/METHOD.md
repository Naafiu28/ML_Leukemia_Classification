# Method

## The patients

They are made up, so the truth about them is known. Every gene is a number from a bell curve. In `coin_flips` the diagnosis is a coin flip and no gene means anything. In `planted` there are as many patients with ALL as with AML, and the first 40 of 7,129 genes differ between them: 20 are higher in one, 20 in the other.

The sizes come from the study of 1999: 7,129 genes on the chip, and 38 patients to learn from.

## The model

Golub's weighted vote. For each gene, with the means and standard deviations of both groups:

    weight = (mean in AML - mean in ALL) / (deviation in AML + deviation in ALL)
    middle = (mean in AML + mean in ALL) / 2

The model keeps the 15 genes with the highest weight and the 15 with the lowest. For a new patient each of them votes with `weight × (value - middle)`, and the sign of the sum decides. The size of the sum, divided by the sum of the sizes, says how clear the vote was. Below 0.3 Golub gave no answer.

## Two ways of testing

Both hide one fifth of the patients at a time and predict them from the rest.

- **Picked first:** the 30 genes are chosen once, from all patients. Weights and middles are then learned without the hidden ones.
- **Picked inside:** the genes are chosen again for each fifth, without the hidden patients.

The second one is the honest one. In scikit-learn it means that the selection is a step of the `Pipeline` that is cross-validated, and not something done before.

## What came out

200 studies for each cell, as: claimed when picked first / claimed when picked inside / true for 1,000 new patients.

| Patients | no difference | 0.25 SD | 0.5 SD | 0.75 SD | 1 SD | 1.25 SD | 1.5 SD |
| ---: | --- | --- | --- | --- | --- | --- | --- |
| 20 | 100 / 49 / 50 | 100 / 49 / 50 | 100 / 50 / 52 | 100 / 54 / 58 | 100 / 64 / 73 | 100 / 81 / 90 | 100 / 95 / 99 |
| 38 | 99 / 51 / 50 | 99 / 52 / 51 | 100 / 55 / 56 | 100 / 67 / 73 | 100 / 88 / 94 | 100 / 99 / 100 | 100 / 100 / 100 |
| 72 | 97 / 50 / 50 | 97 / 51 / 51 | 98 / 60 / 64 | 99 / 85 / 90 | 100 / 99 / 99 | 100 / 100 / 100 | 100 / 100 / 100 |
| 150 | 90 / 50 / 50 | 91 / 53 / 53 | 94 / 75 / 80 | 99 / 97 / 98 | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| 300 | 82 / 50 / 50 | 83 / 57 / 58 | 93 / 88 / 90 | 98 / 98 / 98 | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |

With 20 patients the early way claims 100% whatever the truth is. More patients make the mistake smaller, but with 300 it still claims 82% for coins. The honest way promises a little less than the model can do, because it learns from four fifths of the patients.

## What changed since version 1

- Version 1 had 24 strong markers among 500 genes. Three models scored 100% on them, which says that the simulation was easy.
- It said that the pipeline was free of leaks, but nothing showed what a leak would do. Now that is the point.
- The reader for the real files was never tested. It now has tests with files in the same form, commas in names and patients out of order included.
- The page was a picture of two charts. Now it runs the model.

## Limits

Real genes are not independent. They move in groups, a few patients are unlike the others, and two laboratories never measure quite the same. All of that makes real studies harder than these. The mistake stays the same.
