"""python -m leukemia coins | golub FOLDER | studies"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from leukemia import studies
from leukemia.golub import study
from leukemia.patients import coin_flips

RESULTS = Path(__file__).resolve().parent.parent / "web" / "results.json"


def coins(options: argparse.Namespace) -> None:
    print("38 patients, 7,129 random genes, and a coin flip for every diagnosis.\n")
    print("  coins    genes picked first    genes picked inside the test")
    rows = []
    for seed in range(options.seed, options.seed + options.times):
        row = studies.one_study(coin_flips(seed), seed)
        rows.append(row)
        print(f"  {seed:>5}    {row['peek']:>18.0%}    {row['honest']:>28.0%}")
    mean = studies.average(rows)
    print(f"\n  on average {mean['peek']:>14.0%}    {mean['honest']:>28.0%}\n\nNobody can predict a coin. Only the second way of testing notices.")


def golub(options: argparse.Namespace) -> None:
    found = study(options.folder)
    cv, new = found["cross_validation"], found["new_patients"]
    print(f"{found['patients']} patients to learn from, {found['genes']:,} genes, {found['genes_kept']:,} of them vary enough to be useful.\n")
    print(f"Hiding a fifth of them at a time:  {cv['genes_picked_inside']} of {found['patients']} right when the genes are picked inside the test"
          f" ({cv['genes_picked_first']} when they are picked first)")
    print(f"{new['patients']} new patients:  {new['right']} right. It was sure about {new['sure']} of them, and right about {new['sure_and_right']} of those.\n")
    print("The genes with the most weight:")
    for gene in found["chosen"][:10]:
        print(f"  {gene['speaks_for']}  {gene['number']:<14} {gene['name'][:80]}")
    if options.out:
        options.out.write_text(json.dumps(found, indent=1, ensure_ascii=False), encoding="utf-8")


def many(_: argparse.Namespace) -> None:
    found = {"genes_picked": studies.GENES_PICKED, "coins": studies.coins(), "curves": studies.curves(), "classifiers": studies.classifiers()}
    RESULTS.write_text(json.dumps(found, separators=(",", ":")), encoding="utf-8")
    print(f"Saved in {RESULTS}")


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m leukemia", description="Tell two leukemias apart by their genes, and test it honestly.")
    jobs = parser.add_subparsers(required=True, metavar="coins | golub | studies")
    job = jobs.add_parser("coins", help="test coin flips in two ways")
    job.add_argument("--times", type=int, default=10)
    job.add_argument("--seed", type=int, default=1)
    job.set_defaults(do=coins)
    job = jobs.add_parser("golub", help="the real patients of 1999, if you have the files")
    job.add_argument("folder", type=Path)
    job.add_argument("--out", type=Path, help="save everything as JSON")
    job.set_defaults(do=golub)
    job = jobs.add_parser("studies", help="hundreds of simulated studies, for the page (needs scikit-learn, about 10 minutes)")
    job.set_defaults(do=many)
    options = parser.parse_args(arguments)
    try:
        options.do(options)
    except (OSError, ValueError, KeyError) as problem:
        print(f"That didn't work: {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
