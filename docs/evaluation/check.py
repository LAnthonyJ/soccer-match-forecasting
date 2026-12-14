"""Recompute three-way accuracy and negative log likelihood without a network."""
import csv
from math import isclose, log
from pathlib import Path


def report(cohort, arm, n, expected, loss):
    file = Path(__file__).with_name(cohort + ".tsv")
    rows = list(csv.DictReader(file.open(encoding="utf8"), delimiter="\t"))
    assert len(rows) == len({r["row"] for r in rows}) == n
    correct, total = 0, 0.0
    for row in rows:
        probs = {k: float(row[arm + "_" + k]) for k in ("home", "draw", "away")}
        assert all(0 <= v <= 1 for v in probs.values())
        assert isclose(sum(probs.values()), 1, abs_tol=1e-6)
        correct += max(probs, key=probs.get) == row["actual"]
        total -= log(probs[row["actual"]])
    print(f"{cohort} {arm}: {correct}/{n} ({correct/n:.2%}), log loss {total/n:.6f}")
    assert correct == expected and abs(total / n - loss) < 1e-6


report("national", "model", 4257, 2089, 1.065466)
report("market", "pure", 193, 99, 1.022930)
report("market", "market", 193, 103, .982315)
report("market", "fused", 193, 104, .997935)
