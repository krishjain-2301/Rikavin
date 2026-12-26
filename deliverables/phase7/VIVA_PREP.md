# Viva Preparation — Mapping Threat Reports to MITRE ATT&CK

A complete, question-by-question guide to every part of the project. Numbers are from the shared
evaluation harness (`RESULTS.md`); hyperparameters are from `configs/default.yaml`. If you can
explain everything below, you can defend the whole project.

---

## 1. The problem (30-second pitch)

> A cyber-threat-intelligence (CTI) report is unstructured prose. Analysts manually map its
> sentences to **MITRE ATT&CK** techniques so the behaviour can be tracked, compared and detected.
> This project automates that mapping: a model reads each sentence and predicts which ATT&CK
> techniques it describes. It is **multi-label** (a sentence can describe several techniques) over a
> **49-technique** label space.

**Why it matters:** faster CTI triage, consistent coverage mapping, and a bridge from reports to
detection engineering (ATT&CK Navigator layers).

---

## 2. Dataset

- **Source:** MITRE **TRAM** multi-label corpus — **19,131 sentences** from **151 reports**.
- **Label space:** **49 techniques** after a **≥ 10-example cutoff** (`min_examples_per_label: 10`)
  to drop techniques too rare to learn or evaluate.
- **Positives:** ~**21%** of sentences carry ≥ 1 technique; each technique fires on only ~**1–2%**
  of sentences → **extreme class imbalance** (the central modelling challenge).
- **No leakage:** splits are **grouped by `report_id`** so no report appears in both train and test.
  This is why the numbers generalise to *unseen reports*, not just unseen sentences.

**Q: Why group by report?** Sentences from one report are correlated (same author, same campaign);
a random split would leak that signal and inflate scores. Grouping measures true generalisation.

**Q: Main vs sub-technique?** The model predicts at **main-technique** granularity (e.g. `T1003`,
not `T1003.001`). Sub-technique ground truth is rolled up to its parent for comparison.

---

## 3. Baselines (why at least two)

All baselines and the model are scored through **one shared harness**, so comparisons are fair.

| Baseline | What it is | micro-F1 | macro-F1 |
|---|---|---|---|
| Keyword matching | technique-name / keyword string match | 0.134 | 0.127 |
| SBERT retrieval (zero-shot) | cosine similarity to technique descriptions | 0.131 | 0.133 |
| TF-IDF + LogReg | bag-of-n-grams + one-vs-rest logistic reg | 0.487 | 0.364 |
| **TF-IDF + LinearSVC** | **strongest baseline (bar to beat)** | **0.492** | **0.377** |

**Q: Why these?** Keyword = the naive lexical floor. TF-IDF + linear classifier = a *strong*
classical ML baseline that actually learns from data. Beating a strong baseline (not just keywords)
is what makes the deep-learning result meaningful. Two+ baselines is a rubric requirement.

---

## 4. The evaluation harness (the fairness backbone)

- **Grouped 5-fold cross-validation** (or the 5 seeds `[13, 42, 101, 202, 404]`), reported as
  **mean ± std** — never a single best run.
- **Metrics:** micro-F1 (overall), macro-F1 (treats every technique equally → rewards rare-class
  performance), Precision@5.
- **Bootstrap 95% CIs** (1,000 resamples) for the headline number.
- One implementation (`src/attack_tagger/evaluation.py`) scores *every* method, so a gain can't come
  from an accidentally easier eval.

**Q: micro vs macro F1?** Micro pools all predictions → dominated by common techniques. Macro
averages per-technique F1 → a single ignored rare technique tanks it. We report both; **macro is the
honest test of rare-class handling**, and it is where we gain the most.

---

## 5. The proposed model — SecBERT, fine-tuned

- **Encoder:** `jackaduma/SecBERT` — a BERT pre-trained on **security text**, so it already
  "speaks" CTI vocabulary.
- **Head:** linear classifier over 49 labels, **sigmoid + binary cross-entropy** (multi-label:
  each label is an independent yes/no, unlike softmax which forces one class).
- **Training:** 4 epochs, lr 2e-5, weight decay 0.01, warmup 0.06, **max-len 128**.
- **4 GB VRAM fit:** **batch 8 × grad-accum 2** (effective batch 16), **fp16**. This is the RTX 3050
  Laptop constraint and why batches are small.
- **Loss variants explored:** plain BCE, **weighted-BCE** (up-weights positives to fight imbalance),
  focal. Phase 4 used weighted-BCE (0.458 micro).

**Q: Why sigmoid + BCE, not softmax?** Softmax assumes exactly one class per input. A sentence can
describe several techniques (e.g. PowerShell download = Command & Scripting **and** Ingress Tool
Transfer), so each label needs an independent probability → sigmoid + BCE.

---

## 6. Augmentation — the Phase 5 win

- Added **+21,941 training sentences** from **ATT&CK procedure examples** and TRAM single-label /
  bootstrap data (public data only; LLM-generated adversarial text is snapshotted and frozen).
- **Effect:** gives rare techniques more positive examples to learn from.
- **Result:** SecBERT + augmentation reaches **0.523 micro / 0.463 macro**, and cuts the number of
  techniques stuck at **F1 = 0 from 8 → 1**.

**Q: Did augmentation risk leakage?** No — augmentation is added to **training only**; evaluation is
always on the held-out TRAM folds, grouped by report.

---

## 7. Per-class thresholds (a key, defensible design choice)

- Sigmoid gives a probability per technique; a **threshold** turns it into a yes/no.
- A single global 0.5 is wrong under heavy imbalance. We tune **one threshold per technique** on the
  validation fold to maximise its F1. The deployed global fallback is **~0.295**.
- This is what lets rare techniques fire at all → part of the 8 → 1 reduction in F1 = 0 techniques.

**Q: Isn't per-class tuning overfitting?** Thresholds are tuned on **validation**, not test, and
evaluated on held-out folds — standard model-selection, not test-set peeking.

---

## 8. Headline results

| Method | micro-F1 | macro-F1 | P@5 |
|---|---|---|---|
| TF-IDF + LinearSVC (best baseline) | 0.492 ± 0.035 | 0.377 ± 0.044 | 0.862 |
| **SecBERT + augmentation (ours)** | **0.523 ± 0.029** | **0.463 ± 0.034** | **0.920** |

- **+0.031 micro-F1** and **+0.086 macro-F1** over the strongest baseline on identical folds.
- Bootstrap 95% CI for micro-F1 = **[0.507, 0.530]**.
- **Core claim met:** the fine-tuned domain encoder beats every baseline, with the biggest gain
  exactly where it's hardest — the rare classes (macro-F1).

---

## 9. Robustness — the Phase 6 red-team test

**Question tested:** if you reword a sentence without changing its meaning, does the model still
tag it? A keyword matcher should break; a semantic encoder should barely move.

- **Two rewrite tracks, both label-preserving** (the ATT&CK technique is unchanged):
  1. **Rule-based obfuscator** (`src/attack_tagger/redteam.py`): a **deterministic**, auditable
     pipeline — **synonym substitution, passivisation, euphemism, IOC defanging**. Deterministic so
     it scales to all positives and supports **per-transform ablation**.
  2. **LLM paraphrases** from **two independent generators** — **Claude** and a local
     **`llama3.2:3b` via promptfoo + ollama** — snapshotted and **frozen** in `data/raw/redteam/`
     (never regenerated live, for reproducibility).
- **Metric:** relative micro-F1 drop (lower = more robust).

| Rewrite track (scope) | Keyword | TF-IDF + SVC | **SecBERT (ours)** |
|---|---|---|---|
| Rule-based (single split) | −53% | −21% | **−12%** |
| LLM-ollama (single split) | −40% | −13% | **−7%** |
| LLM-Claude (single split) | −39% | −30% | **−21%** |

**Finding:** across every track and scope, SecBERT keeps the **highest absolute F1** and the
**smallest drop**; keyword matching collapses. A semantic encoder survives paraphrasing that breaks
surface matching — confirmed by **two independent paraphrasers plus a deterministic attack**.

**Q: Why both rule-based and LLM rewrites?** Rule-based = controlled, reproducible, ablatable.
LLM = natural, realistic paraphrases. Agreement across both (and two different LLMs) rules out an
artefact of any single rewrite method.

---

## 10. Deployment (Phase 7)

Pipeline: **report → sentence split → SecBERT → per-class thresholds → ranked techniques → export**.

- `scripts/train_final.py` → saves `models/secbert_final/` (HF weights + tokenizer + tuned
  thresholds + technique catalog).
- `src/attack_tagger/inference.py` → `tag_report()` (per-sentence techniques with confidences),
  `navigator_layer()` (ATT&CK Navigator JSON), `technique_scores()` (matrix heatmap).
- `scripts/serve_api.py` → FastAPI: `/predict` (returns per technique: id, name, tactics,
  description, score, tuned threshold), `/navigator`.
- `web/` → React + TypeScript + Tailwind + framer-motion UI: annotated report, ranked techniques,
  kill-chain timeline, ATT&CK matrix, technique detail drawer, Navigator/CSV export.

---

## 11. Limitations (name them before the examiner does)

- **Sibling confusion:** the model sometimes fires a closely related technique (e.g. **T1082 System
  Information Discovery** instead of **T1033 System Owner/User Discovery**) — both are discovery and
  share vocabulary.
- **Genuine misses** on a realistic test report: **T1562 Impair Defenses** ("disable endpoint
  security") and **T1204 User Execution** (the macro-enable step).
- **Granularity:** main techniques only (49-label space), not sub-techniques.
- **Cutoff:** techniques with < 10 examples are excluded — unavoidable with this corpus size.
- **Hardware:** 4 GB VRAM forces small batches and max-len 128 (long sentences are truncated).
- **A provided ATT&CK mapping is one annotation, not gold** — the model sometimes finds *correct*
  techniques a human annotation omitted (e.g. T1070 log deletion, T1071 HTTPS C2).

---

## 12. Reproducibility (rubric)

- Grouped 5-fold CV / 5 fixed seeds, mean ± std, bootstrap CIs — never a single best run.
- Config in `configs/default.yaml`; exact pins in `requirements-lock.txt`.
- Per-fold scores cached (`reports/*_scores.npz`) so threshold studies rerun without retraining.
- Red-team corpus **frozen** under `data/raw/redteam/`.
- 16/16 smoke/unit tests green; lint clean.

---

## 13. Rapid-fire Q&A

- **"Why SecBERT over plain BERT?"** Domain pre-training on security text → better CTI vocabulary;
  cheaper than pre-training from scratch.
- **"Why not a generative LLM to tag?"** Deterministic, reproducible, auditable, runs locally on
  4 GB; no per-call cost or API dependence; and it is directly comparable to the baselines.
- **"How is a sentence with no technique handled?"** All sigmoid outputs fall below threshold → no
  tag; ~79% of sentences are negatives.
- **"What is P@5?"** Of the top-5 highest-confidence techniques per item, the fraction that are
  correct — a ranking metric that ignores thresholding.
- **"Biggest risk to the result?"** Label noise and the small corpus; mitigated by grouped CV,
  multiple seeds, bootstrap CIs, and an independent robustness test.
