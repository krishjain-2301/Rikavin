"""Phase 5: build the augmentation training set -> data/processed/augment.parquet.

Run:  python scripts/build_augment.py
"""
from __future__ import annotations

import json
from collections import Counter

import pandas as pd

from attack_tagger.augment import build_augmentation
from attack_tagger.config import load_config, resolve_path


def main() -> int:
    cfg = load_config()
    raw = resolve_path(cfg, "data_raw")
    proc = resolve_path(cfg, "data_processed")

    df = pd.read_parquet(proc / "dataset.parquet")
    vocab = json.loads((proc / "label_vocab.json").read_text(encoding="utf-8"))
    label_space = [e["technique_id"] for e in vocab["labels"]]
    tram_sentences = set(df["sentence"])

    aug = build_augmentation(raw, label_space, tram_sentences)
    aug.to_parquet(proc / "augment.parquet", index=False)

    print(f"augmentation sentences: {len(aug)}")
    print("by source:", dict(Counter(aug["source"])))
    cnt = Counter(t for ls in aug["technique_ids"] for t in ls)
    base = Counter(t for ls in df[df["n_labels"] > 0]["technique_ids"] for t in ls)
    print(f"techniques covered: {len(cnt)}/{len(label_space)}")
    # which previously-rare techniques gain the most
    gains = sorted(label_space, key=lambda t: -cnt.get(t, 0))[:8]
    print("top augmented techniques (aug count | original count):")
    for t in gains:
        print(f"  {t}: +{cnt.get(t,0)}  (orig {base.get(t,0)})")
    print(f"written: {proc / 'augment.parquet'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
