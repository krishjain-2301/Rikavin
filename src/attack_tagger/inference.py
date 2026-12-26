"""Phase 7 inference: turn a raw threat report into ATT&CK technique tags.

Wraps a saved SecBERT tagger (models/secbert_final/) plus its tuned per-class thresholds and
the technique catalog, and exposes:
  - tag_report(text)       -> per-sentence predicted techniques with confidences
  - navigator_layer(preds) -> an ATT&CK Navigator layer (dict) ready to save as JSON
  - technique_scores(preds)-> max confidence per technique (for the matrix heatmap)

Used by scripts/predict.py (CLI) and scripts/serve_api.py (FastAPI backend for the web UI).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

# Sentence splitter: CTI prose has lots of IOCs, version numbers and abbreviations, so we split
# on end punctuation followed by whitespace+capital/quote, and also on hard newlines.
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[A-Z0-9])|\n{1,}")


def split_sentences(text: str) -> list[str]:
    parts = [s.strip() for s in _SPLIT.split(text or "") if s and s.strip()]
    # merge absurdly short fragments (e.g. "Fig. 3") into the next one to keep context
    out: list[str] = []
    for s in parts:
        if out and len(s.split()) <= 2:
            out[-1] = out[-1] + " " + s
        else:
            out.append(s)
    return out


class AttackTagger:
    def __init__(self, model_dir: str | Path, device: str | None = None):
        from .model import SecBertTagger

        self.dir = Path(model_dir)
        self.model = SecBertTagger.load(self.dir, device=device)
        self.label_space = self.model.label_space

        meta_thr = self.dir / "thresholds.json"
        if meta_thr.exists():
            thr = json.loads(meta_thr.read_text(encoding="utf-8"))
            self.thresholds = np.array([thr["per_class"].get(t, thr["global"])
                                        for t in self.label_space], dtype=float)
            self.global_threshold = float(thr["global"])
        else:
            self.thresholds = np.full(len(self.label_space), 0.5)
            self.global_threshold = 0.5

        # technique catalog (name + tactics) lives next to the processed data
        cat_path = self.dir / "technique_catalog.json"
        if not cat_path.exists():
            cat_path = Path("data/processed/technique_catalog.json")
        self.catalog = json.loads(cat_path.read_text(encoding="utf-8")) if cat_path.exists() else {}

    # ---- public API ----
    def tag_report(self, text: str, top_k: int = 3) -> list[dict]:
        """Return [{sentence, techniques:[{id,name,tactics,score,hit}]}] for each sentence."""
        sents = split_sentences(text)
        if not sents:
            return []
        scores = self.model.scores(sents)  # (n_sent, n_labels), sigmoid probabilities
        results = []
        for i, s in enumerate(sents):
            row = scores[i]
            hits = np.flatnonzero(row >= self.thresholds)
            # always surface the top_k by score so the UI has something even below threshold
            order = np.argsort(-row)
            shown = list(dict.fromkeys(list(hits) + list(order[:top_k])))
            techs = []
            for j in shown:
                tid = self.label_space[j]
                info = self.catalog.get(tid, {})
                techs.append({
                    "id": tid,
                    "name": info.get("name", tid),
                    "tactics": _tactics(info),
                    "description": (info.get("description") or "").strip(),
                    "threshold": round(float(self.thresholds[j]), 4),
                    "score": round(float(row[j]), 4),
                    "hit": bool(row[j] >= self.thresholds[j]),
                })
            techs.sort(key=lambda t: -t["score"])
            results.append({"sentence": s, "techniques": techs})
        return results

    def technique_scores(self, preds: list[dict]) -> dict[str, float]:
        """Max confidence per technique across all sentences (threshold-crossing hits only)."""
        agg: dict[str, float] = {}
        for p in preds:
            for t in p["techniques"]:
                if t["hit"]:
                    agg[t["id"]] = max(agg.get(t["id"], 0.0), t["score"])
        return dict(sorted(agg.items(), key=lambda kv: -kv[1]))

    def navigator_layer(self, preds: list[dict], name: str = "ATT&CK Tagger output") -> dict:
        """Build an ATT&CK Navigator (v4.5) layer colouring the detected techniques by confidence."""
        scores = self.technique_scores(preds)
        techniques = [{
            "techniqueID": tid,
            "score": round(sc * 100, 1),
            "color": _heat(sc),
            "comment": self.catalog.get(tid, {}).get("name", tid),
            "enabled": True,
        } for tid, sc in scores.items()]
        return {
            "name": name,
            "versions": {"layer": "4.5", "navigator": "4.9.1", "attack": "14"},
            "domain": "enterprise-attack",
            "description": "Techniques tagged by the Rikavin SecBERT ATT&CK tagger (Topic 20).",
            "sorting": 3,
            "hideDisabled": True,
            "techniques": techniques,
            "gradient": {"colors": ["#ffe5e5", "#ff6b6b", "#b30000"], "minValue": 0, "maxValue": 100},
            "legendItems": [],
            "showTacticRowBackground": True,
            "tacticRowBackground": "#1f2937",
        }


def _tactics(info: dict) -> list[str]:
    raw = info.get("tactic_ids", [])
    if isinstance(raw, str):
        try:
            raw = json.loads(raw.replace("'", '"'))
        except Exception:
            raw = [raw]
    return list(raw)


def _heat(score: float) -> str:
    """Red heat ramp for a 0..1 confidence."""
    score = max(0.0, min(1.0, score))
    lo, hi = (255, 229, 229), (179, 0, 0)
    rgb = tuple(int(lo[k] + (hi[k] - lo[k]) * score) for k in range(3))
    return "#{:02x}{:02x}{:02x}".format(*rgb)
