"""pytest. Needs NumPy only. The tests with other models are skipped without scikit-learn."""

import json
from pathlib import Path

import numpy as np
import pytest

from leukemia import studies
from leukemia.__main__ import main
from leukemia.chance import normal, uniform
from leukemia.golub import prepare, read_chip, study
from leukemia.patients import coin_flips, planted
from leukemia.vote import cross_validate, folds, learn
from tests.made_up_files import write

RESULTS = json.loads((Path(__file__).resolve().parent.parent / "web" / "results.json").read_text(encoding="utf-8"))


def test_random_numbers_look_random():
    z = normal(5, 400_000)
    assert abs(z.mean()) < 0.01
    assert abs(z.std() - 1) < 0.01
    assert abs(np.corrcoef(z[:-1], z[1:])[0, 1]) < 0.01
    assert abs((uniform(9, 100_000) < 0.5).mean() - 0.5) < 0.01


# The mistake, and the cure -------------------------------------------------------------------

def test_coins_fool_the_early_way_and_not_the_honest_one():
    rows = [studies.one_study(coin_flips(seed), seed) for seed in range(700, 760)]
    peek, honest = np.mean([r["peek"] for r in rows]), np.mean([r["honest"] for r in rows])
    assert peek > 0.97
    assert 0.44 < honest < 0.58


def test_hidden_patients_never_touch_the_genes():
    """Changing a hidden patient must not change which genes are picked, or how they weigh."""
    people = coin_flips(3)
    group = folds(people.y, 5)
    before = learn(people.x[group != 2], people.y[group != 2])
    changed = people.x.copy()
    changed[group == 2] = 1000
    after = learn(changed[group != 2], people.y[group != 2])
    assert (before.genes == after.genes).all()
    # And the prediction for everybody in the other groups does change, because group 2 helped to train it
    assert (cross_validate(people.x, people.y) != cross_validate(changed, people.y)).any()


def test_groups_are_fair():
    y = coin_flips(8).y
    for part in range(5):
        for kind in (0, 1):
            assert abs(((folds(y, 5) == part) & (y == kind)).sum() - (y == kind).sum() / 5) < 1


def test_real_differences_are_found():
    people = planted(4, strength=1.5)
    model = learn(people.x, people.y)
    assert (model.genes < people.markers).sum() >= 24
    assert (cross_validate(people.x, people.y) == people.y).mean() > 0.9


def test_half_of_the_genes_speak_for_each_kind():
    weight = learn(*(lambda p: (p.x, p.y))(planted(4, 1.0))).weight
    assert (weight > 0).sum() == (weight < 0).sum() == 15


def test_other_models_make_the_same_mistake():
    pytest.importorskip("sklearn")
    found = studies.classifiers(times=3, tell=lambda _: None)
    for row in found["coins"].values():
        assert row["peek"] > 0.85 > row["honest"] + 0.1


# The numbers on the page ------------------------------------------------------------------------

def test_the_page_shows_what_the_code_gives():
    for seed in (1, 77, 200):
        row = studies.one_study(coin_flips(seed), seed)
        assert RESULTS["coins"]["peek"][seed - 1] == pytest.approx(row["peek"], abs=1e-4)
        assert RESULTS["coins"]["honest"][seed - 1] == pytest.approx(row["honest"], abs=1e-4)
    assert [int(n) for n in RESULTS["curves"]] == list(studies.SIZES)
    for rows in RESULTS["curves"].values():
        for row in rows:
            assert row["honest"] < row["truth"] + 0.03  # the honest way promises too little rather than too much


# The files of 1999 --------------------------------------------------------------------------------

def test_files_in_the_form_of_1999(tmp_path):
    write(tmp_path)
    people, numbers, names, values = read_chip(tmp_path / "data_set_ALL_AML_independent.csv")
    assert people[:7] == ["39", "40", "42", "47", "48", "49", "41"]
    assert (numbers[0], names[0], names[1]) == ("X10000_at", '"Odd" gene 0', "GENE 1, made up")
    assert values.shape == (34, 150)
    found = study(tmp_path)
    assert (found["patients"], found["new_patients"]["patients"], found["genes"]) == (38, 34, 150)
    assert found["new_patients"]["right"] >= 26
    assert len(found["chosen"]) == 50


def test_new_patients_dont_decide_which_genes_are_kept():
    train, test = np.abs(normal(1, 380)).reshape(38, 10) * 1000, np.abs(normal(2, 340)).reshape(34, 10) * 1000
    assert (prepare(train, test)[2] == prepare(train, test * 1e6)[2]).all()


def test_command_line(tmp_path, capsys):
    assert main(["coins", "--times", "2"]) == 0
    assert "on average" in capsys.readouterr().out
    write(tmp_path)
    assert main(["golub", str(tmp_path), "--out", str(tmp_path / "out.json")]) == 0
    assert "34 new patients" in capsys.readouterr().out
    assert json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))["patients"] == 38


def test_problems_are_explained(tmp_path, capsys):
    assert main(["golub", str(tmp_path)]) == 1
    assert "no actual.csv" in capsys.readouterr().err
    write(tmp_path)
    (tmp_path / "data_set_ALL_AML_train.csv").write_text("a,b\n1,2\n")
    assert main(["golub", str(tmp_path)]) == 1
    assert "doesn't look like the file from 1999" in capsys.readouterr().err


def test_the_readme_quotes_the_measured_numbers():
    """Both README tables have to come from web/results.json.

    Every figure here is an average over simulated studies, so re-running them
    moves the numbers slightly. Without this, the README would keep the old
    ones and nobody would notice.
    """
    import json
    from pathlib import Path
    from statistics import mean

    root = Path(__file__).resolve().parent.parent
    report = json.loads((root / "web" / "results.json").read_text(encoding="utf-8"))
    readme = (root / "README.md").read_text(encoding="utf-8")

    coins = report["coins"]
    rounds = len(coins["peek"])
    assert f"over {rounds} rounds" in readme, f"the README does not say {rounds} rounds"
    assert f"| Genes picked first, from everybody | {mean(coins['peek']) * 100:.1f}% |" in readme
    assert f"| Genes picked again inside each part of the test | {mean(coins['honest']) * 100:.0f}% |" in readme

    for name, s in report["classifiers"]["planted"].items():
        row = f"| {name} | {s['peek'] * 100:.0f}% | {s['honest'] * 100:.0f}% | {s['truth'] * 100:.0f}% |"
        assert row in readme, f"the README no longer matches the report:\n  expected {row}"
