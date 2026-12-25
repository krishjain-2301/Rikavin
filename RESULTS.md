# Results — Mapping Threat Reports to MITRE ATT&CK (Rikavin / Topic 20)

Consolidated results across all phases. Every number is produced by the one shared evaluation
harness (`src/attack_tagger/evaluation.py`), using grouped 5-fold cross-validation reported as
**mean ± std** (splits grouped by source report, so no report leaks across train/val/test).

## 1. Dataset

- **MITRE TRAM** multi-label corpus: **19,131 sentences** from **151 reports**, **49 techniques**
  (after a ≥10-example cutoff), ~21% of sentences carry at least one technique.
- Extreme class imbalance: each technique fires on ~1–2% of sentences.
- Augmentation (Phase 5): **+21,941 training sentences** from ATT&CK procedure examples and
  TRAM single-label / bootstrap data. Details: `reports/DATA_REPORT.md`.

## 2. Main comparison (grouped 5-fold CV)

| Method | micro-F1 | macro-F1 | P@5 |
|---|---|---|---|
| Keyword matching | 0.134 ± 0.017 | 0.127 ± 0.029 | 0.148 |
| SBERT retrieval (zero-shot) | 0.131 ± 0.020 | 0.133 ± 0.024 | 0.644 |
| SecBERT v1 (weighted-BCE) | 0.458 ± 0.026 | 0.320 ± 0.045 | 0.839 |
| TF-IDF + LogReg | 0.487 ± 0.032 | 0.364 ± 0.028 | 0.881 |
| TF-IDF + LinearSVC | 0.492 ± 0.035 | 0.377 ± 0.044 | 0.862 |
| **SecBERT + augmentation (best)** | **0.523 ± 0.029** | **0.463 ± 0.034** | **0.920** |

**Core claim met:** the fine-tuned SecBERT with augmentation beats the strongest baseline
(TF-IDF + LinearSVC) by **+0.031 micro-F1** and **+0.086 macro-F1** on identical folds, and cuts
the number of techniques with F1 = 0 from **8 → 1**. Bootstrap 95% CI for micro-F1 = [0.507, 0.530].

## 3. Robustness under adversarial rewrite (Phase 6)

Each model scores the **same** held-out positive sentences on three text versions with the **same**
weights and threshold: the **original**, a deterministic **rule-based** obfuscation (synonyms,
passive voice, euphemism, IOC defang), and **natural LLM paraphrases** from two independent
generators — **Claude** and a local **`llama3.2:3b` via promptfoo + ollama**. All rewrites are
frozen in `data/raw/redteam/` and never regenerated live. Metric: **relative micro-F1 drop**
(lower = more robust). Full tables: `reports/ROBUSTNESS_RESULTS.md`.

| Rewrite track (scope) | Keyword | TF-IDF + SVC | **SecBERT (ours)** |
|---|---|---|---|
| Rule-based (single split) | −53% | −21% | **−12%** |
| Rule-based (5-fold CV) | −41% | −16% | **−12%** |
| LLM-Claude (single split) | −39% | −30% | **−21%** |
| LLM-ollama (single split) | −40% | −13% | **−7%** |
| LLM-ollama (5-fold CV) | −16% | −9% | **−8%** |

**Finding:** across every rewrite track and both evaluation scopes, SecBERT retains the **highest
absolute F1** (0.656–0.669 original → 0.57–0.62 under rewrites) and shows the **smallest drop**,
while keyword matching collapses (~0.18 → ~0.09). A semantic encoder survives paraphrasing that
breaks surface matching — confirmed by two independent paraphrasers plus the deterministic attack.

> Note: the robustness table is a *positives-only* slice (only sentences with ≥1 technique are
> rewritten), so its absolute F1 is higher than the full-corpus numbers in §2; the comparison of
> interest is the drop between a model's own original and rewritten scores.

## 4. Demo and deployment (Phase 7)

- `scripts/train_final.py` trains and saves a deployable model to `models/secbert_final/`
  (HF weights + tokenizer + tuned per-class thresholds + technique catalog).
- `scripts/predict.py` tags a report from the CLI and exports an **ATT&CK Navigator layer** (JSON)
  and a confidence **heatmap** (PNG).
- `scripts/serve_api.py` (FastAPI) serves `/predict` and `/navigator`; `web/` is a custom
  **React + TypeScript + Tailwind** front end (annotated report, ranked techniques, ATT&CK-matrix
  view, Navigator / CSV export). See `web/README.md`.

## 5. Reproducibility

- All metrics via grouped 5-fold CV, mean ± std, + bootstrap CIs — never a single best run.
- Exact dependency pins in `requirements-lock.txt`; config in `configs/default.yaml`.
- Per-fold scores cached (`reports/*_scores.npz`) so threshold studies rerun without retraining.
- Red-team corpus frozen under `data/raw/redteam/` for exact reproduction of Phase 6.
- Hardware: RTX 3050 Laptop (4 GB), fp16, batch 8 × grad-accum 2, max-len 128.
