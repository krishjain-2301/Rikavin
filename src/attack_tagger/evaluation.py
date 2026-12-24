"""Phase 3 evaluation harness: grouped 5-fold cross-validation with mean +/- std.

Any model with .fit(texts, Y) and .predict(texts[, threshold]) -> (Y_pred, Y_score)
plugs in (the Phase 2 baselines, and the Phase 4 SecBERT model). For each outer fold:
  - that fold is the TEST set,
  - the next fold (cyclically) is the VALIDATION set for threshold tuning,
  - the remaining folds are TRAIN.
This keeps threshold tuning off the test data and preserves the report-grouped,
leakage-safe structure built in Phase 1. Every sentence is predicted exactly once
(out-of-fold), which also gives clean per-technique F1 and bootstrap CIs.
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np
from sklearn.metrics import f1_score

from .metrics import best_threshold, compute_metrics, to_multihot


def _summarize(fold_metrics: list[dict]) -> dict[str, dict[str, float]]:
    keys = [k for k in fold_metrics[0] if all(k in fm for fm in fold_metrics)]
    out = {}
    for k in keys:
        vals = np.array([fm[k] for fm in fold_metrics], dtype=float)
        out[k] = {"mean": float(vals.mean()), "std": float(vals.std(ddof=0))}
    return out


def _bootstrap_ci(y_true, y_pred, n: int = 1000, seed: int = 42) -> dict[str, list[float]]:
    rng = np.random.default_rng(seed)
    N = y_true.shape[0]
    micro, macro = [], []
    for _ in range(n):
        idx = rng.integers(0, N, N)
        micro.append(f1_score(y_true[idx], y_pred[idx], average="micro", zero_division=0))
        macro.append(f1_score(y_true[idx], y_pred[idx], average="macro", zero_division=0))
    return {
        "micro_f1_ci95": [float(np.percentile(micro, 2.5)), float(np.percentile(micro, 97.5))],
        "macro_f1_ci95": [float(np.percentile(macro, 2.5)), float(np.percentile(macro, 97.5))],
    }


def run_cv(
    factory: Callable[[], object],
    df,
    label_space: list[str],
    *,
    k: int = 5,
    tune_threshold: bool = True,
    verbose: bool = True,
) -> dict:
    """Run grouped K-fold CV using the precomputed 'fold' column. Returns metrics + OOF analysis."""
    df = df.reset_index(drop=True)
    folds = sorted(int(f) for f in df["fold"].unique())
    n_labels = len(label_space)
    oof_true = np.zeros((len(df), n_labels), dtype=int)
    oof_pred = np.zeros((len(df), n_labels), dtype=int)
    fold_metrics: list[dict] = []

    for f in folds:
        val_f = folds[(folds.index(f) + 1) % len(folds)]
        test = df[df["fold"] == f]
        val = df[df["fold"] == val_f]
        train = df[(df["fold"] != f) & (df["fold"] != val_f)]

        model = factory()
        model.fit(train["sentence"].tolist(), to_multihot(train["technique_ids"].tolist(), label_space))

        thr = None
        if tune_threshold and hasattr(model, "scores"):
            s_val = model.scores(val["sentence"].tolist())
            Yval = to_multihot(val["technique_ids"].tolist(), label_space)
            thr = best_threshold(Yval, s_val, "micro_f1")

        kw = {"threshold": thr} if thr is not None else {}
        y_pred, y_score = model.predict(test["sentence"].tolist(), **kw)
        Yte = to_multihot(test["technique_ids"].tolist(), label_space)

        m = compute_metrics(Yte, y_pred, y_score, k=k)
        if thr is not None:
            m["threshold"] = float(thr)
        fold_metrics.append(m)

        idx = np.flatnonzero((df["fold"] == f).to_numpy())
        oof_true[idx] = Yte
        oof_pred[idx] = y_pred
        if verbose:
            print(f"  fold {f}: micro_f1={m['micro_f1']:.3f}  macro_f1={m['macro_f1']:.3f}")
        if hasattr(model, "free"):  # release GPU memory between folds (small-VRAM models)
            model.free()

    per_tech = f1_score(oof_true, oof_pred, average=None, zero_division=0)
    return {
        "folds": fold_metrics,
        "summary": _summarize(fold_metrics),
        "per_technique_f1": {label_space[i]: float(per_tech[i]) for i in range(n_labels)},
        "oof_ci": _bootstrap_ci(oof_true, oof_pred),
    }
