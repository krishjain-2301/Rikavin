# ATT&CK Tagger — front end

Custom web UI for the Rikavin Topic 20 ATT&CK technique tagger. Paste a threat report and the
fine-tuned SecBERT model maps each sentence to MITRE ATT&CK techniques — with an annotated report,
a ranked technique list, a kill-chain timeline, an ATT&CK-matrix view, a technique detail drawer,
and ATT&CK Navigator-layer / CSV export. The page also documents the model: live headline metrics,
a method-comparison + robustness chart, the methodology pipeline, and the TRAM dataset.

**Design:** a dark, editorial, monochrome theme (huge tight display type, JetBrains Mono
micro-labels, a single warm accent reserved for confidence/heat) with framer-motion transitions
(scroll reveals, animated tabs, count-ups, a slide-in drawer).

**Stack:** Vite + React + TypeScript + Tailwind CSS + framer-motion (frontend) talking to a FastAPI
backend (`scripts/serve_api.py`) that serves the local SecBERT model.

## Run (two terminals)

1. **Backend** (from the repo root, in the project virtualenv):
   ```bash
   .venv/Scripts/python scripts/serve_api.py      # http://127.0.0.1:8000  (docs at /docs)
   ```
   Needs a trained model at `models/secbert_final/` — produce it with
   `.venv/Scripts/python scripts/train_final.py`.

2. **Frontend** (from `web/`):
   ```bash
   npm install      # first time only
   npm run dev      # http://localhost:5173
   ```
   The dev server proxies `/api/*` to the backend on port 8000 (see `vite.config.ts`), so no CORS
   setup is needed. For a production bundle: `npm run build` (outputs `web/dist/`), optionally
   setting `VITE_API_BASE` to point at a remote backend.

## What the UI shows

**Analyze** — paste a report, upload a `.txt`/`.md`, or pick an example preset (Intrusion,
Ransomware, Phishing, Silent Harvest). A summary band shows sentence/technique/tactic counts and a
kill-chain coverage strip. Four result views:

- **Annotated report** — every sentence with the techniques that crossed their per-class threshold,
  chips coloured by confidence; a toggle reveals the below-threshold "next best" guesses.
- **Techniques** — all detected techniques ranked by confidence, with a confidence meter that marks
  each technique's tuned threshold, tactic tags, and a MITRE description preview.
- **Kill chain** — detected tactics down a timeline in kill-chain order (the attack story).
- **ATT&CK matrix** — detected techniques laid out by tactic (kill-chain order).

Click any technique (chip, card, matrix cell) to open a **detail drawer**: confidence vs its tuned
decision threshold, tactics, and the full MITRE ATT&CK description, with a link to attack.mitre.org.

**Export** — ATT&CK Navigator layer JSON (import at the official Navigator) and a CSV.

**Explainer sections** — Performance (method comparison + adversarial-robustness charts, from
`RESULTS.md`), Methodology (the report → sentences → SecBERT → thresholds → techniques pipeline),
and the MITRE TRAM dataset. Static metrics live in `src/results.ts`, transcribed from `RESULTS.md`.

The backend `/predict` returns, per technique: `id`, `name`, `tactics`, `description`, `score`, and
the tuned per-class `threshold` — everything the explanation/threshold views render.
