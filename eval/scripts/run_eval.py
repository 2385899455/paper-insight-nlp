#!/usr/bin/env python3
"""Run paper-reading generation and optional dual blinded judging via OpenAI-compatible Responses API."""

import argparse
import csv
from fractions import Fraction
import json
import os
from pathlib import Path
import secrets

from api_client import DIMS, REF_FORMAT, ROOT, call, dump, j, read, sha, summarize, verify_grades, verify_ref
from judge_rubric import load_rubric


SKILL_FILES = ("SKILL.md", "references/domain-checklists.md", "references/reproducibility.md")
SKILL_DIRS = {
    "no_skill": None,
    "v1": ROOT / "baselines/v1/paper-insight",
    "final": ROOT / ".agents/skills/paper-insight",
}


def load_skill_text(condition: str) -> str:
    root = SKILL_DIRS[condition]
    if root is None:
        return ""
    return "\n\n".join(f"--- {rel} ---\n" + (root / rel).read_text(encoding="utf-8") for rel in SKILL_FILES)


def load_paper_prompt(split: str, paper_id: str) -> tuple[str, bytes]:
    prompt_base = (ROOT / "eval/prompts/fixed-user-request.zh.txt").read_text(encoding="utf-8")
    if split == "dev":
        csv_path, data_dir = ROOT / "data/sources.csv", ROOT / "data"
        focus_text = (ROOT / "eval/focus/dev" / f"{paper_id}.txt").read_text(encoding="utf-8")
        common = f"{prompt_base}\n\n{focus_text}"
    else:
        csv_path, data_dir = ROOT / "data/heldout/sources.csv", ROOT / "data/heldout"
        focus_map = read(ROOT / "eval/focus/heldout_focus.json")
        design, claim = focus_map[paper_id]
        common = f"{prompt_base}\n\n论文：{paper_id}\nQ4 指定设计：{design}。\nQ5–Q6 指定主张：{claim}。"

    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        row = next(r for r in csv.DictReader(f) if r["id"] == paper_id)
    pdf_path = data_dir / row["file"]
    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"Missing {pdf_path.relative_to(ROOT)}. Run `python3 eval/scripts/fetch_papers.py --split {split}` first."
        )
    paper = pdf_path.read_bytes()
    if sha(paper) != row["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {pdf_path}")
    return common, paper


def run_one(split: str, paper_id: str, condition: str, out_root: Path, *, model: str, effort: str, judge: bool) -> None:
    common, paper = load_paper_prompt(split, paper_id)
    skill = load_skill_text(condition)
    run_dir = out_root / condition / split / paper_id / "run-01"
    settings = {"model": model, "effort": effort}

    def text_ok(val):
        if not isinstance(val, str) or not val.strip():
            raise ValueError("Empty model answer")

    answer = call(run_dir / "generation", common, paper, skill, False, text_ok, **settings)
    ans_path = run_dir / "answer.zh.md"
    if not ans_path.exists():
        ans_path.write_text(answer + "\n", encoding="utf-8")
    print(f"[GEN]   {split}/{paper_id} ({condition}) -> {ans_path}")

    if not judge:
        return

    ref_dir = out_root / "references" / split / paper_id
    draft = call(
        ref_dir / "draft",
        common + "\n\nPrepare an independent reference key before any model answer.\n" + REF_FORMAT,
        paper,
        "",
        True,
        verify_ref,
        **settings,
    )
    ref = call(
        ref_dir / "verified",
        common
        + "\n\nIndependently check every proposed item against the attached original PDF, including actual table columns, losing/tied conditions and appendix settings. Correct errors, remove overspecified grading requirements and return the corrected final key in the same schema.\n"
        + REF_FORMAT
        + "\nDRAFT:\n"
        + j(draft),
        paper,
        "",
        True,
        verify_ref,
        **settings,
    )

    map_path = run_dir / "blind-map.json"
    if not map_path.exists():
        dump(map_path, {"anonymous_id": secrets.token_hex(10), "condition": condition, "paper": paper_id})
    anon = read(map_path)["anonymous_id"]
    rubric = load_rubric()

    grades = []
    for role, dims in (("judge-a", DIMS[:2]), ("judge-b", DIMS[2:])):
        prompt = (
            common
            + "\n\nScore the following anonymous answer, using only the PDF, predeclared key and scale. Only grade these dimensions: "
            + j(dims)
            + ". Check every locator in the actual PDF. Do not predict the condition. For every applicable item/dimension return exactly one "
            'entry in {"grades":[{"id":"Q1.a","dim":"fact","score":0,"reason":"...","source":"...",'
            '"critical_hit":false,"error_type":"none"}]}. reason must justify that dimension and deduction independently; source identifies the actual evidence. '
            "critical_hit may be true only for the exact predeclared critical error (not a mere omission unless specified). "
            "error_type is none, unsupported_assertion, over_refusal, omission, or other. Return JSON only.\n"
            + rubric
            + "\nKEY:\n"
            + j(ref)
            + "\nANONYMOUS ANSWER "
            + anon
            + ":\n"
            + answer
        )
        grades.append(call(run_dir / role, prompt, paper, "", True, lambda obj, d=dims: verify_grades(obj, ref, d), **settings))

    result = summarize(ref, *grades)
    if not (run_dir / "scores.json").exists():
        dump(run_dir / "scores.json", result)
    print(f"[SCORE] {split}/{paper_id} ({condition}) -> overall={float(Fraction(result['overall'])):.3f}, pass={result['whole_task_pass']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "heldout"), default="dev")
    parser.add_argument("--paper", required=True, help="Paper ID (e.g., D01..D20 or T01..T20)")
    parser.add_argument("--condition", choices=("no_skill", "v1", "final"), default="final")
    parser.add_argument("--out", type=Path, default=ROOT / "output/runs")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "gpt-6.2-sol"))
    parser.add_argument("--effort", default=os.environ.get("OPENAI_REASONING_EFFORT", "medium"))
    parser.add_argument("--judge", action="store_true", help="Also build reference key and run dual blinded judges")
    args = parser.parse_args()

    run_one(args.split, args.paper, args.condition, args.out, model=args.model, effort=args.effort, judge=args.judge)


if __name__ == "__main__":
    main()
