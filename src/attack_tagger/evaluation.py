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

from .metrics import best_threshold, best_threshold_per_class, compute_metrics, to_multihot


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


def _oof_block(label_space, oof_true, oof_pred, fold_metrics):
    per_tech = f1_score(oof_true, oof_pred, average=None, zero_division=0)
    return {
        "folds": fold_metrics,
        "summary": _summarize(fold_metrics),
        "per_technique_f1": {label_space[i]: float(per_tech[i]) for i in range(len(label_space))},
        "oof_ci": _bootstrap_ci(oof_true, oof_pred),
    }


def run_cv(
    factory: Callable[[], object],
    df,
    label_space: list[str],
    *,
    k: int = 5,
    tune_threshold: bool = True,
    threshold_mode: str = "global",   # "global" | "per_class" | "both"
    extra_train=None,                  # DataFrame[sentence, technique_ids] added to TRAIN only
    cache_scores: str | None = None,   # if set, save per-fold val/test scores to this .npz
    verbose: bool = True,
) -> dict:
    """Grouped K-fold CV on the 'fold' column. extra_train augments training only (never val/test).

    When threshold_mode='both', evaluates one global threshold and per-class thresholds from the
    same trained model (no extra training) and returns both result blocks.
    """
    df = df.reset_index(drop=True)
    folds = sorted(int(f) for f in df["fold"].unique())
    n_labels = len(label_space)
    want_g = threshold_mode in ("global", "both")
    want_pc = threshold_mode in ("per_class", "both")

    oof_true = np.zeros((len(df), n_labels), dtype=int)
    oof_g = np.zeros((len(df), n_labels), dtype=int)
    oof_pc = np.zeros((len(df), n_labels), dtype=int)
    fm_g: list[dict] = []
    fm_pc: list[dict] = []

    aug_texts = list(extra_train["sentence"]) if extra_train is not None else []
    aug_labs = list(extra_train["technique_ids"]) if extra_train is not None else []
    cache: dict[str, np.ndarray] = {}

    for f in folds:
        val_f = folds[(folds.index(f) + 1) % len(folds)]
        test = df[df["fold"] == f]
        val = df[df["fold"] == val_f]
        train = df[(df["fold"] != f) & (df["fold"] != val_f)]

        model = factory()
        model.fit(train["sentence"].tolist() + aug_texts,
                  to_multihot(list(train["technique_ids"]) + aug_labs, label_space))

        Yte = to_multihot(test["technique_ids"].tolist(), label_space)
        idx = np.flatnonzero((df["fold"] == f).to_numpy())
        oof_true[idx] = Yte

        if hasattr(model, "scores") and tune_threshold:
            s_val = model.scores(val["sentence"].tolist())
            Yval = to_multihot(val["technique_ids"].tolist(), label_space)
            s_te = model.scores(test["sentence"].tolist())
            if cache_scores:
                cache[f"val_scores_{f}"] = s_val.astype("float32")
                cache[f"val_labels_{f}"] = Yval.astype("int8")
                cache[f"test_scores_{f}"] = s_te.astype("float32")
                cache[f"test_labels_{f}"] = Yte.astype("int8")
                cache[f"test_idx_{f}"] = idx
            gthr = best_threshold(Yval, s_val, "micro_f1")
            if want_g:
                yp = (s_te >= gthr).astype(int)
                fm_g.append({**compute_metrics(Yte, yp, s_te, k=k), "threshold": float(gthr)})
                oof_g[idx] = yp
            if want_pc:
                pc = best_threshold_per_class(Yval, s_val, default=gthr)
                yp = (s_te >= pc).astype(int)
                fm_pc.append(compute_metrics(Yte, yp, s_te, k=k))
                oof_pc[idx] = yp
        else:  # binary model (keyword) — single prediction
            yp, s_te = model.predict(test["sentence"].tolist())
            fm_g.append(compute_metrics(Yte, yp, s_te, k=k))
            oof_g[idx] = yp

        if verbose:
            shown = fm_pc[-1] if (want_pc and fm_pc) else fm_g[-1]
            print(f"  fold {f}: micro_f1={shown['micro_f1']:.3f}  macro_f1={shown['macro_f1']:.3f}")
        if hasattr(model, "free"):
            model.free()

    if cache_scores and cache:
        import os

        os.makedirs(os.path.dirname(cache_scores) or ".", exist_ok=True)
        np.savez_compressed(cache_scores, label_space=np.array(label_space), **cache)

    res = {}
    if fm_g:
        res.update(_oof_block(label_space, oof_true, oof_g, fm_g))
    if fm_pc:
        pc_block = _oof_block(label_space, oof_true, oof_pc, fm_pc)
        res.update({"summary_per_class": pc_block["summary"],
                    "folds_per_class": pc_block["folds"],
                    "per_technique_f1_per_class": pc_block["per_technique_f1"],
                    "oof_ci_per_class": pc_block["oof_ci"]})
        if not fm_g:  # per_class-only: expose as the primary summary too
            res.setdefault("summary", pc_block["summary"])
    return res
