Version 1 reported 100% for every model, on simulated patients that were easy to tell apart. Version 2 asks whether such a number means anything.

**[Open the live page](https://naafiu28.github.io/ML_Leukemia_Classification/)** and flip 38 coins. A model predicts them with 100% accuracy if its genes are picked before the test, and with 50% if they are picked inside it.

- Golub's weighted vote from 1999, next to logistic regression, a linear SVM and a random forest
- 200 simulated studies for each of 35 settings, with the true accuracy for new patients
- A tested reader for the original files, on the command line and in the page

`pip install -r requirements.txt`, then `python -m leukemia coins`. All patients in this project are made up.
