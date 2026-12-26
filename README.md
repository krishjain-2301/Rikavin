# Rikavin — Mapping Threat Reports to MITRE ATT&CK Techniques

Automatically tag sentences in cyber-threat-intelligence (CTI) reports with
[MITRE ATT&CK](https://attack.mitre.org/) techniques by fine-tuning a security
transformer (**SecBERT**) and comparing it against keyword-matching and TF-IDF
baselines — with a red-team robustness test and a live ATT&CK Navigator demo.

> Full plan and dataset links: [`docs/Rikavin_Topic20_Project_Brief.pdf`](docs/Rikavin_Topic20_Project_Brief.pdf);
> per-phase write-ups are in [`docs/`](docs/).

**Status (25 Dec 2026):** Phases 0–6 complete. **SecBERT + augmentation beats every baseline**
(micro-F1 0.523 vs TF-IDF's 0.492; macro-F1 0.463 vs 0.377), **and** it is the most robust to
adversarial rewrites (Phase 6: smallest F1 drop under synonym/paraphrase attacks that collapse the
keyword baseline). Phase 7 (live demo + custom web UI + paper) is in progress. See _Current results_.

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
configs/        experiment configs (default.yaml) + redteam/ (promptfoo paraphrase config)
data/           raw / interim / processed  (contents git-ignored; redteam corpus frozen under raw/)
docs/           project brief, per-phase summary PDFs
models/         saved checkpoints          (git-ignored)
notebooks/      exploration
reports/        DATA_REPORT.md, EVAL_RESULTS.md, COMPARISON.md, ROBUSTNESS_RESULTS.md, result JSONs
scripts/        runnable entry points (see "Running the pipeline")
src/attack_tagger/   the package: config, utils, data, attack_kb, metrics, baselines,
                     evaluation, model, augment, redteam (Phase 6), inference (Phase 7)
web/            custom front end — Vite + React + TypeScript + Tailwind + framer-motion (Phase 7)
tests/          pytest tests (smoke, data, baselines, evaluation, redteam)
```

## Phases

| Phase | What | Status |
|------|------|------|
| 0 | Setup & scaffolding | ✅ done |
| 1 | Data: TRAM + ATT&CK STIX, canonical schema, leakage-safe splits | ✅ done |
| 2 | Baselines: keyword matching + TF-IDF + SBERT retrieval | ✅ done |
| 3 | Evaluation harness: grouped 5-fold CV, macro/micro-F1, P@k, mean ± std, bootstrap CIs | ✅ done |
| 4 | Proposed model: fine-tuned SecBERT multi-label | ✅ done (v1) |
| 5 | Augmentation + per-class thresholds + loss/encoder ablations | ✅ done |
| 6 | Red-team robustness: adversarial CTI rewrites (rule-based + 2 LLMs) vs the baselines | ✅ done |
| 7 | Demo (ATT&CK Navigator export) + custom web UI + IEEE paper + RESULTS.md | 🔄 in progress |

## Running the pipeline

```bash
python scripts/download_data.py        # fetch TRAM + ATT&CK STIX into data/raw/   (Phase 1)
python scripts/build_dataset.py        # -> data/processed/dataset.parquet + DATA_REPORT.md
python scripts/run_baselines.py        # single-run baselines                      (Phase 2)
python scripts/run_eval.py             # official baselines, 5-fold CV mean±std     (Phase 3)
python scripts/build_augment.py        # harvest +22k augmentation sentences        (Phase 5)
python scripts/train_secbert.py --sanity --epochs 2            # quick GPU sanity   (Phase 4)
python scripts/train_secbert.py --epochs 5 --loss weighted_bce # SecBERT v1, full CV
python scripts/train_secbert.py --augment --threshold-mode both --cache-scores \
       --loss weighted_bce --epochs 4 --tag secbert_aug        # Phase 5 best run
python scripts/retune_thresholds.py reports/secbert_aug_scores.npz   # instant threshold tuning
python scripts/make_comparison.py      # merge everything -> reports/COMPARISON.md

# Phase 6 — red-team robustness
python scripts/build_redteam.py        # freeze positives + rule-based rewrites -> data/raw/redteam/
python scripts/gen_ollama_rewrites.py --folds all   # local-LLM paraphrases via promptfoo + ollama
python scripts/run_robustness.py --scope both       # original-vs-rewritten, 3 tracks -> ROBUSTNESS_RESULTS.md

# Phase 7 — deployable model, demo and web UI
python scripts/train_final.py          # train + save models/secbert_final/ (model + thresholds)
python scripts/predict.py --text "..."  # CLI: tags + ATT&CK Navigator layer + heatmap
python scripts/serve_api.py            # FastAPI backend at http://127.0.0.1:8000
cd web && npm install && npm run dev    # custom front end at http://localhost:5173
```

## Datasets & models

- **MITRE TRAM** — https://github.com/center-for-threat-informed-defense/tram
  (easy copy: https://huggingface.co/datasets/tumeteor/Security-TTP-Mapping)
- **MITRE ATT&CK STIX** — https://github.com/mitre-attack/attack-stix-data
- **AnnoCTR** — https://arxiv.org/abs/2404.07765
- **SecBERT** — https://huggingface.co/jackaduma/SecBERT

## Current results

Dataset: 19,131 TRAM sentences, 151 reports, 21% labelled, **49 techniques**
(details in `reports/DATA_REPORT.md`). All methods scored through the identical
grouped 5-fold CV harness (`reports/COMPARISON.md`).

| Method | micro-F1 | macro-F1 | P@5 |
|---|---|---|---|
| Keyword matching | 0.134 ± 0.017 | 0.127 ± 0.029 | 0.148 |
| SBERT retrieval (zero-shot) | 0.131 ± 0.020 | 0.133 ± 0.024 | 0.644 |
| SecBERT v1 (weighted-BCE, Phase 4) | 0.458 ± 0.026 | 0.320 ± 0.045 | 0.839 |
| TF-IDF + LogReg | 0.487 ± 0.032 | 0.364 ± 0.028 | 0.881 |
| TF-IDF + LinearSVC | 0.492 ± 0.035 | 0.377 ± 0.044 | 0.862 |
| **SecBERT + augmentation** (best) | **0.523 ± 0.029** | **0.463 ± 0.034** | **0.920** |

Phase 5 result: adding ~22k augmentation sentences (ATT&CK procedure examples + TRAM
single-label/bootstrap) lifts SecBERT **past every baseline** — micro-F1 +0.031 and
macro-F1 +0.086 over TF-IDF+SVM — and cuts the rare-class zeros from 8 to 1. A stable
global threshold works best; robust per-class thresholds (support-gated, shrunk) cut the
per-class threshold std from 0.125 to 0.033.

### Phase 6 — robustness under adversarial rewrite

Each model scores the **same** held-out positive sentences on the **original** text, a
deterministic **rule-based** obfuscation (synonyms, passive voice, euphemism, IOC defang) and
**natural LLM paraphrases** from two independent generators (Claude, and a local `llama3.2:3b`
via promptfoo + ollama). The rewrites are frozen in `data/raw/redteam/`. The headline is the
**relative micro-F1 drop** — a meaning-based model should degrade least when only the words change.

| Rewrite track (scope) | Keyword | TF-IDF+SVC | **SecBERT (ours)** |
|---|---|---|---|
| Rule-based (single split) | −53% | −21% | **−12%** |
| Rule-based (5-fold CV) | −41% | −16% | **−12%** |
| LLM-Claude (single split) | −39% | −30% | **−21%** |
| LLM-ollama (single split) | −40% | −13% | **−7%** |
| LLM-ollama (5-fold CV) | −16% | −9% | **−8%** |

Across **every** track and both scopes, SecBERT keeps the **highest absolute F1** (0.656–0.669
original → 0.57–0.62 under rewrites) and shows the **smallest drop**, while keyword matching
collapses (~0.18 → ~0.09). Full tables in `reports/ROBUSTNESS_RESULTS.md`.

## Reproducibility

Every experiment runs grouped 5-fold CV and reports **mean ± std** (+ bootstrap CIs),
never a single best run. Splits are grouped by report so no report leaks across
train/val/test. Exact dependency versions are pinned in `requirements-lock.txt`.
