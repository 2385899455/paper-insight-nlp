# paper-insight-nlp

**Can a reusable Agent Skill help an LLM read NLP papers more accurately?**

This repository publishes the revised **`paper-insight`** Agent Skill (frozen at development round `R03`) together with the 40-paper ACL Anthology benchmark manifests, blinded dual-judge rubrics, sanitized evaluation scripts, and summary results from the **CSC5051 (Natural Language Processing) Track A9** project at **The Chinese University of Hong Kong, Shenzhen (CUHK-Shenzhen)**.

**Authors:** Shiyuan TANG · Qinghe GUAN · Shuo ZHANG  
**Base Skill:** Adapted from [Stars-Shen/Paper-insight-skill](https://github.com/Stars-Shen/Paper-insight-skill) (MIT License, pinned commit `3df645417e0b65fd01d263648c885ba507120a50`).

---

## Headline Results

We held the model (`gpt-6.2-sol`, medium reasoning, 12,000-token output cap), PDF input, focus card, and six fixed Chinese questions (`Q1–Q6`) constant across conditions, and evaluated answers using two independent blinded judges (**Judge A**: factual accuracy & evidence location; **Judge B**: experimental interpretation).

### 1. Development Progression (20 ACL Papers, `D01–D20`)

Under the original mean-only freeze rule (`overall ≥ 8.5`, `every Q ≥ 8.0`), published `v1` froze at `9.510/10` with only `8/20` whole-paper passes, and its independent held-out gain over no skill was inconclusive (`+0.015/10`, 95% CI `−0.063` to `+0.094`). After expanding the three rubrics and adding a `≥ 14/20` whole-paper pass gate, rescoring those 20 development answers gave `7/20` passes (`R00`), motivating three targeted skill edits:

| Round | Targeted Skill Edit | Whole-Paper Passes (/20) | Dev Mean (/10) | Gate Decision |
| :--- | :--- | :---: | :---: | :---: |
| `R00` | Rescore published `v1` under fuller rubrics | 7 | 9.513 | revise |
| `R01` | Separate training from inference in method summaries (`Q1`) | 8 | 9.475 | revise |
| `R02` | Cite the problem and defining mechanism from two locations (`Q1`) | 11 | 9.524 | revise |
| **`R03`** | **Match baselines within split/metric and flag reversals/exceptions (`Q2`)** | **16** | **9.537** | **freeze** |

Full round-by-round breakdown: [`results/dev/rounds.csv`](results/dev/rounds.csv) · [`results/dev/round-03-decision.json`](results/dev/round-03-decision.json).

### 2. Exploratory Retest (20 Previously Tested Papers, `T01–T20`, 2 Runs/Paper = 40 Runs/Condition)

| Condition | Whole-Paper Passes | Mean (/10) | Evidence Location | Factual Accuracy | Interpretation | Mean Tokens / Run | Mean Sec / Run |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `No skill` (bare baseline) | 25 / 40 (62.5%) | 9.541 | 9.654 | 9.296 | 9.701 | 27,483 | 23.1 |
| `Published v1` | 21 / 40 (52.5%) | 9.519 | 9.642 | 9.234 | 9.693 | 30,550 | 21.4 |
| **`Revised R03`** | **29 / 40 (72.5%)** | **9.671** | **9.860** | **9.400** | **9.742** | **30,933** | **20.1** |

- **`R03` vs. `Published v1`**: **`+0.153/10`** (95% paper-bootstrap CI `+0.079` to `+0.228`), pass rate `+20.0 pp` (95% CI `−2.5` to `+40.0 pp`, includes zero).
- **`R03` vs. `No skill`**: **`+0.130/10`** (95% paper-bootstrap CI `+0.045` to `+0.218`), pass rate `+10.0 pp` (95% CI `−12.5` to `+32.5 pp`, includes zero).
- Largest dimension gain came from **evidence location** (`+0.22` vs. `v1`, `+0.21` vs. `no skill`), followed by **factual accuracy** (`+0.17` / `+0.10`), while **interpretation** showed modest gain (`+0.05` / `+0.04`, near the 10-point ceiling).

Full metrics & per-run tables: [`results/retest/summary.json`](results/retest/summary.json) · [`results/retest/runs.csv`](results/retest/runs.csv) · [`results/retest/items.csv`](results/retest/items.csv).

---

## Install the Skill

The frozen Round-03 skill lives at the repository root in standard Agent Skills format:

```text
.agents/skills/paper-insight/
├── SKILL.md
├── LICENSE
├── agents/openai.yaml
└── references/
    ├── citation-chaining.md
    ├── domain-checklists.md
    ├── literature-map.md
    ├── output-templates.md
    ├── reproducibility.md
    └── research-workflows.md
```

### Quick Install
- **Codex / Claude Code / Cursor / Antigravity (project-local):** Copy `.agents/skills/paper-insight` into your workspace's `.agents/skills/` (or `~/.codex/skills/` / `~/.claude/skills/`) directory and verify that `paper-insight` appears in your agent's skill list.
- **Direct API integration:** Load `SKILL.md`, `references/domain-checklists.md`, and `references/reproducibility.md` into your system/developer instructions (the exact three files loaded in our evaluation).

See [`INSTALL.md`](INSTALL.md) for verification instructions and the worked BERT example in [`examples/bert/`](examples/bert/). To inspect the exact edits made from upstream `v1` to frozen `R03`:

```bash
diff -u baselines/v1/paper-insight/SKILL.md .agents/skills/paper-insight/SKILL.md
```

---

## Reproduce & Evaluate

Requires **Python 3.11+** (standard library only — no third-party pip packages required).

### 1. Verify Skill Hashes, Rubrics, and Published Retest Numbers (Offline)
```bash
# Verify rubric table integrity and SHA-256 against eval/configs/source.json
python3 eval/scripts/judge_rubric.py --check

# Recompute & verify the published retest summary & 95% paper-bootstrap CIs
python3 eval/scripts/summarize_retest.py --verify-existing
```

### 2. Fetch the 40 Official ACL Anthology Papers
We do not bundle 41 MB of third-party PDFs in Git. Instead, [`data/sources.csv`](data/sources.csv) and [`data/heldout/sources.csv`](data/heldout/sources.csv) list the exact official ACL Anthology URLs and SHA-256 checksums:

```bash
python3 eval/scripts/fetch_papers.py
```

### 3. Run New Evaluations via Any OpenAI-Compatible Responses API
Set your own API credentials via environment variables (no credentials or private gateways are stored in this repository):

```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"   # optional; defaults to OpenAI API
export OPENAI_MODEL="gpt-6.2-sol"                    # or any Responses-API model you wish to test

# Generate and optionally blind-score a single paper under no_skill, v1, or final (R03)
python3 eval/scripts/run_eval.py --split dev --paper D01 --condition final --out output/runs
```

---

## Repository Structure

```text
.agents/skills/paper-insight/   # Frozen Round-03 installable Agent Skill (9 files)
baselines/v1/paper-insight/     # Upstream published v1 baseline for exact diffing & comparison
examples/bert/                  # Worked BERT Table 5 example (focus card, prompt, reference answer)
data/                           # Official ACL Anthology manifests (20 dev + 20 test) & data README
eval/
├── prompts/                    # Fixed 6-question Chinese evaluation prompt
├── focus/                      # Reading focus cards for D01–D20 and T01–T20
├── rubrics/                    # Standalone scoring protocol + fact, location, interpretation sheets
├── configs/                    # Threshold gates & frozen skill SHA-256 inventory
├── iterations/                 # Round-01 to Round-03 edit rationales & evidence logs
└── scripts/                    # Fetcher, rubric checker, sanitized API client, runner, CI verifier
results/
├── dev/                        # Development round progression & Round-03 freeze decision
└── retest/                     # Exploratory retest summary JSON, runs CSV, and item-level CSV
```

---

## Limitations & When Not to Use It

1. **Exploratory retest cohort:** The three-condition retest revised the rubric after viewing original test results and reused the same 20 test papers (`T01–T20`). Pass-rate 95% confidence intervals include zero against both baselines. Transfer to unseen papers still requires a fresh held-out evaluation.
2. **Same-model judging:** The same model family (`gpt-6.2-sol`) generated and blind-judged answers in separate stateless sessions. Independent human verification remains necessary for high-stakes claims.
3. **Pass-threshold blind spots:** A paper passes when every question averages `≥ 8/10` per applicable dimension with no critical hit. In `Dev D20` (*LayerSkip*, Elhoushi et al., 2024, Table 1), `R03` missed that *Draft & Verify* beats *LayerSkip* on XSum (`1.48×` vs. `1.34×`), yet `Q2` interpretation item scores `(10, 7, 7)` averaged `8.0`, so the run still passed.
4. **Human adoption unmeasured:** Real-world user installation, repeat usage, and end-to-end human code reproduction were not measured.
5. **When not to use:** Do not use this skill as a substitute for running code to reproduce results, reading missing appendices, or verifying high-stakes medical/legal/safety claims directly against primary sources.

---

## Acknowledgments & License

- Course context: **CSC5051 Natural Language Processing**, School of Data Science, The Chinese University of Hong Kong, Shenzhen (Fall 2026).
- Licensed under the **MIT License** — see [`LICENSE`](LICENSE). Preserves the upstream MIT copyright of `wqshen` (`Stars-Shen/Paper-insight-skill`).
