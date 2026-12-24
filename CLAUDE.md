# CLAUDE.md — working rules for this repo

Project: **Rikavin / Topic 20** — map threat-report sentences to MITRE ATT&CK techniques.
Owner: Krish (krishjain-2301). This is graded coursework with a viva, so Krish must be able
to explain every part.

## Hard rules
- **Attribution:** NEVER add Claude as a commit author/contributor. No `Co-Authored-By: Claude`
  trailer, no Claude attribution in PR descriptions. Commits are authored as Krish only.
- **Data hygiene:** never commit raw datasets, model checkpoints, or `.env`/secrets. The
  `data/`, `models/`, and `reports/figures/` contents are git-ignored (folders kept via `.gitkeep`).
- **Reproducibility (rubric):** every reported result uses 5-fold CV or the 5 seeds in
  `configs/default.yaml`, reported as **mean ± std** — never a single best run.
- **Baselines:** at least two (keyword matching + TF-IDF). All methods are scored through the
  one shared evaluation harness so comparisons are fair.
- **Public data only.** Snapshot any LLM-generated adversarial text into `data/raw/` and freeze
  it (never regenerate live) so experiments stay reproducible.

## Environment
- Python 3.12, virtualenv at `.venv/`. PyTorch is the **CUDA cu126** build installed from the
  PyTorch index (not PyPI). GPU: RTX 3050 Laptop, 4 GB VRAM → small batch + fp16.
- Config lives in `configs/default.yaml`; load it via `attack_tagger.config.load_config()`.

## Conventions
- src-layout package under `src/attack_tagger/`; runnable entry points in `scripts/`.
- Lint/format with `ruff`; tests with `pytest` (keep smoke tests green).
- Keep functions small and documented — Krish reviews and must understand all of it.
