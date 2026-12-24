"""Re-evaluate threshold strategies from cached per-fold scores (no retraining).

Run:  python scripts/retune_thresholds.py reports/secbert_aug_scores.npz
      python scripts/retune_thresholds.py reports/secbert_aug_scores.npz --min-support 10 --shrink 0.4

Lets us tune per-class thresholds (support gate / shrinkage) in seconds instead of hours.
"""
from __future__ import annotations

import argparse

import numpy as np

from attack_tagger.evaluation import _bootstrap_ci, _summarize
from attack_tagger.metrics import best_threshold, best_threshold_per_class, compute_metrics


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("npz")
    ap.add_argument("--min-support", type=int, default=5)
    ap.add_argument("--shrink", type=float, default=0.25)
    ap.add_argument("--k", type=int, default=5)
    args = ap.parse_args()

    d = np.load(args.npz, allow_pickle=True)
    folds = sorted({int(key.split("_")[-1]) for key in d.files if key.startswith("test_scores_")})
    label_space = [str(x) for x in d["label_space"]]
    n_total = sum(len(d[f"test_idx_{f}"]) for f in folds)
    L = len(label_space)

    oof_true = np.zeros((n_total, L), dtype=int)
    oof_g = np.zeros((n_total, L), dtype=int)
    oof_pc = np.zeros((n_total, L), dtype=int)
    fm_g, fm_pc = [], []

    for f in folds:
        s_val, y_val = d[f"val_scores_{f}"], d[f"val_labels_{f}"]
        s_te, y_te = d[f"test_scores_{f}"], d[f"test_labels_{f}"]
        idx = d[f"test_idx_{f}"]
        gthr = best_threshold(y_val, s_val, "micro_f1")
        pcthr = best_threshold_per_class(y_val, s_val, default=gthr,
                                         min_support=args.min_support, shrink=args.shrink)
        yp_g = (s_te >= gthr).astype(int)
        yp_pc = (s_te >= pcthr).astype(int)
        fm_g.append(compute_metrics(y_te, yp_g, s_te, k=args.k))
        fm_pc.append(compute_metrics(y_te, yp_pc, s_te, k=args.k))
        oof_true[idx], oof_g[idx], oof_pc[idx] = y_te, yp_g, yp_pc

    sg, spc = _summarize(fm_g), _summarize(fm_pc)
    print(f"cached: {len(folds)} folds, {n_total} test sentences, {L} labels")
    print(f"min_support={args.min_support}  shrink={args.shrink}\n")
    for label, s in (("global thr", sg), ("per-class thr", spc)):
        print(f"{label:14}: micro {s['micro_f1']['mean']:.3f}+-{s['micro_f1']['std']:.3f}   "
              f"macro {s['macro_f1']['mean']:.3f}+-{s['macro_f1']['std']:.3f}   "
              f"P@5 {s['precision_at_5']['mean']:.3f}")
    ci = _bootstrap_ci(oof_true, oof_pc)
    print(f"per-class micro-F1 95% CI: [{ci['micro_f1_ci95'][0]:.3f}, {ci['micro_f1_ci95'][1]:.3f}]")
    print("baseline bar (TF-IDF+SVM): micro 0.492 / macro 0.377")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
