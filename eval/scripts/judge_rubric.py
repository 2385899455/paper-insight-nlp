#!/usr/bin/env python3
"""Build and validate the shared judge rubric from eval/rubrics/."""

import argparse
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
RUBRICS = ROOT / "eval/rubrics"
PROTOCOL = RUBRICS / "protocol.md"
SOURCE_META = ROOT / "eval/configs/source.json"
DIMENSIONS = (
    ("fact", "事实提取（A）"),
    ("location", "证据定位（A）"),
    ("interpretation", "实验解释（B）"),
)
HEADER = "分数  " + "｜".join(label for _, label in DIMENSIONS)


def dimension_scale(name: str) -> list[str]:
    path = RUBRICS / f"{name}.md"
    rows = re.findall(r"^\| (\d+) \| ([^|\n]+) \|$", path.read_text(encoding="utf-8"), re.M)
    if [score for score, _ in rows] != [str(n) for n in range(10, -1, -1)]:
        raise ValueError(f"{path.name} must contain one rubric row for each score from 10 to 0")
    return [criterion for _, criterion in rows]


def render_protocol(protocol: str) -> str:
    columns = [dimension_scale(name) for name, _ in DIMENSIONS]
    lines = [HEADER]
    for score, criteria in zip(range(10, -1, -1), zip(*columns)):
        lines.append(f"{score:2d}　" + "｜".join(criteria))
    start = protocol.index(HEADER)
    end = protocol.index("\n\n", start)
    return protocol[:start] + "\n".join(lines) + protocol[end:]


def load_rubric() -> str:
    protocol = render_protocol(PROTOCOL.read_text(encoding="utf-8"))
    scoring = protocol.index("逐项评分采用满分")
    notes = protocol.index("按每列独立选档", scoring)
    sheets = [(RUBRICS / f"{name}.md").read_text(encoding="utf-8").strip() for name, _ in DIMENSIONS]
    return "\n\n".join([
        "按本次请求指定的维度独立给分。文献和示例解释评分方法，当前论文的事实依据来自随附材料。",
        protocol[scoring:protocol.index(HEADER, scoring)].strip(),
        *sheets,
        protocol[notes:].strip(),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify rubric table sync and frozen SHA-256")
    mode.add_argument("--sync", action="store_true", help="Sync the combined table inside eval/rubrics/protocol.md")
    args = parser.parse_args()

    if args.check or args.sync:
        current = PROTOCOL.read_text(encoding="utf-8")
        rendered = render_protocol(current)
        if rendered != current:
            if args.check:
                parser.exit(1, "Rubric table differs. Run judge_rubric.py --sync to update it.\n")
            PROTOCOL.write_text(rendered, encoding="utf-8")
        actual_sha = hashlib.sha256(load_rubric().encode("utf-8")).hexdigest()
        if args.check and SOURCE_META.is_file():
            expected_sha = json.loads(SOURCE_META.read_text(encoding="utf-8")).get("rubric_sha256")
            if expected_sha and actual_sha != expected_sha:
                parser.exit(1, f"Rubric SHA-256 mismatch: {actual_sha} != {expected_sha}\n")
        print(f"Rubric OK (SHA-256: {actual_sha})")
    else:
        print(load_rubric())


if __name__ == "__main__":
    main()
