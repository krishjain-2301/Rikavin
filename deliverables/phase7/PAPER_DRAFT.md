# Mapping Cyber-Threat-Intelligence Reports to MITRE ATT&CK Techniques with a Fine-Tuned Security Language Model

> **STATUS: DRAFT / STARTING POINT.** This is a technical skeleton populated from the project's
> results (`RESULTS.md`) for the teammates to adapt into the final IEEE paper. Prose, framing,
> citations, author list and formatting are the paper team's to finalize. All numbers are from the
> shared evaluation harness (grouped 5-fold CV, mean ± std).

---

## Abstract

Cyber-threat-intelligence (CTI) reports describe adversary behaviour in free text, which analysts
manually map to the MITRE ATT&CK knowledge base. We present an automated, multi-label classifier
that maps each sentence of a CTI report to the ATT&CK techniques it describes. We fine-tune a
security-domain language model (SecBERT) over a 49-technique label space drawn from the MITRE TRAM
corpus, address extreme class imbalance with targeted data augmentation and per-class decision
thresholds, and evaluate every method through a single harness using report-grouped 5-fold
cross-validation. Our model attains **0.523 micro-F1 / 0.463 macro-F1**, beating the strongest
classical baseline (TF-IDF + LinearSVC, 0.492 / 0.377) by **+0.031 / +0.086** and reducing the
number of techniques with zero F1 from eight to one. A red-team robustness study using a
deterministic obfuscator and natural paraphrases from two independent language models shows the
semantic encoder degrades the least under meaning-preserving rewrites that collapse keyword matching.

**Index terms —** threat intelligence, MITRE ATT&CK, multi-label text classification, transformers,
SecBERT, robustness, adversarial paraphrasing.

---

## I. Introduction

Mapping CTI reports to ATT&CK is labour-intensive and inconsistent across analysts. Automating the
mapping enables faster triage, consistent coverage analysis, and a direct bridge to detection
engineering. We frame the task as **multi-label sentence classification**: a sentence may describe
zero, one, or several techniques. Contributions:

1. A fine-tuned security-domain encoder for sentence-level ATT&CK tagging over 49 techniques.
2. An imbalance treatment combining procedure-example **augmentation** and **per-class thresholds**.
3. A **single shared evaluation harness** (report-grouped 5-fold CV, bootstrap CIs) used for all
   methods, including two strong baselines.
4. A **red-team robustness** protocol with a deterministic obfuscator and paraphrases from two
   independent LLMs, all frozen for reproducibility.
5. A deployable pipeline: CLI, FastAPI service, ATT&CK Navigator export, and a web UI.

## II. Related Work

(Teammates to expand with citations.) Prior work on TTP extraction and ATT&CK mapping spans
keyword/rule systems, TF-IDF + linear models, sentence-embedding retrieval (e.g., SBERT), and
transformer classifiers; MITRE TRAM provides an annotated corpus. We differentiate by combining a
security-domain encoder, imbalance-aware thresholds, a strictly shared evaluation, and an explicit
robustness study.

## III. Dataset

We use the MITRE **TRAM** multi-label corpus: **19,131 sentences** from **151 reports**. After a
**≥ 10-example cutoff**, the label space is **49 techniques**. About **21%** of sentences carry at
least one technique; each technique fires on only ~1–2% of sentences, giving extreme class
imbalance. To prevent leakage, all splits are **grouped by source report**, so no report appears in
both training and test. For augmentation we add **+21,941** training sentences from ATT&CK procedure
examples and TRAM single-label/bootstrap data (training only).

## IV. Method

**Encoder.** We fine-tune `jackaduma/SecBERT`, a BERT pre-trained on security text, with a linear
multi-label head and **sigmoid + binary cross-entropy** loss (each technique is an independent
decision). We also study weighted-BCE and focal variants.

**Imbalance treatment.** (i) Procedure-example augmentation increases positive coverage for rare
techniques. (ii) A **per-class decision threshold**, tuned on validation to maximise per-technique
F1, replaces a single global cut-off (global fallback ≈ 0.295).

**Inference.** A CTI-aware splitter segments the report into sentences; the encoder scores all 49
techniques per sentence; thresholds select detections; results are ranked by confidence, grouped by
tactic, and exported as an ATT&CK Navigator layer.

## V. Experimental Setup

All methods are scored by one harness using **report-grouped 5-fold cross-validation** (and five
fixed seeds), reported as **mean ± std**, with **1,000-sample bootstrap** 95% CIs. Metrics:
micro-F1, macro-F1, Precision@5. Training: 4 epochs, lr 2e-5, weight decay 0.01, warmup 0.06,
max-len 128, effective batch 16 (batch 8 × grad-accum 2), fp16, on a single 4 GB RTX 3050 Laptop GPU.
Baselines: keyword matching, zero-shot SBERT retrieval, TF-IDF + LogReg, and TF-IDF + LinearSVC.

## VI. Results

**TABLE I — Main comparison (grouped 5-fold CV).**

| Method | micro-F1 | macro-F1 | P@5 |
|---|---|---|---|
| Keyword matching | 0.134 ± 0.017 | 0.127 ± 0.029 | 0.148 |
| SBERT retrieval (zero-shot) | 0.131 ± 0.020 | 0.133 ± 0.024 | 0.644 |
| SecBERT v1 (weighted-BCE) | 0.458 ± 0.026 | 0.320 ± 0.045 | 0.839 |
| TF-IDF + LogReg | 0.487 ± 0.032 | 0.364 ± 0.028 | 0.881 |
| TF-IDF + LinearSVC | 0.492 ± 0.035 | 0.377 ± 0.044 | 0.862 |
| **SecBERT + augmentation (ours)** | **0.523 ± 0.029** | **0.463 ± 0.034** | **0.920** |

Our model beats the strongest baseline by **+0.031 micro-F1** and **+0.086 macro-F1** on identical
folds (micro-F1 95% CI [0.507, 0.530]) and cuts techniques with F1 = 0 from **8 → 1**. The largest
gain is in macro-F1, i.e., on the rare classes that imbalance makes hardest.

## VII. Robustness under Adversarial Rewrite

We test meaning-preserving rewrites on the same held-out positive sentences, scored with the same
weights and thresholds. Rewrites: a **deterministic obfuscator** (synonym substitution,
passivisation, euphemism, IOC defanging) and **natural paraphrases** from two independent generators
(Claude and local `llama3.2:3b` via promptfoo + ollama), all frozen on disk. Metric: relative
micro-F1 drop (lower = more robust).

**TABLE II — Relative micro-F1 drop under rewrite.**

| Rewrite track (scope) | Keyword | TF-IDF + SVC | **SecBERT (ours)** |
|---|---|---|---|
| Rule-based (single split) | −53% | −21% | **−12%** |
| Rule-based (5-fold CV) | −41% | −16% | **−12%** |
| LLM — Claude (single split) | −39% | −30% | **−21%** |
| LLM — ollama (single split) | −40% | −13% | **−7%** |
| LLM — ollama (5-fold CV) | −16% | −9% | **−8%** |

Across every track and scope, the semantic encoder retains the highest absolute F1 and the smallest
drop, while keyword matching collapses — evidence that a meaning-based model survives paraphrasing
that defeats surface matching.

## VIII. Deployment

The trained model, tuned thresholds and technique catalog are saved as a deployable artifact. A
FastAPI service exposes `/predict` (per technique: id, name, tactics, description, confidence, tuned
threshold) and `/navigator` (ATT&CK Navigator layer). A React/TypeScript front end provides an
annotated report, ranked techniques, a kill-chain timeline, an ATT&CK-matrix view, an explainable
per-technique detail panel (confidence vs threshold + MITRE description), and Navigator/CSV export.

## IX. Limitations

Predictions are at main-technique granularity (not sub-techniques); techniques with fewer than ten
examples are excluded; 4 GB VRAM constrains batch size and sequence length; and the model can confuse
closely related sibling techniques (e.g., System Information vs System Owner/User Discovery). A
single human ATT&CK mapping is an imperfect reference — the model sometimes surfaces correct
techniques omitted from such annotations.

## X. Conclusion

A fine-tuned security-domain encoder, with augmentation and per-class thresholds and measured through
a strictly shared, leakage-controlled harness, beats strong classical baselines on sentence-level
ATT&CK mapping — most on the rare classes — and is the most robust method under meaning-preserving
adversarial rewrites. The system is packaged as a reproducible, locally-run tool.

## References

[Teammates to complete: MITRE ATT&CK; MITRE TRAM; SecBERT; BERT; SBERT; scikit-learn; related
TTP-extraction papers; promptfoo; ollama.]
