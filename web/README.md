# ATT&CK Tagger — front end

Custom web UI for the Rikavin Topic 20 ATT&CK technique tagger. Paste a threat report and the
fine-tuned SecBERT model maps each sentence to MITRE ATT&CK techniques, with an annotated view,
a ranked technique list, an ATT&CK-matrix view, and ATT&CK Navigator-layer / CSV export.

**Stack:** Vite + React + TypeScript + Tailwind CSS (frontend) talking to a FastAPI backend
(`scripts/serve_api.py`) that serves the local SecBERT model.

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
- **Annotated report** — every sentence with the techniques that crossed their per-class
  threshold, chips coloured by confidence (click a chip to open the technique on attack.mitre.org).
- **Techniques** — all detected techniques ranked by confidence, with tactic badges.
- **ATT&CK matrix** — detected techniques laid out by tactic (kill-chain order).
- **Export** — ATT&CK Navigator layer JSON (import at the official Navigator) and a CSV.
