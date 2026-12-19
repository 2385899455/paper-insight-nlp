"""Reproduce item and question comparisons and the repeat audit, offline."""

import csv
import hashlib
import io
import json
import random
import zipfile
from collections import defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
PAPERS = [f"T{i:02d}" for i in range(1, 21)]
ARMS = ("no_skill", "v1", "final")
QUESTIONS = tuple(f"Q{i}" for i in range(1, 7))
RETEST = ROOT / "output/supplemental"
PUBLIC = (ROOT / "results/retest/runs.csv").is_file()
TEST_DIR = ROOT / "results/retest" if PUBLIC else RETEST / "comparison/heldout"
DEV_DIR = ROOT / "results/dev" if PUBLIC else RETEST / "comparison/dev"
CONFIG = ROOT / "eval/configs" if PUBLIC else ROOT / "agent/shared"


def original_file(name):
    if PUBLIC:
        return (ROOT / "results/original" / name).open(encoding="utf-8", newline="")
    with zipfile.ZipFile(ROOT / "reproducibility/CSC5051-A9-reproducibility.zip") as archive:
        return io.StringIO(archive.read("output/comparison/heldout/" + name).decode("utf-8"))


def threshold_sensitivity():
    rule = json.loads((CONFIG / "supplemental_thresholds.json").read_text(encoding="utf-8"))
    with (DEV_DIR / "rounds.csv").open(encoding="utf-8", newline="") as f:
        rounds = list(csv.DictReader(f))
    if [r["round"] for r in rounds] != [f"round-{i:02}" for i in range(4)] or any(
            int(r["coverage"]) != 20 for r in rounds):
        raise ValueError("Expected four complete rounds on 20 development papers")
    valid = [r for r in rounds if float(r["mean"]) >= rule["mean_floor"] and
             min(float(r[q]) for q in QUESTIONS) >= rule["question_floor"]]
    selected = [next((r["round"] for r in valid if int(r["passed"]) >= n), "none")
                for n in range(21)]
    print("Observed development passes:", *(r["passed"] for r in rounds))
    print("Minimum passes -> first qualifying recorded round, mean floors held fixed")
    for outcome, group in groupby(range(21), key=selected.__getitem__):
        ns = list(group)
        label = str(ns[0]) if len(ns) == 1 else f"{ns[0]}-{ns[-1]}"
        print(f"  {label}: {outcome}")
    n = rule["min_passed_papers"]
    print(f"Recorded rule: {n}/20 -> {selected[n]}")


def matched_items(stream):
    items = defaultdict(dict)
    for row in csv.DictReader(stream):
        key = row["paper_id"], row["repeat"], row["id"], row["dim"]
        arm = row["condition"]
        if arm in items[key]:
            raise ValueError(f"Duplicate score for {key}, {arm}")
        score = int(row["score"])
        items[key][arm] = score, score < 8 or row["critical_hit"] == "True"
    if len(items) != 1648 or any(set(pair) != set(ARMS) for pair in items.values()):
        raise ValueError("Expected 1,648 matched item-dimensions in each condition")
    for paper, _, item, dim in items:
        if paper not in PAPERS or any((paper, r, item, dim) not in items for r in ("1", "2")):
            raise ValueError(f"Incomplete pair for {paper}, {item}, {dim}")
    return items


def contrast(rows, before, after):
    # Pool applicable items as in the dimension tables. Keep both repeats of
    # every paper together and recompute the denominator on each draw.
    deltas = defaultdict(list)
    fixed = introduced = 0
    for (paper, _, _, _), pair in rows:
        a, was_error = pair[before]
        b, now_error = pair[after]
        deltas[paper].append(b - a)
        fixed += was_error and not now_error
        introduced += now_error and not was_error
    return f"{after} - {before}: {pooled_interval(deltas)}, fixed {fixed}, new {introduced}"


def pooled_interval(deltas):
    clusters = [(sum(deltas[p]), len(deltas[p])) for p in PAPERS]

    def pooled(sample):
        totals, sizes = zip(*sample)
        return sum(totals) / sum(sizes)

    rng = random.Random(5051)
    draws = sorted(pooled(rng.choices(clusters, k=len(PAPERS))) for _ in range(10000))
    return f"{pooled(clusters):+.3f} [{draws[250]:+.3f}, {draws[9749]:+.3f}]"


def summarize(items, arms, dimension="fact", question=""):
    rows = [(k, v) for k, v in items.items() if k[3] == dimension and k[2].startswith(question)]
    print(question or "All", dimension, len(rows))
    for arm in arms:
        scores, errors = zip(*(v[arm] for _, v in rows))
        print(f"  {arm}: {mean(scores):.2f}, full {scores.count(10)}, errors {sum(errors)}")
    for i, before in enumerate(arms):
        for after in arms[i+1:]:
            print(" ", contrast(rows, before, after))


def read_runs(original=False):
    runs = {}
    with (original_file("runs.csv") if original else
          (TEST_DIR / "runs.csv").open(encoding="utf-8", newline="")) as f:
        for row in csv.DictReader(f):
            key = row["paper_id"], row["condition"], row["repeat"]
            if key in runs:
                raise ValueError(f"Duplicate run: {key}")
            scores = {q: Fraction(row[q]) for q in (*QUESTIONS, "overall")}
            if mean(scores[q] for q in QUESTIONS) != scores["overall"]:
                raise ValueError(f"Question means disagree with overall score: {key}")
            runs[key] = dict(row, **scores)
    if runs.keys() != {(p, a, i) for p in PAPERS for a in ARMS for i in ("1", "2")}:
        raise ValueError("Expected two runs for every paper and condition")
    return runs


def paper_interval(deltas):
    rng = random.Random(5051)
    draws = sorted(sum(rng.choices(deltas, k=len(deltas))) / len(deltas) for _ in range(10000))
    return f"{mean(deltas):+.3f} [{draws[250]:+.3f}, {draws[9749]:+.3f}]"


def paired_results(runs):
    for arm in ARMS:
        rows = [row for (_, a, _), row in runs.items() if a == arm]
        print(arm, "mean", f"{float(mean(row['overall'] for row in rows)):.3f}",
              "passed", sum(row["pass"] == "True" for row in rows), "/", len(rows))
    for base, arm in (("no_skill", "v1"), ("no_skill", "final"), ("v1", "final")):
        for metric in ("overall", "pass"):
            def value(p, a, r):
                v = runs[p, a, r][metric]
                return 100 * (v == "True") if metric == "pass" else v
            deltas = [float(mean(value(p, arm, i) - value(p, base, i) for i in ("1", "2")))
                      for p in PAPERS]
            print(arm, "-", base, "pass (pp)" if metric == "pass" else metric, paper_interval(deltas))


def question_scores(runs):
    # Use the actual run score aggregation, not the pooled item means.
    columns = (*QUESTIONS, "overall")
    scores = {
        (p, a, q): mean(runs[p, a, i][q] for i in ("1", "2"))
        for p in PAPERS for a in ARMS for q in columns
    }
    print("Retest question scores:", *columns)
    for arm in ARMS:
        print(arm, *(f"{float(mean(scores[p, arm, q] for p in PAPERS)):.4f}" for q in columns))

    gains = {q: [scores[p, "final", q] - scores[p, "v1", q] for p in PAPERS] for q in columns}
    print("Round 03 - v1:", *(f"{float(mean(gains[q])):+.3f}" for q in columns))
    targeted = [mean(pair) for pair in zip(gains["Q1"], gains["Q2"])]
    other = [mean(group) for group in zip(*(gains[q] for q in QUESTIONS[2:]))]
    contribution = mean(targeted) * 2 / 6
    total = mean(gains["overall"])
    print(f"Q1-Q2 mean gain {float(mean(targeted)):+.3f}, Q3-Q6 {float(mean(other)):+.3f}")
    print(f"Q1-Q2 contribution {float(contribution):+.3f}, share {contribution / total if total else 'undefined'}")
    print("Difference in gains:", paper_interval([float(t - o) for t, o in zip(targeted, other)]))
    for base in ("no_skill", "v1"):
        print("Round 03 minus", base, "across all applicable dimensions")
        delta = {q: [scores[p, "final", q] - scores[p, base, q] for p in PAPERS] for q in QUESTIONS}
        for q in QUESTIONS:
            print(" ", q, paper_interval(list(map(float, delta[q]))))
        print("  Q2 gain minus Q3 gain:", paper_interval([
            float(x - y) for x, y in zip(delta["Q2"], delta["Q3"])]))


def location_vs_interpretation(items):
    # Use precisely the same item, repeat and paper for both dimensions.
    for base in ("no_skill", "v1"):
        deltas = defaultdict(list)
        for (paper, rep, item, dim), scores in items.items():
            if dim != "interpretation":
                continue
            loc = items[paper, rep, item, "location"]
            location_gain = loc["final"][0] - loc[base][0]
            interpretation_gain = scores["final"][0] - scores[base][0]
            deltas[paper].append(location_gain - interpretation_gain)
        n = sum(map(len, deltas.values()))
        print(f"Location gain minus interpretation gain, {n} shared judgments:",
              f"final - {base}: {pooled_interval(deltas)}")


def ablation_check(items):
    rows = [(k, v) for k, v in items.items() if k[2].startswith("Q4.") and k[3] == "fact"]
    rest = [(k, v) for k, v in rows if (k[0], k[2]) != ("T04", "Q4.a")]

    def total(data):
        return sum(v["final"][0] - v["no_skill"][0] for _, v in data)

    print("Q4 factual net score difference (round 03 minus bare):", total(rows), "/", len(rows))
    print("T04 Q4.a portion:", total(rows) - total(rest), "points across both repeats")
    print("Without T04 Q4.a in either arm:", len(rest), contrast(rest, "no_skill", "final"))


def run_metadata(runs):
    """Archive only hashes and token counts for the portable version."""
    def sha(text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    for (paper, arm, repeat), row in sorted(runs.items()):
        path = RETEST / arm / "heldout" / paper / f"run-0{repeat}"
        gen = path / "generation"
        request = json.loads((gen / "request.json").read_text(encoding="utf-8"))
        skill = request.pop("skill")
        if bool(skill) != (arm != "no_skill"):
            raise ValueError(f"Unexpected skill content in {gen}")
        (log,) = gen.glob("attempt-*/measurement.json")
        usage = json.loads(log.read_text(encoding="utf-8"))["usage"]
        answer = json.loads((gen / "accepted.json").read_text(encoding="utf-8"))
        info = dict(paper_id=paper, condition=arm, repeat=repeat, input_tokens=usage["input_tokens"],
                    common_sha256=sha(json.dumps(request, sort_keys=True)), skill_sha256=sha(skill),
                    answer_sha256=sha(answer))
        for judge in ("judge-a", "judge-b"):
            prompt = (path / judge / "request.json").read_text(encoding="utf-8")
            info[judge] = sha(prompt.replace(row["anonymous_id"], "<ID>"))
        yield info


def metadata(runs):
    if PUBLIC:
        with (TEST_DIR / "pairing.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        rows = list(run_metadata(runs))
    data = {(row["paper_id"], row["condition"], row["repeat"]): row for row in rows}
    if len(rows) != len(runs) or data.keys() != runs.keys():
        raise ValueError("Run metadata must cover each answer exactly once")
    for arm in ARMS:
        if len({row["skill_sha256"] for row in rows if row["condition"] == arm}) != 1:
            raise ValueError(f"Skill changed within {arm}")
    for arm in ("v1", "final"):
        extra = []
        for p in PAPERS:
            for i in ("1", "2"):
                a, b = data[p, arm, i], data[p, "no_skill", i]
                if a["common_sha256"] != b["common_sha256"]:
                    raise ValueError(f"Generation inputs differ beyond skill: {p} {i}")
                extra.append(int(a["input_tokens"]) - int(b["input_tokens"]))
        print(arm, "extra input tokens vs bare:", mean(extra), "range", min(extra), max(extra),
              "over", len(extra), "pairs")
    return data


def check_repeats(runs, items):
    data = metadata(runs)
    gaps, flips = [], []
    for arm in ARMS:
        same = []
        for paper in PAPERS:
            x, y = [data[paper, arm, i] for i in ("1", "2")]
            if x["answer_sha256"] != y["answer_sha256"]:
                continue
            same.append(paper)
            rows = [runs[paper, arm, i] for i in ("1", "2")]
            if any(x[judge] != y[judge] for judge in ("judge-a", "judge-b")):
                raise ValueError(f"Judging inputs differ beyond ID for {arm} {paper}")
            gaps.append(abs(rows[1]["overall"] - rows[0]["overall"]))
            if rows[0]["pass"] != rows[1]["pass"]:
                flips.append((arm, paper))
                for row in rows:
                    loc = [v[arm][0] for (p, r, q, d), v in items.items() if
                           p == paper and r == row["repeat"] and q.startswith("Q2.") and d == "location"]
                    print(arm, paper, "repeat", row["repeat"], "pass", row["pass"], "Q2 location", mean(loc))
        print(f"Identical texts, {arm}: {len(same)}/{len(PAPERS)}", *same)
    print(f"Identical pairs: {len(gaps)}/{len(runs)//2}, different scores: {sum(g != 0 for g in gaps)}")
    if gaps:
        print(f"Mean absolute score gap {float(mean(gaps)):.4f}, pass flips {len(flips)}", *flips)


if __name__ == "__main__":
    threshold_sensitivity()
    with original_file("items.csv") as f:
        original = matched_items(f)
    with (TEST_DIR / "items.csv").open(encoding="utf-8", newline="") as f:
        retest = matched_items(f)
    if original.keys() != retest.keys():
        raise ValueError("Original and retest keys differ")
    # The original 'final' is an unedited v1 copy, not round 03.
    print("Original independent test (final = unedited copy of v1)")
    paired_results(read_runs(original=True))
    for dim in ("fact", "location", "interpretation"):
        summarize(original, ARMS[:2], dim)
    print("Exploratory retest (final = round 03)")
    for dim in ("fact", "location", "interpretation"):
        summarize(retest, ARMS, dim)
    for number in range(1, 7):
        summarize(retest, ARMS, question=f"Q{number}.")
    summarize(retest, ARMS, "location", "Q4.")
    runs = read_runs()
    paired_results(runs)
    question_scores(runs)
    location_vs_interpretation(retest)
    ablation_check(retest)
    check_repeats(runs, retest)
    for paper, item in (("T04", "Q4.a"), ("T07", "Q2.c")):
        for key, pair in retest.items():
            if key[0] == paper and key[2] == item:
                print(key, {arm: pair[arm][0] for arm in ARMS})
