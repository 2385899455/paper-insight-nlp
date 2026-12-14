# Install and Try `paper-insight`

The `.agents/skills/paper-insight/` directory in this repository is the exact frozen **Round-03 (`R03`)** skill snapshot selected by the development freeze gate (`16/20` whole-paper passes, `9.537/10` mean). Its nine-file inventory and SHA-256 checksums are recorded in [`eval/configs/source.json`](eval/configs/source.json).

## 1. Installation

### Local Agent Skills (Codex, Claude Code, Cursor, Antigravity, etc.)
Copy `.agents/skills/paper-insight` into your workspace's `.agents/skills/` folder (or your agent's global skills directory):

```bash
mkdir -p /path/to/your-project/.agents/skills
cp -R .agents/skills/paper-insight /path/to/your-project/.agents/skills/
```

Start a fresh agent session and confirm that `paper-insight` appears in the loaded skills list.

### Direct API / Prompt Integration
Load these three files explicitly as system/developer instructions (the exact subset loaded in our controlled study):
1. `.agents/skills/paper-insight/SKILL.md`
2. `.agents/skills/paper-insight/references/domain-checklists.md`
3. `.agents/skills/paper-insight/references/reproducibility.md`

(Note: our study evaluated explicit loading and did not measure automatic skill discovery.)

## 2. Quick Smoke Test (BERT Worked Example)

1. Download the official BERT paper (Devlin et al., 2019, NAACL): <https://aclanthology.org/N19-1423.pdf>
2. Provide the PDF together with [`examples/bert/BERT-focus.txt`](examples/bert/BERT-focus.txt) and [`examples/bert/fixed-user-request.zh.txt`](examples/bert/fixed-user-request.zh.txt).
3. **Do not** pass [`examples/bert/BERT-answer.zh.md`](examples/bert/BERT-answer.zh.md) as input — use it afterward only as a reference check against the actual PDF tables (especially Section 5.1, Table 5, QNLI rows `88.4` vs. `84.9` vs. `84.3`).

## 3. Scope & Caveats

- This skill cannot substitute for actually reproducing experiments, reading unavailable appendices, or human verification of high-stakes claims.
- The exploratory retest reused previously viewed test papers (`T01–T20`), and real-world user installation and repeat use were not measured.
