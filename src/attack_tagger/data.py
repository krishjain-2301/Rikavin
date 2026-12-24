"""Phase 1 data pipeline: TRAM multi-label -> one canonical, leakage-safe dataset.

Output columns (data/processed/dataset.parquet):
  sentence       cleaned sentence text
  report_id      source report (doc_title) -- the group key for leakage-safe splits
  technique_ids  list[str]  ATT&CK techniques in the label space ([] = negative)
  tactic_ids     list[str]  tactics derived from those techniques (via ATT&CK STIX)
  n_labels       int        len(technique_ids)
  split          'train' | 'val' | 'test'   (grouped by report)
  fold           0..n_folds-1               (grouped CV assignment, for mean+-std)
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.model_selection import GroupKFold, GroupShuffleSplit

from .attack_kb import load_attack

_WS = re.compile(r"\s+")


def clean_text(s: str) -> str:
    """Light, non-destructive cleaning: fix the \\ufffd replacement char, collapse whitespace."""
    return _WS.sub(" ", s.replace("\ufffd", " ")).strip()


def build_canonical(
    tram_path: str | Path,
    attack_path: str | Path,
    *,
    min_examples: int = 5,
    n_folds: int = 5,
    test_frac: float = 0.2,
    val_frac: float = 0.1,
    seed: int = 42,
    collapse_subtechniques: bool = True,
) -> tuple[pd.DataFrame, list[str], dict[str, Any]]:
    """Return (dataframe, label_space, attack_kb)."""
    with open(tram_path, encoding="utf-8") as fh:
        raw = json.load(fh)
    kb = load_attack(attack_path)
    techniques = kb["techniques"]

    # --- 1. normalise + dedupe on (report_id, sentence) ---
    rows, seen = [], set()
    for r in raw:
        text = clean_text(r.get("sentence", ""))
        if not text:
            continue
        report_id = (r.get("doc_title") or "").strip() or "UNKNOWN"
        labs = r.get("labels", []) or []
        if collapse_subtechniques:
            labs = [t.split(".")[0] for t in labs]
        labs = sorted(set(labs))
        key = (report_id, text)
        if key in seen:
            continue
        seen.add(key)
        rows.append({"sentence": text, "report_id": report_id, "technique_ids": labs})
    df = pd.DataFrame(rows)

    # --- 2. label space = techniques with >= min_examples occurrences ---
    counts = Counter(t for ls in df["technique_ids"] for t in ls)
    label_space = sorted(t for t, c in counts.items() if c >= min_examples)
    keep = set(label_space)
    df["technique_ids"] = df["technique_ids"].apply(lambda ls: [t for t in ls if t in keep])

    # --- 3. derive tactics from techniques (union) ---
    def tactics_for(ls: list[str]) -> list[str]:
        out: list[str] = []
        for t in ls:
            out += techniques.get(t, {}).get("tactic_ids", [])
        return sorted(set(x for x in out if x))

    df["tactic_ids"] = df["technique_ids"].apply(tactics_for)
    df["n_labels"] = df["technique_ids"].apply(len)

    # --- 4. leakage-safe splits: grouped by report_id ---
    groups = df["report_id"].to_numpy()
    tv_idx, test_idx = next(
        GroupShuffleSplit(n_splits=1, test_size=test_frac, random_state=seed).split(df, groups=groups)
    )
    inner = GroupShuffleSplit(
        n_splits=1, test_size=val_frac / (1.0 - test_frac), random_state=seed
    )
    tr_rel, val_rel = next(inner.split(df.iloc[tv_idx], groups=groups[tv_idx]))
    split = pd.Series("train", index=df.index)
    split.iloc[test_idx] = "test"
    split.iloc[tv_idx[val_rel]] = "val"
    df["split"] = split.to_numpy()

    # --- 5. grouped 5-fold CV over ALL data (used by the eval harness for mean+-std) ---
    fold = pd.Series(-1, index=df.index)
    for f, (_, vi) in enumerate(GroupKFold(n_splits=n_folds).split(df, groups=groups)):
        fold.iloc[vi] = f
    df["fold"] = fold.to_numpy()

    return df, label_space, kb


def assert_no_leakage(df: pd.DataFrame) -> None:
    """Every report must sit entirely in one split (no report spans train/val/test)."""
    spread = df.groupby("report_id")["split"].nunique()
    bad = spread[spread > 1]
    if len(bad):
        raise AssertionError(f"Report(s) leak across splits: {list(bad.index)[:5]}")
