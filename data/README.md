# 40-Paper ACL Anthology Corpus Manifests

The evaluation corpus consists of **40 English NLP papers** published on the [ACL Anthology](https://aclanthology.org/), split evenly across 8 NLP subfields:

| Split | Count | Manifest | Local PDF Target (downloaded on demand) |
| :--- | :---: | :--- | :--- |
| Development pool (`D01–D20`) | 20 | [`sources.csv`](sources.csv) | `data/01-*.pdf` – `data/20-*.pdf` |
| Retest / held-out pool (`T01–T20`) | 20 | [`heldout/sources.csv`](heldout/sources.csv) | `data/heldout/T01-*.pdf` – `data/heldout/T20-*.pdf` |

**Subfield balance (identical in both splits):** Generation & Summarization (4), Information Extraction & Coreference (4), Pretraining & Representation (3), Retrieval & QA (3), Machine Translation & Evaluation (3), Intent Detection (1), Dependency Parsing (1), Inference Efficiency (1).

## Downloading the PDFs

Third-party paper PDFs are excluded from Git to keep the repository lightweight and clean. Download all 40 official PDFs and verify every SHA-256 checksum automatically:

```bash
python3 eval/scripts/fetch_papers.py
```

Options:
- `--split dev` or `--split heldout` to fetch only one split
- `--check-only` to verify already-downloaded local PDFs without downloading
