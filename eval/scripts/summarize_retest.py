#!/usr/bin/env python3
"""Verify published exploratory retest pass rates, means, and paired 95% paper-bootstrap CIs."""

import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path
import random
from statistics import mean


ROOT = Path(__file__).resolve().parents[2]
CONDITIONS = ("no_skill", "v1", "final")


def boot(deltas: list[float], seed: int = 5051, n_draws: int = 10000) -> list[float]:
    rng = random.Random(seed)
    draws = sorted(mean(rng.choices(deltas, k=len(deltas))) for _ in range(n_draws))
    return [draws[250], draws[9749]]


def verify_existing(runs_csv: Path, summary_json: Path) -> None:
    by_key = {}
    with runs_csv.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["paper_id"], row["condition"], int(row["repeat"]))
            by_key[key] = (Fraction(row["overall"]), row["pass"] == "True")

    papers = sorted({p for p, _, _ in by_key})
    repeats = sorted({r for _, _, r in by_key})
    summary = json.loads(summary_json.read_text(encoding="utf-8"))

    print("=== Condition Summary (Verified from results/retest/runs.csv) ===")
    for cond in CONDITIONS:
        vals = [by_key[p, cond, r] for p in papers for r in repeats]
        passed = sum(ok for _, ok in vals)
        m = mean(float(s) for s, _ in vals)
        ref = summary["conditions"][cond]
        assert passed == ref["passed"], f"{cond} pass mismatch: {passed} != {ref['passed']}"
        assert abs(m - ref["mean"]) < 1e-9, f"{cond} mean mismatch: {m} != {ref['mean']}"
        print(f"  {cond:10s}: {passed:2d}/{len(vals)} ({passed/len(vals)*100:5.1f}%) | mean = {m:.3f}/10")

    print("\n=== Paired Paper-Level Contrasts (95% Bootstrap CI, seed=5051) ===")
    for comp in summary["comparisons"]:
        base, other = comp["base"], comp["condition"]
        score_deltas = [
            float(mean(by_key[p, other, r][0] - by_key[p, base, r][0] for r in repeats)) for p in papers
        ]
        pass_deltas = [
            float(mean(int(by_key[p, other, r][1]) - int(by_key[p, base, r][1]) for r in repeats)) for p in papers
        ]
        sd, sci = mean(score_deltas), boot(score_deltas)
        pd, pci = mean(pass_deltas), boot(pass_deltas)
        assert abs(sd - comp["score_delta"]) < 1e-9
        assert all(abs(a - b) < 1e-9 for a, b in zip(sci, comp["score_delta_ci95"]))
        assert abs(pd - comp["pass_rate_delta"]) < 1e-9
        assert all(abs(a - b) < 1e-9 for a, b in zip(pci, comp["pass_rate_delta_ci95"]))
        print(
            f"  {other:5s} vs {base:8s}: mean {sd:+.3f} (95% CI {sci[0]:+.3f} to {sci[1]:+.3f}) | "
            f"pass {pd*100:+.1f} pp (95% CI {pci[0]*100:+.1f} to {pci[1]*100:+.1f} pp)"
        )
    print("\nAll retest totals, means, and 95% CIs match results/retest/summary.json exactly.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=ROOT / "results/retest/runs.csv")
    parser.add_argument("--summary", type=Path, default=ROOT / "results/retest/summary.json")
    parser.add_argument("--verify-existing", action="store_true", help="Recompute and assert exact match")
    args = parser.parse_args()
    verify_existing(args.runs, args.summary)


if __name__ == "__main__":
    main()
