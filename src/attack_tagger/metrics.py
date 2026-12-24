"""Shared multi-label metrics so every method (baselines and SecBERT) is compared identically.

Primary metrics (computed over ALL sentences, including negatives, so false positives count):
  micro_f1, macro_f1  -- micro = global, macro = unweighted mean over the 49 techniques
  micro/macro precision & recall
  precision_at_k      -- ranking quality on sentences that have >=1 true technique
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import f1_score, precision_score, recall_score


def to_multihot(label_lists: list[list[str]], label_space: list[str]) -> np.ndarray:
    """Convert a list of technique-id lists into a 0/1 matrix (n_sentences x n_labels)."""
    idx = {t: i for i, t in enumerate(label_space)}
    y = np.zeros((len(label_lists), len(label_space)), dtype=int)
    for i, labs in enumerate(label_lists):
        for t in labs:
            j = idx.get(t)
            if j is not None:
                y[i, j] = 1
    return y


def precision_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int = 5) -> float:
    """Mean precision@k over rows with >=1 true label. Denominator = min(k, n_true)."""
    mask = y_true.sum(axis=1) > 0
    if not mask.any():
        return float("nan")
    yt, ys = y_true[mask], y_score[mask]
    topk = np.argsort(-ys, axis=1)[:, :k]
    hits = np.take_along_axis(yt, topk, axis=1).sum(axis=1)
    denom = np.minimum(k, yt.sum(axis=1))
    return float((hits / denom).mean())


def compute_metrics(
    y_true: np.ndarray, y_pred: np.ndarray, y_score: np.ndarray | None = None, k: int = 5
) -> dict[str, float]:
    out = {
        "micro_f1": f1_score(y_true, y_pred, average="micro", zero_division=0),
        "macro_f1": f1_score(y_true, y_pred, average="macro", zero_division=0),
        "micro_precision": precision_score(y_true, y_pred, average="micro", zero_division=0),
        "micro_recall": recall_score(y_true, y_pred, average="micro", zero_division=0),
        "macro_precision": precision_score(y_true, y_pred, average="macro", zero_division=0),
        "macro_recall": recall_score(y_true, y_pred, average="macro", zero_division=0),
    }
    if y_score is not None:
        out[f"precision_at_{k}"] = precision_at_k(y_true, y_score, k)
    return {m: float(v) for m, v in out.items()}


def best_threshold(y_true: np.ndarray, y_score: np.ndarray, metric: str = "micro_f1") -> float:
    """Sweep a single global threshold on (validation) scores to maximise a metric."""
    lo, hi = float(np.min(y_score)), float(np.max(y_score))
    best_t, best_v = 0.5, -1.0
    for t in np.linspace(lo, hi, 41):
        y_pred = (y_score >= t).astype(int)
        v = compute_metrics(y_true, y_pred)[metric]
        if v > best_v:
            best_v, best_t = v, float(t)
    return best_t


def best_threshold_per_class(
    y_true: np.ndarray,
    y_score: np.ndarray,
    default: float = 0.5,
    min_support: int = 5,
    shrink: float = 0.25,
) -> np.ndarray:
    """One threshold per label, each maximising that label's F1 on (validation) scores.

    Robustified against overfitting on small validation folds:
      - support gate: a label needs >= `min_support` validation positives to get its own
        threshold; otherwise it keeps `default` (the global threshold).
      - conservative tie-break: among equal-F1 thresholds, prefer the higher one (fewer
        false positives -> protects micro-precision).
      - shrinkage: pull each tuned threshold `shrink` of the way back toward `default`.
    This is the main lever for macro-F1 on a long-tailed label space.
    """
    from sklearn.metrics import f1_score

    n_labels = y_true.shape[1]
    thr = np.full(n_labels, float(default), dtype=float)
    for j in range(n_labels):
        yt = y_true[:, j]
        if int(yt.sum()) < min_support:
            continue  # too little signal -> trust the global threshold
        ys = y_score[:, j]
        lo, hi = float(ys.min()), float(ys.max())
        best_t, best_f = float(default), -1.0
        for t in np.linspace(lo, hi, 41):
            f = f1_score(yt, (ys >= t).astype(int), zero_division=0)
            if f >= best_f:  # >= => keep the HIGHER threshold on ties
                best_f, best_t = f, float(t)
        thr[j] = (1.0 - shrink) * best_t + shrink * float(default)
    return thr
