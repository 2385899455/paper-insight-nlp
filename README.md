# Can a skill help an agent read NLP papers?

[Install paper-insight](INSTALL.md) · [Try the BERT example](examples/bert/) · [Reproduce the results offline](#reproduce-the-results-offline)

On an exploratory retest, the revised skill improved average scores more for **locating evidence** than for interpreting experiments. It passed all six questions on **29 of 40 answers**, compared with **25** without a skill and **21** with the upstream skill. The intervals for both pass-rate differences included zero.

This repository publishes the revised **`paper-insight`** Agent Skill (frozen at development round `R03`) together with the 40-paper ACL Anthology benchmark manifests, blinded dual-judge rubrics, sanitized evaluation scripts, and summary results from the **CSC5051 (Natural Language Processing) Track A9** project at **The Chinese University of Hong Kong, Shenzhen (CUHK-Shenzhen)**.

**Authors:** Shiyuan TANG · Qinghe GUAN · Shuo ZHANG  
**Base Skill:** Adapted from [Stars-Shen/Paper-insight-skill](https://github.com/Stars-Shen/Paper-insight-skill) (MIT License, pinned commit `3df645417e0b65fd01d263648c885ba507120a50`).

---

## Headline Results

The [six questions](eval/prompts/fixed-user-request.zh.txt) cover the method, baselines, datasets and metrics, ablations, evidence for a claim, and reproducibility. **Mean score** gives each question equal weight. **Whole-paper pass** requires every applicable dimension of every question to average at least 8/10, with no critical errors. A perfect citation score cannot offset a factual dimension average below 8.

We held the model (`gpt-6.2-sol`, medium reasoning, 12,000-token output cap), PDF input, focus card, and six fixed Chinese questions (`Q1–Q6`) constant across conditions, and evaluated answers in two blinded calls to the same model. Judge A scored factual extraction and evidence location. Judge B scored experimental interpretation. We supplied the three skill files directly and did not measure automatic activation.

### 1. Development Progression (20 ACL Papers, `D01–D20`)

Under the original mean-only freeze rule (`overall ≥ 8.5`, `every Q ≥ 8.0`), published `v1` froze at `9.510/10` with only `8/20` whole-paper passes, and its independent held-out gain over no skill was inconclusive (`+0.015/10`, 95% CI `−0.063` to `+0.094`). After expanding the three rubrics and adding a `≥ 14/20` whole-paper pass gate, rescoring those 20 development answers gave `7/20` passes (`R00`), motivating three targeted skill edits:

| Round | Targeted Skill Edit | Whole-Paper Passes (/20) | Dev Mean (/10) | Gate Decision |
| :--- | :--- | :---: | :---: | :---: |
| `R00` | Rescore published `v1` under fuller rubrics | 7 | 9.513 | revise |
| `R01` | Separate training from inference in method summaries (`Q1`) | 8 | 9.475 | revise |
| `R02` | Cite the problem and defining mechanism from two locations (`Q1`) | 11 | 9.524 | revise |
| **`R03`** | **Match baselines within split/metric and flag reversals/exceptions (`Q2`)** | **16** | **9.537** | **freeze** |

Full round-by-round breakdown: [`results/dev/rounds.csv`](results/dev/rounds.csv) · [`results/dev/round-03-decision.json`](results/dev/round-03-decision.json).

Holding the two mean requirements fixed, every minimum from 12 through 16 whole-paper passes first selected R03 among these four saved rounds. This post hoc check does not identify an optimal threshold.

### 2. Exploratory Retest (20 Previously Tested Papers, `T01–T20`, 2 Runs/Paper = 40 Runs/Condition)

| Condition | Whole-Paper Passes | Mean (/10) | Evidence Location | Factual Accuracy | Interpretation | Mean Tokens / Run | Mean Sec / Run |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `No skill` (bare baseline) | 25 / 40 (62.5%) | 9.541 | 9.654 | 9.296 | 9.701 | 27,483 | 23.1 |
| `Published v1` | 21 / 40 (52.5%) | 9.519 | 9.642 | 9.234 | 9.693 | 30,550 | 21.4 |
| **`Revised R03`** | **29 / 40 (72.5%)** | **9.671** | **9.860** | **9.400** | **9.742** | **30,933** | **20.1** |

- **`R03` vs. `Published v1`**: **`+0.153/10`** (95% paper-bootstrap CI `+0.079` to `+0.228`), pass rate `+20.0 pp` (95% CI `−2.5` to `+40.0 pp`, includes zero).
- **`R03` vs. `No skill`**: **`+0.130/10`** (95% paper-bootstrap CI `+0.045` to `+0.218`), pass rate `+10.0 pp` (95% CI `−12.5` to `+32.5 pp`, includes zero).
- Compared with the bare agent, R03 gained 0.206 points for evidence location (95% interval +0.102 to +0.318) and 0.041 for interpretation (−0.016 to +0.098). On the 508 judgments with both scores, the difference between gains was +0.124 (+0.023 to +0.229).
- Relative to v1, Q1 improved by 0.424, Q2 by 0.188 and the untargeted Q3 by 0.190. The results cannot isolate the contribution of the Q2 edit.
- In all 40 matched comparisons per version, the instructions added 2,987 input tokens for v1 and 3,322 for R03 relative to bare. These differences include formatting. The table gives total generation tokens, including output.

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
- **Project installation** — Copy [the complete skill folder](.agents/skills/paper-insight/) into the skills directory your agent uses. Follow the [installation check](INSTALL.md) before trying the example.
- **Direct API integration:** Load `SKILL.md`, `references/domain-checklists.md`, and `references/reproducibility.md` into your system/developer instructions (the exact three files loaded in our evaluation).

See [`INSTALL.md`](INSTALL.md) for verification instructions and the worked BERT example in [`examples/bert/`](examples/bert/). To inspect the exact edits made from upstream `v1` to frozen `R03`:

```bash
diff -u baselines/v1/paper-insight/SKILL.md .agents/skills/paper-insight/SKILL.md
```

---

## Reproduce & Evaluate

Requires **Python 3.11+** (standard library only — no third-party pip packages required).

### Reproduce the results offline

```bash
# Recompute both tests, score breakdowns, repeat audit and sensitivity checks
python3 reproducibility/paired_item_scores.py

# Check the rubric table and rubric SHA-256 against eval/configs/source.json
python3 eval/scripts/judge_rubric.py --check

# Recompute & verify the published retest summary & 95% paper-bootstrap CIs
python3 eval/scripts/summarize_retest.py --verify-existing
```

Run these commands from the repository root. They require no API access or PDFs. The paired analysis resamples 20 papers 10,000 times (seed 5051), retaining both repeats. The 95% intervals are descriptive and unadjusted for multiple comparisons.

- [Original scores](results/original/) use the initial rubric. Here `final` is an unedited copy of v1. In [retest scores](results/retest/), `final` is R03.
- [Pairing metadata](results/retest/pairing.csv) contains input token counts and SHA-256 hashes of the answer text, the skill, the remaining generation request and the two judge requests with anonymous IDs normalized. These hashes allow equality checks without distributing the original requests.
- The script keeps all 90 Q4 factual judgments in the main comparison. A separate check drops both repeats of T04 Q4.a from both conditions because its scoring key required a difference that Q4 did not explicitly request.

### Fetch the 40 ACL Anthology papers
The repository excludes third-party PDFs. Both [`data/sources.csv`](data/sources.csv) and [`data/heldout/sources.csv`](data/heldout/sources.csv) list the exact official ACL Anthology URLs and SHA-256 checksums.

```bash
python3 eval/scripts/fetch_papers.py
```

### Run a new evaluation with a PDF-capable Responses API
Set your own API credentials via environment variables (no credentials or private gateways are stored in this repository):

```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"   # optional; defaults to OpenAI API
export OPENAI_MODEL="gpt-6.2-sol"                    # or any Responses-API model you wish to test

# Generate one BERT answer with R03. Add --judge to build a key and score the answer.
python3 eval/scripts/run_eval.py --split dev --paper D01 --condition final --out output/runs
```

Use `--condition no_skill` or `--condition v1` for a baseline. The runner reuses saved answers in the same output directory. Choose a fresh `--out` path for an independent repeat. These calls send the PDF to your configured provider and may incur charges.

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
reproducibility/                # Offline paired analysis and sensitivity checks
results/
├── original/                   # Initial test scores with the unedited v1 copy
├── dev/                        # Development round progression & Round-03 freeze decision
└── retest/                     # Exploratory retest summary JSON, runs CSV, and item-level CSV
```

---

## Limitations & When Not to Use It

1. **Exploratory retest cohort:** After seeing the original results, we expanded the rubric and reused the same 20 test papers (`T01–T20`). We rescored the saved no-skill and v1 answers and generated new answers for R03. Pass-rate 95% confidence intervals include zero against both baselines. Transfer to unseen papers still requires a fresh held-out evaluation.
2. **Same-model judging:** The same model family (`gpt-6.2-sol`) generated and blind-judged answers in separate stateless sessions. Independent human verification remains necessary for high-stakes claims.
3. **Pass-threshold blind spots:** A paper passes when every question averages `≥ 8/10` per applicable dimension with no critical hit. In `Dev D20` (*LayerSkip*, Elhoushi et al., 2024, Table 1), `R03` missed that *Draft & Verify* beats *LayerSkip* on XSum (`1.48×` vs. `1.34×`), yet `Q2` interpretation item scores `(10, 7, 7)` averaged `8.0`, so the run still passed.
4. **Human adoption unmeasured:** Real-world user installation, repeat usage, and end-to-end human code reproduction were not measured.
5. **When not to use:** Do not use this skill as a substitute for running code to reproduce results, reading missing appendices, or verifying high-stakes medical/legal/safety claims directly against primary sources.

---

## Acknowledgments & License

- Course context: **CSC5051 Natural Language Processing**, School of Data Science, The Chinese University of Hong Kong, Shenzhen (Fall 2026).
- Licensed under the **MIT License** — see [`LICENSE`](LICENSE). Preserves the upstream MIT copyright of `wqshen` (`Stars-Shen/Paper-insight-skill`).
