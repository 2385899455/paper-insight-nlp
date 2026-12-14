#!/usr/bin/env python3
"""Apply the revised freeze rule (means + >=14/20 whole-paper passes) to a development round."""

import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path

from check_thresholds import DEV_IDS, QUESTIONS, ROOT, check, score


def failed_questions(record: dict, csv_row: dict) -> set[str]:
    questions = record["questions"]
    if set(questions) != set(QUESTIONS):
        raise ValueError("Expected six scored questions")
    failed = set()
    for question, result in questions.items():
        dimensions = result["dimensions"]
        if not dimensions or set(dimensions) - {"fact", "location", "interpretation"}:
            raise ValueError(f"Invalid applicable dimensions for {question}")
        values = [score(value) for value in dimensions.values()]
        mean_val = sum(values) / len(values)
        if mean_val != score(result["score"]) or mean_val != score(csv_row[question]):
            raise ValueError(f"{question} disagrees with its dimension means or scores.csv")
        if min(values) < 8:
            failed.add(question)
    hits = record["critical_hits"]
    if not isinstance(hits, list):
        raise ValueError("Expected a list of critical item IDs")
    for item in hits:
        question, separator, suffix = str(item).partition(".")
        if question not in QUESTIONS or not separator or not suffix:
            raise ValueError(f"Invalid critical item ID: {item!r}")
        failed.add(question)
    passed = not failed
    if record["whole_task_pass"] is not passed:
        raise ValueError("Recorded pass flag disagrees with the rubric")
    return failed


def evaluate(round_dir: Path, config_path: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    minimum = config["min_passed_papers"]
    if type(minimum) is not int or not 1 <= minimum <= len(DEV_IDS):
        raise ValueError("min_passed_papers must be an integer from 1 to 20")
    csv_path = round_dir / "scores.csv"
    result = check(csv_path, config_path)
    failed_counts = dict.fromkeys(QUESTIONS, 0)
    sole_counts = dict.fromkeys(QUESTIONS, 0)
    passed = 0
    with csv_path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            paper = row["paper_id"]
            path = round_dir / "dev" / paper / "run-01" / "scores.json"
            try:
                failed = failed_questions(json.loads(path.read_text(encoding="utf-8")), row)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise ValueError(f"{path}: {exc}") from exc
            if not failed:
                passed += 1
            for question in failed:
                failed_counts[question] += 1
            if len(failed) == 1:
                sole_counts[next(iter(failed))] += 1

    if result["decision"] == "freeze" and passed < minimum:
        result["decision"] = "revise"
        result["target_question"] = min(
            QUESTIONS,
            key=lambda q: (-sole_counts[q], -failed_counts[q], Fraction(result["exact_question_means"][q]), q),
        )
    result.update(
        passed_papers=passed,
        total_papers=len(DEV_IDS),
        min_passed_papers=minimum,
        failed_papers_by_question=failed_counts,
        sole_blocker_papers=sole_counts,
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round_dir", type=Path, help="Directory containing scores.csv and dev/")
    parser.add_argument("--config", type=Path, default=ROOT / "eval/configs/supplemental_thresholds.json")
    args = parser.parse_args()
    try:
        result = evaluate(args.round_dir, args.config)
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as exc:
        parser.exit(2, f"Invalid development input: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
