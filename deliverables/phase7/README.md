# Phase 7 — Deliverables

Phase 7 (deployable model, demo, and write-up materials) for the ATT&CK-tagger project. This folder
consolidates everything produced in Phase 7. Phases 0–6 (dataset, baselines, shared harness, SecBERT,
augmentation, red-team robustness) are complete and documented in `RESULTS.md` and `docs/`.

## Contents

| File | What it is |
|---|---|
| [`VIVA_PREP.md`](VIVA_PREP.md) | Complete, question-by-question guide to every part of the project — grounded in the real config and harness numbers. Read this to defend the work in the viva. |
| [`PAPER_DRAFT.md`](PAPER_DRAFT.md) | IEEE-style paper **draft / skeleton** populated from `RESULTS.md`. A starting point for the paper team to finalize (final text, citations and formatting are theirs). |
| [`demo/attack-tagger-demo.mp4`](demo/attack-tagger-demo.mp4) | ~62s launch/demo video of the web app (1920×1080, music, no voiceover). Product-focused — no personal/course/repo identifiers. |
| [`demo/attack-tagger-demo-poster.jpg`](demo/attack-tagger-demo-poster.jpg) | Poster still for the video (custom thumbnail for YouTube/LinkedIn/etc.). |
| [`demo/share-copy.txt`](demo/share-copy.txt) | Ready-to-post caption for the demo video. |

> The video source project (editable composition) lives in `brag-output/` at the repo root
> (git-ignored). Re-render with: `cd brag-output/composition && npx hyperframes render --quality high --output ../brag.mp4`.

## The result in one line

A fine-tuned **SecBERT** maps each sentence of a threat report to **MITRE ATT&CK** techniques
(multi-label, 49 techniques, per-class thresholds). It beats every baseline — **0.523 micro-F1 /
0.463 macro-F1** vs TF-IDF+LinearSVC's 0.492 / 0.377 — and is the most robust method under
adversarial paraphrasing.

## Run the live demo (real model)

```bash
# 1. Backend (repo root, project venv) — serves models/secbert_final/
.venv/Scripts/python scripts/serve_api.py        # http://127.0.0.1:8000  (docs at /docs)

# 2. Frontend (web/)
cd web && npm install && npm run dev              # http://localhost:5173
```

Paste a report (or pick an example preset incl. "Silent Harvest"), Analyse, and explore the
annotated report, techniques, kill-chain timeline, ATT&CK matrix, and the per-technique detail
drawer. Export an ATT&CK Navigator layer or CSV.

## Phase 7 checklist

- [x] Deployable model artifact — `models/secbert_final/` (weights + tokenizer + tuned thresholds + catalog), via `scripts/train_final.py`
- [x] Inference layer — `src/attack_tagger/inference.py` (tagging + Navigator layer + heatmap)
- [x] CLI — `scripts/predict.py`
- [x] API — `scripts/serve_api.py` (FastAPI `/predict`, `/navigator`; returns description + tactics + per-class threshold)
- [x] Web UI — `web/` (React + TS + Tailwind + framer-motion; annotated / techniques / kill-chain / matrix / detail drawer / export)
- [x] End-to-end validation against the live model (CUDA) incl. a full realistic APT report
- [x] Demo video + poster + share copy (`demo/`)
- [x] Viva preparation guide (`VIVA_PREP.md`)
- [x] IEEE paper draft for the paper team (`PAPER_DRAFT.md`)
- [ ] Final IEEE paper text — owned by the paper team (teammates), building on `PAPER_DRAFT.md`
- [ ] (Optional, not required) encoder ablation (DistilBERT/RoBERTa), confidence calibration
