#!/usr/bin/env python3
"""Check the six question scores for one complete 20-paper development round."""

import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = tuple(f"Q{i}" for i in range(1, 7))
DEV_IDS = {f"D{i:02d}" for i in range(1, 21)}


def score(value) -> Fraction:
    try:
        number = Fraction(str(value))
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"Expected a score from 0 to 10, got {value!r}") from exc
    if not 0 <= number <= 10:
        raise ValueError(f"Score outside [0, 10]: {value!r}")
    return number


def check(scores_path: Path, config_path: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"), parse_float=str)
    mean_floor = score(config["mean_floor"])
    question_floor = score(config["question_floor"])
    totals = dict.fromkeys(QUESTIONS, Fraction(0))
    seen = set()
    with scores_path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source, strict=True)
        if rows.fieldnames != ["paper_id", *QUESTIONS]:
            raise ValueError("Expected CSV header: paper_id,Q1,Q2,Q3,Q4,Q5,Q6")
        for row in rows:
            paper = row["paper_id"]
            if paper not in DEV_IDS or paper in seen:
                raise ValueError(f"Unexpected or repeated development paper: {paper!r}")
            if None in row:
                raise ValueError(f"Extra CSV field for {paper}")
            seen.add(paper)
            for question in QUESTIONS:
                try:
                    totals[question] += score(row[question])
                except ValueError as exc:
                    raise ValueError(f"{paper} {question}: {exc}") from exc
    if seen != DEV_IDS:
        raise ValueError(f"Missing development papers: {', '.join(sorted(DEV_IDS - seen))}")
    means = {q: totals[q] / len(seen) for q in QUESTIONS}
    overall = sum(means.values()) / len(QUESTIONS)
    lowest = min(QUESTIONS, key=means.get)
    passed = overall >= mean_floor and means[lowest] >= question_floor
    return {
        "decision": "freeze" if passed else "revise",
        "target_question": None if passed else lowest,
        "below_question_floor": [q for q in QUESTIONS if means[q] < question_floor],
        "question_means": {q: float(means[q]) for q in QUESTIONS},
        "mean": float(overall),
        "exact_question_means": {q: str(means[q]) for q in QUESTIONS},
        "exact_mean": str(overall),
        "mean_floor": float(mean_floor),
        "question_floor": float(question_floor),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path, help="CSV with one row per development paper")
    parser.add_argument("--config", type=Path, default=ROOT / "eval/configs/thresholds.json")
    args = parser.parse_args()
    try:
        result = check(args.scores, args.config)
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as exc:
        parser.exit(2, f"Invalid development input: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
