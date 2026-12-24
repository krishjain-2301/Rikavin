"""Phase 5 data augmentation: extra LABELLED sentences to fix the rare-class long tail.

Three public sources, all mapped to our 49-technique label space (parent-collapsed):
  1. ATT&CK STIX procedure examples  -- the 'uses' relationship descriptions (real sightings).
  2. TRAM single_label.json          -- one technique per sentence.
  3. TRAM bootstrap-training-data    -- the classic TRAM bootstrap sentences.

These augment TRAINING ONLY (added to train folds inside the harness, never to val/test).
Augmented sentences that exactly match a TRAM sentence are dropped (no test leakage).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .attack_kb import _mitre_ext_id
from .data import clean_text

_CITATION = re.compile(r"\(Citation:.*?\)", re.S)
_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_CODE = re.compile(r"<code>(.*?)</code>", re.S)


def _strip_markup(s: str) -> str:
    s = _CITATION.sub(" ", s)
    s = _MD_LINK.sub(r"\1", s)
    s = _CODE.sub(r"\1", s)
    return clean_text(s)


def _first_sentences(text: str, max_chars: int = 300) -> str:
    """Keep the leading, most label-relevant portion of a procedure description."""
    text = text.strip()
    return text if len(text) <= max_chars else text[:max_chars].rsplit(" ", 1)[0]


def procedure_examples(stix_path: str | Path, label_set: set[str]) -> list[dict]:
    objs = json.load(open(stix_path, encoding="utf-8"))["objects"]
    ap = {o["id"]: _mitre_ext_id(o) for o in objs if o.get("type") == "attack-pattern"}
    rows = []
    for o in objs:
        if o.get("type") == "relationship" and o.get("relationship_type") == "uses":
            tid = ap.get(o.get("target_ref"))
            if not tid:
                continue
            parent = tid.split(".")[0]
            if parent not in label_set or not o.get("description"):
                continue
            text = _strip_markup(_first_sentences(o["description"]))
            if len(text) > 15:
                rows.append({"sentence": text, "technique_ids": [parent], "source": "attack_proc"})
    return rows


def single_label(path: str | Path, label_set: set[str]) -> list[dict]:
    data = json.load(open(path, encoding="utf-8"))
    rows = []
    for r in data:
        parent = (r.get("label") or "").split(".")[0]
        text = clean_text(r.get("text", ""))
        if parent in label_set and len(text) > 15:
            rows.append({"sentence": text, "technique_ids": [parent], "source": "single_label"})
    return rows


def bootstrap(path: str | Path, label_set: set[str]) -> list[dict]:
    data = json.load(open(path, encoding="utf-8"))
    rows = []
    for s in data.get("sentences", []):
        labs = sorted({m["attack_id"].split(".")[0] for m in s.get("mappings", [])
                       if m.get("attack_id", "").split(".")[0] in label_set})
        text = clean_text(s.get("text", ""))
        if labs and len(text) > 15:
            rows.append({"sentence": text, "technique_ids": labs, "source": "bootstrap"})
    return rows


def build_augmentation(raw_dir: Path, label_space: list[str], tram_sentences: set[str]) -> pd.DataFrame:
    """Collect all sources, drop sentences that collide with TRAM (leakage), dedupe."""
    label_set = set(label_space)
    rows = (
        procedure_examples(raw_dir / "attack" / "enterprise-attack-17.1.json", label_set)
        + single_label(raw_dir / "tram" / "single_label.json", label_set)
        + bootstrap(raw_dir / "tram" / "bootstrap-training-data.json", label_set)
    )
    df = pd.DataFrame(rows)
    df = df[~df["sentence"].isin(tram_sentences)]            # no overlap with TRAM (val/test safety)
    df["_key"] = df["sentence"].str.lower()
    df = df.drop_duplicates("_key").drop(columns="_key").reset_index(drop=True)
    return df
