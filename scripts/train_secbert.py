"""Phase 4 entry point: fine-tune SecBERT and evaluate it in the Phase 3 harness.

Quick GPU sanity run (1 fold, few epochs):
    python scripts/train_secbert.py --sanity --epochs 2
Full 5-fold grouped CV (the Phase 4 deliverable):
    python scripts/train_secbert.py --epochs 4
Options:  --encoder <hf_id>  --loss {bce,weighted_bce,focal}  --batch-size N
"""
from __future__ import annotations

import argparse
import json
import time

import pandas as pd

from attack_tagger.config import load_config, resolve_path
from attack_tagger.evaluation import run_cv
from attack_tagger.metrics import best_threshold, compute_metrics, to_multihot
from attack_tagger.model import SecBertTagger
from attack_tagger.utils import get_device, set_seed


def load_all(cfg):
    proc = resolve_path(cfg, "data_processed")
    df = pd.read_parquet(proc / "dataset.parquet")
    vocab = json.loads((proc / "label_vocab.json").read_text(encoding="utf-8"))
    label_space = [e["technique_id"] for e in vocab["labels"]]
    return df, label_space


def make_factory(cfg, label_space, args, device):
    return lambda: SecBertTagger(
        label_space,
        encoder=args.encoder or cfg["model"]["encoder"],
        max_length=cfg["model"]["max_length"],
        batch_size=args.batch_size or cfg["model"]["batch_size"],
        grad_accum=cfg["model"]["grad_accum_steps"],
        epochs=args.epochs or cfg["train"]["epochs"],
        lr=cfg["train"]["lr"],
        weight_decay=cfg["train"]["weight_decay"],
        warmup_ratio=cfg["train"]["warmup_ratio"],
        fp16=cfg["model"]["fp16"],
        device=device,
        loss=args.loss,
        seed=cfg["project"]["seed"],
    )


def sanity(cfg, df, label_space, args, device):
    """Train on folds 2-4, tune threshold on fold 1, test on fold 0. Fast signal."""
    import torch

    test = df[df["fold"] == 0]
    val = df[df["fold"] == 1]
    train = df[(df["fold"] != 0) & (df["fold"] != 1)]
    print(f"sanity: train {len(train)} / val {len(val)} / test {len(test)}  on {device}")

    model = make_factory(cfg, label_space, args, device)()
    t0 = time.time()
    model.fit(train["sentence"].tolist(), to_multihot(train["technique_ids"].tolist(), label_space))
    train_s = time.time() - t0

    s_val = model.scores(val["sentence"].tolist())
    thr = best_threshold(to_multihot(val["technique_ids"].tolist(), label_space), s_val, "micro_f1")
    y_pred, y_score = model.predict(test["sentence"].tolist(), threshold=thr)
    m = compute_metrics(to_multihot(test["technique_ids"].tolist(), label_space), y_pred, y_score, k=5)

    print("\n=== SANITY (fold 0) ===")
    print(f"train time : {train_s:.0f}s   threshold={thr:.3f}")
    if device == "cuda":
        print(f"peak VRAM  : {torch.cuda.max_memory_allocated()/1024**3:.2f} GB")
    print(f"micro-F1   : {m['micro_f1']:.3f}   macro-F1: {m['macro_f1']:.3f}   P@5: {m['precision_at_5']:.3f}")
    print("baseline bar (TF-IDF+SVM, full CV): micro 0.492 / macro 0.377")
    return 0


def full(cfg, df, label_space, args, device):
    reports = resolve_path(cfg, "reports")
    proc = resolve_path(cfg, "data_processed")
    extra = None
    if args.augment:
        extra = pd.read_parquet(proc / "augment.parquet")
        print(f"augmentation: +{len(extra)} training sentences")
    print(f"Full 5-fold CV on {device} (encoder={args.encoder or cfg['model']['encoder']}, "
          f"epochs={args.epochs or cfg['train']['epochs']}, loss={args.loss}, "
          f"threshold={args.threshold_mode}, augment={args.augment})")
    tag = args.tag or "secbert"
    cache = str(resolve_path(cfg, "reports") / f"{tag}_scores.npz") if args.cache_scores else None
    t0 = time.time()
    res = run_cv(make_factory(cfg, label_space, args, device), df, label_space, k=5,
                 threshold_mode=args.threshold_mode, extra_train=extra, cache_scores=cache)
    res["_meta"] = {"encoder": args.encoder or cfg["model"]["encoder"],
                    "epochs": args.epochs or cfg["train"]["epochs"], "loss": args.loss,
                    "augment": args.augment, "threshold_mode": args.threshold_mode,
                    "minutes": round((time.time() - t0) / 60, 1)}
    (reports / f"{tag}_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

    def show(label, s):
        print(f"{label:16}: micro-F1 {s['micro_f1']['mean']:.3f} +- {s['micro_f1']['std']:.3f}   "
              f"macro-F1 {s['macro_f1']['mean']:.3f} +- {s['macro_f1']['std']:.3f}   "
              f"P@5 {s['precision_at_5']['mean']:.3f}")
    print(f"\n=== {tag} 5-fold CV (ran {res['_meta']['minutes']} min) ===")
    if "summary" in res:
        show("global thr", res["summary"])
    if "summary_per_class" in res:
        show("per-class thr", res["summary_per_class"])
    print("baseline bar (TF-IDF+SVM): micro 0.492 / macro 0.377")
    print(f"-> reports/{tag}_results.json")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sanity", action="store_true")
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=None)
    ap.add_argument("--encoder", type=str, default=None)
    ap.add_argument("--loss", type=str, default="bce", choices=["bce", "weighted_bce", "focal"])
    ap.add_argument("--augment", action="store_true", help="add data/processed/augment.parquet to training")
    ap.add_argument("--threshold-mode", type=str, default="global",
                    choices=["global", "per_class", "both"])
    ap.add_argument("--cache-scores", action="store_true",
                    help="save per-fold val/test scores for offline threshold retuning")
    ap.add_argument("--tag", type=str, default=None, help="output filename tag (full mode)")
    args = ap.parse_args()

    cfg = load_config()
    set_seed(cfg["project"]["seed"])
    device = get_device()
    if device != "cuda":
        print("WARNING: CUDA not available - training will be very slow on CPU.")
    df, label_space = load_all(cfg)
    return sanity(cfg, df, label_space, args, device) if args.sanity else full(cfg, df, label_space, args, device)


if __name__ == "__main__":
    raise SystemExit(main())
