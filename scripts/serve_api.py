"""Phase 7 backend: FastAPI service that the React frontend calls.

Endpoints:
  GET  /health                 -> {status, techniques, device}
  POST /predict  {text}        -> {sentences:[...], techniques:[...], tactics:[...]}
  POST /navigator {text}       -> ATT&CK Navigator layer JSON (as a download)

Run:  python scripts/serve_api.py            (http://127.0.0.1:8000, docs at /docs)
The model is loaded once at startup from models/secbert_final/.
"""
from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from attack_tagger.config import load_config, resolve_path
from attack_tagger.inference import AttackTagger

app = FastAPI(title="Rikavin ATT&CK Tagger API", version="1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

_TAGGER: AttackTagger | None = None


def tagger() -> AttackTagger:
    global _TAGGER
    if _TAGGER is None:
        cfg = load_config()
        model_dir = resolve_path(cfg, "models") / "secbert_final"
        if not (model_dir / "tagger_meta.json").exists():
            raise RuntimeError(f"no trained model at {model_dir}; run scripts/train_final.py first")
        _TAGGER = AttackTagger(model_dir)
    return _TAGGER


class Req(BaseModel):
    text: str


@app.get("/health")
def health():
    try:
        t = tagger()
        return {"status": "ok", "techniques": len(t.label_space), "device": t.model.device}
    except Exception as e:  # noqa: BLE001
        return JSONResponse(status_code=503, content={"status": "model-not-ready", "detail": str(e)})


@app.post("/predict")
def predict(req: Req):
    t = tagger()
    preds = t.tag_report(req.text)
    scores = t.technique_scores(preds)
    # per-class decision threshold for each label, so the UI can show "confidence vs threshold"
    thr_by_id = {lab: float(t.thresholds[i]) for i, lab in enumerate(t.label_space)}

    def _enrich(tid: str, sc: float) -> dict:
        info = t.catalog.get(tid, {})
        return {
            "id": tid,
            "name": info.get("name", tid),
            "tactics": _tactics(info),
            "description": (info.get("description") or "").strip(),
            "threshold": round(thr_by_id.get(tid, t.global_threshold), 4),
            "score": round(sc, 4),
        }

    # group the detected techniques by tactic for the UI's matrix view
    tactics: dict[str, list] = {}
    for tid, sc in scores.items():
        for tac in _tactics(t.catalog.get(tid, {})):
            tactics.setdefault(tac, []).append(_enrich(tid, sc))
    techniques = [_enrich(tid, sc) for tid, sc in scores.items()]
    return {
        "n_sentences": len(preds),
        "sentences": preds,
        "techniques": techniques,
        "tactics": [{"id": k, "techniques": v} for k, v in tactics.items()],
        "global_threshold": round(t.global_threshold, 4),
    }


@app.post("/navigator")
def navigator(req: Req):
    t = tagger()
    preds = t.tag_report(req.text)
    layer = t.navigator_layer(preds)
    return JSONResponse(content=layer, headers={
        "Content-Disposition": 'attachment; filename="attack_layer.json"'})


def _tactics(info: dict):
    raw = info.get("tactic_ids", [])
    if isinstance(raw, str):
        try:
            raw = json.loads(raw.replace("'", '"'))
        except Exception:
            raw = [raw]
    return list(raw)


if __name__ == "__main__":
    import uvicorn

    # warm the model before serving so the first request is fast
    try:
        tagger()
        print("model loaded.")
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: {e}")
    uvicorn.run(app, host="127.0.0.1", port=8000)
