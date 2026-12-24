"""Phase 2 entry point: fit the baselines and evaluate them on the held-out test split.

Run:  python scripts/run_baselines.py            (all baselines incl. SBERT)
      python scripts/run_baselines.py --no-sbert (skip the embedding model download)

Thresholds for score-based baselines are tuned on the VALIDATION split (never on test),
then applied to test. Writes reports/baseline_results.json and reports/BASELINE_RESULTS.md.
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from attack_tagger.baselines import KeywordBaseline, SbertBaseline, TfidfBaseline
from attack_tagger.config import load_config, resolve_path
from attack_tagger.metrics import best_threshold, compute_metrics, to_multihot
from attack_tagger.utils import get_device, set_seed


def _split(df, name):
    sub = df[df["split"] == name]
    return sub["sentence"].tolist(), sub["technique_ids"].tolist()


def evaluate_tuned(model, Xval, Yval, Xte, Yte, k):
    """Tune one global threshold on val (via scores), apply to test."""
    s_val = model.scores(Xval)
    t = best_threshold(Yval, s_val, "micro_f1")
    y_pred, s_te = model.predict(Xte, threshold=t)
    m = compute_metrics(Yte, y_pred, s_te, k=k)
    m["threshold"] = round(t, 4)
    return m


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-sbert", action="store_true", help="skip the SBERT retrieval baseline")
    args = ap.parse_args()

    cfg = load_config()
    set_seed(cfg["project"]["seed"])
    k = 5

    proc = resolve_path(cfg, "data_processed")
    reports = resolve_path(cfg, "reports")
    df = pd.read_parquet(proc / "dataset.parquet")
    vocab = json.loads((proc / "label_vocab.json").read_text(encoding="utf-8"))
    catalog = json.loads((proc / "technique_catalog.json").read_text(encoding="utf-8"))
    label_space = [e["technique_id"] for e in vocab["labels"]]

    Xtr, ytr = _split(df, "train")
    Xval, yval = _split(df, "val")
    Xte, yte = _split(df, "test")
    Ytr = to_multihot(ytr, label_space)
    Yval = to_multihot(yval, label_space)
    Yte = to_multihot(yte, label_space)
    print(f"train/val/test sentences: {len(Xtr)}/{len(Xval)}/{len(Xte)}  | labels: {len(label_space)}")

    results: dict[str, dict] = {}

    # --- B1: keyword matching (binary, no threshold to tune) ---
    print("B1 keyword matching ...")
    kb = KeywordBaseline(label_space, catalog).fit()
    y_pred, s = kb.predict(Xte)
    results["keyword"] = compute_metrics(Yte, y_pred, s, k=k)

    # --- B2a: TF-IDF + LogisticRegression ---
    print("B2a TF-IDF + LogisticRegression ...")
    tf = TfidfBaseline("logreg").fit(Xtr, Ytr)
    results["tfidf_logreg"] = evaluate_tuned(tf, Xval, Yval, Xte, Yte, k)

    # --- B2b: TF-IDF + LinearSVC ---
    print("B2b TF-IDF + LinearSVC ...")
    sv = TfidfBaseline("svm").fit(Xtr, Ytr)
    results["tfidf_svm"] = evaluate_tuned(sv, Xval, Yval, Xte, Yte, k)

    # --- B3: SBERT retrieval (optional) ---
    if not args.no_sbert:
        print("B3 SBERT retrieval (downloads model on first run) ...")
        sb = SbertBaseline(label_space, catalog, device=get_device()).fit()
        results["sbert_retrieval"] = evaluate_tuned(sb, Xval, Yval, Xte, Yte, k)

    # --- save + print ---
    (reports / "baseline_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_markdown(reports / "BASELINE_RESULTS.md", results, len(Xte), len(label_space))

    print("\n" + "=" * 74)
    print(f"{'baseline':<18}{'micro_F1':>10}{'macro_F1':>10}{'mi_prec':>9}{'mi_rec':>9}{'P@5':>8}")
    print("-" * 74)
    for name, m in results.items():
        print(f"{name:<18}{m['micro_f1']:>10.3f}{m['macro_f1']:>10.3f}"
              f"{m['micro_precision']:>9.3f}{m['micro_recall']:>9.3f}{m.get('precision_at_5', float('nan')):>8.3f}")
    print("=" * 74)
    print(f"written: {reports / 'BASELINE_RESULTS.md'}")
    return 0


def write_markdown(path, results, n_test, n_labels) -> None:
    lines = ["# Phase 2 Baseline Results\n",
             f"Evaluated on the held-out **test** split ({n_test} sentences, {n_labels} techniques). "
             "Thresholds tuned on validation. Single run (Phase 3 adds 5-fold mean +/- std).\n",
             "| Baseline | micro-F1 | macro-F1 | micro-P | micro-R | P@5 | thr |",
             "|---|---|---|---|---|---|---|"]
    pretty = {"keyword": "Keyword matching", "tfidf_logreg": "TF-IDF + LogReg",
              "tfidf_svm": "TF-IDF + LinearSVC", "sbert_retrieval": "SBERT retrieval"}
    for name, m in results.items():
        lines.append(
            f"| {pretty.get(name, name)} | {m['micro_f1']:.3f} | {m['macro_f1']:.3f} | "
            f"{m['micro_precision']:.3f} | {m['micro_recall']:.3f} | "
            f"{m.get('precision_at_5', float('nan')):.3f} | {m.get('threshold', '-')} |")
    lines.append("\nmicro-F1 weights every sentence equally (dominated by common techniques); "
                 "macro-F1 averages the 49 techniques equally (punishes ignoring rare ones).")
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
