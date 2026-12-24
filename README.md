# Rikavin — Mapping Threat Reports to MITRE ATT&CK Techniques (Topic 20)

Automatically tag sentences in cyber-threat-intelligence (CTI) reports with
[MITRE ATT&CK](https://attack.mitre.org/) techniques by fine-tuning a security
transformer (**SecBERT**), and show that it beats keyword-matching and TF-IDF
baselines — with a red-team robustness test and a live ATT&CK Navigator demo.

> Course research project (Topic 20). The **working system** is the goal; the IEEE paper is a by-product.
> Full plan and dataset links: [`docs/Rikavin_Topic20_Project_Brief.pdf`](docs/Rikavin_Topic20_Project_Brief.pdf).

## Setup

Requires Python 3.12 and (for training) an NVIDIA GPU. Tested on an RTX 3050 Laptop (4 GB).

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows (PowerShell/CMD)
# source .venv/bin/activate     # Linux/macOS

# 2. Install PyTorch with CUDA (NOT from PyPI — that gives the CPU build)
pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu126

# 3. Install the rest of the dependencies (exact pins)
pip install -r requirements-lock.txt

# 4. Install this project as an editable package
pip install -e .

# 5. Verify everything (prints GPU + versions)
python scripts/check_env.py
```

No NVIDIA GPU? PyTorch falls back to CPU automatically — training is much slower,
so use `DistilBERT` and fewer seeds (see the brief's "Compute" note).

## Repository layout

```
configs/        experiment configs (default.yaml)
data/           raw / interim / processed  (contents git-ignored)
docs/           project brief, paper draft
models/         saved checkpoints          (git-ignored)
notebooks/      exploration
reports/        RESULTS.md, figures
scripts/        runnable entry points (check_env.py, ...)
src/attack_tagger/   the package (config, utils, model, baselines, eval)
tests/          pytest smoke tests
```

## Phases

| Phase | What | Review |
|------|------|------|
| 0 | Setup & scaffolding | R1 |
| 1 | Data: TRAM + ATT&CK STIX (+ AnnoCTR), canonical schema, leakage-safe splits | R1 |
| 2 | Baselines: keyword matching + TF-IDF (+ SBERT retrieval) | R1 |
| 3 | Evaluation harness: 5-fold / 5-seed, macro/micro-F1, P@k, mean ± std | R1 |
| 4 | Proposed model: fine-tuned SecBERT multi-label | R2 |
| 5 | Ablations: encoder comparison, imbalance handling, tactic head, augmentation | R2 |
| 6 | Red-team robustness: adversarial CTI rewrites vs the baselines | R2 |
| 7 | Demo (ATT&CK Navigator export) + IEEE paper + RESULTS.md | R2 |

## Datasets & models

- **MITRE TRAM** — https://github.com/center-for-threat-informed-defense/tram
  (easy copy: https://huggingface.co/datasets/tumeteor/Security-TTP-Mapping)
- **MITRE ATT&CK STIX** — https://github.com/mitre-attack/attack-stix-data
- **AnnoCTR** — https://arxiv.org/abs/2404.07765
- **SecBERT** — https://huggingface.co/jackaduma/SecBERT

## Reproducibility

Every experiment runs 5-fold CV (or 5 seeds) and reports **mean ± std**, never a
single best run. Exact dependency versions are pinned in `requirements-lock.txt`.
