"""Phase 7: train ONE deployable SecBERT on (almost) all data and save it for the demo/app.

Trains on folds 0-3 plus the frozen augmentation, tunes global + per-class thresholds on the
held-out fold 4, and writes everything the inference wrapper needs into models/secbert_final/:
  config.json / model.safetensors / tokenizer*  (HF)
  tagger_meta.json     (label space, max_length)
  thresholds.json      ({"global": .., "per_class": {tid: thr}})
  technique_catalog.json (copied so the app is self-contained)

Run (after the robustness run frees the GPU):  python scripts/train_final.py
"""
from __future__ import annotations

import json
import shutil
import time

import pandas as pd

from attack_tagger.config import load_config, resolve_path
from attack_tagger.metrics import best_threshold, best_threshold_per_class, to_multihot
from attack_tagger.model import SecBertTagger
from attack_tagger.utils import get_device, set_seed


def main() -> int:
    cfg = load_config()
    set_seed(cfg["project"]["seed"])
    device = get_device()
    if device != "cuda":
        print("WARNING: training on CPU will be slow.")

    proc = resolve_path(cfg, "data_processed")
    out = resolve_path(cfg, "models") / "secbert_final"

    df = pd.read_parquet(proc / "dataset.parquet")
    vocab = json.loads((proc / "label_vocab.json").read_text(encoding="utf-8"))
    label_space = [e["technique_id"] for e in vocab["labels"]]
    augment = pd.read_parquet(proc / "augment.parquet")

    val_fold = 4
    train = df[df["fold"] != val_fold]
    val = df[df["fold"] == val_fold]
    print(f"train {len(train)} (+{len(augment)} aug) | val {len(val)} | {len(label_space)} techniques | {device}")

    model = SecBertTagger(
        label_space, encoder=cfg["model"]["encoder"], max_length=cfg["model"]["max_length"],
        batch_size=cfg["model"]["batch_size"], grad_accum=cfg["model"]["grad_accum_steps"],
        epochs=cfg["train"]["epochs"], lr=cfg["train"]["lr"],
        weight_decay=cfg["train"]["weight_decay"], warmup_ratio=cfg["train"]["warmup_ratio"],
        fp16=cfg["model"]["fp16"], device=device, loss="bce", seed=cfg["project"]["seed"])

    tr_texts = train["sentence"].tolist() + list(augment["sentence"])
    tr_Y = to_multihot(train["technique_ids"].tolist() + list(augment["technique_ids"]), label_space)
    t0 = time.time()
    model.fit(tr_texts, tr_Y)
    print(f"trained in {(time.time()-t0)/60:.1f} min")

    # thresholds on the held-out val fold
    s_val = model.scores(val["sentence"].tolist())
    Yval = to_multihot(val["technique_ids"].tolist(), label_space)
    gthr = float(best_threshold(Yval, s_val, "micro_f1"))
    pc = best_threshold_per_class(Yval, s_val, default=gthr)
    thresholds = {"global": gthr,
                  "per_class": {label_space[i]: float(pc[i]) for i in range(len(label_space))}}

    model.save(out)
    (out / "thresholds.json").write_text(json.dumps(thresholds, indent=2), encoding="utf-8")
    shutil.copy(proc / "technique_catalog.json", out / "technique_catalog.json")
    print(f"saved deployable model -> {out}  (global threshold {gthr:.3f})")

    # quick self-check: reload and tag a sample sentence
    from attack_tagger.inference import AttackTagger
    tagger = AttackTagger(out, device=device)
    demo = tagger.tag_report("The malware uses PowerShell to download a payload and "
                             "establishes persistence via a scheduled task.")
    for p in demo:
        hits = [f"{t['id']}({t['score']:.2f})" for t in p["techniques"] if t["hit"]]
        print("  ", p["sentence"][:70], "->", hits or "(no hit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
