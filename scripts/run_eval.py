"""Phase 3 entry point: official baseline evaluation via grouped 5-fold CV (mean +/- std).

Run:  python scripts/run_eval.py              (all baselines incl. SBERT)
      python scripts/run_eval.py --no-sbert

Writes reports/EVAL_RESULTS.md and reports/eval_results.json. These are the "official"
baseline numbers the SecBERT model (Phase 4) will be compared against in the same harness.
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from attack_tagger.baselines import KeywordBaseline, SbertBaseline, TfidfBaseline
from attack_tagger.config import load_config, resolve_path
from attack_tagger.evaluation import run_cv
from attack_tagger.utils import get_device, set_seed

PRETTY = {"keyword": "Keyword matching", "tfidf_logreg": "TF-IDF + LogReg",
          "tfidf_svm": "TF-IDF + LinearSVC", "sbert_retrieval": "SBERT retrieval"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-sbert", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    set_seed(cfg["project"]["seed"])

    proc = resolve_path(cfg, "data_processed")
    reports = resolve_path(cfg, "reports")
    df = pd.read_parquet(proc / "dataset.parquet")
    vocab = json.loads((proc / "label_vocab.json").read_text(encoding="utf-8"))
    catalog = json.loads((proc / "technique_catalog.json").read_text(encoding="utf-8"))
    label_space = [e["technique_id"] for e in vocab["labels"]]
    names = {e["technique_id"]: e["name"] for e in vocab["labels"]}
    device = get_device()

    factories = {
        "keyword": lambda: KeywordBaseline(label_space, catalog),
        "tfidf_logreg": lambda: TfidfBaseline("logreg"),
        "tfidf_svm": lambda: TfidfBaseline("svm"),
    }
    if not args.no_sbert:
        factories["sbert_retrieval"] = lambda: SbertBaseline(label_space, catalog, device=device)

    all_results = {}
    for name, factory in factories.items():
        print(f"[{name}] 5-fold grouped CV ...")
        all_results[name] = run_cv(factory, df, label_space, k=5)

    (reports / "eval_results.json").write_text(json.dumps(all_results, indent=2), encoding="utf-8")
    write_markdown(reports / "EVAL_RESULTS.md", all_results, names)

    print("\n" + "=" * 78)
    print(f"{'baseline':<18}{'micro-F1 (mean+-std)':>24}{'macro-F1 (mean+-std)':>24}")
    print("-" * 78)
    for name, res in all_results.items():
        s = res["summary"]
        print(f"{name:<18}"
              f"{s['micro_f1']['mean']:>14.3f} +-{s['micro_f1']['std']:.3f}"
              f"{s['macro_f1']['mean']:>16.3f} +-{s['macro_f1']['std']:.3f}")
    print("=" * 78)
    print(f"written: {reports / 'EVAL_RESULTS.md'}")
    return 0


def write_markdown(path, results, names) -> None:
    L = ["# Phase 3 Evaluation Results (grouped 5-fold CV)\n",
         "Official baseline numbers: **mean +/- std** over 5 report-grouped folds. "
         "Thresholds tuned per fold on a held-out validation fold. 95% CIs are bootstrap over "
         "out-of-fold predictions.\n",
         "| Method | micro-F1 | macro-F1 | micro-P | micro-R | P@5 |",
         "|---|---|---|---|---|---|"]
    def cell(s, key):
        return f"{s[key]['mean']:.3f} ± {s[key]['std']:.3f}"
    for name, res in results.items():
        s = res["summary"]
        L.append(f"| {PRETTY.get(name, name)} | {cell(s,'micro_f1')} | {cell(s,'macro_f1')} | "
                 f"{cell(s,'micro_precision')} | {cell(s,'micro_recall')} | {cell(s,'precision_at_5')} |")
    L.append("\n## Bootstrap 95% CIs (out-of-fold micro-F1)\n")
    L.append("| Method | micro-F1 95% CI | macro-F1 95% CI |")
    L.append("|---|---|---|")
    for name, res in results.items():
        ci = res["oof_ci"]
        L.append(f"| {PRETTY.get(name, name)} | [{ci['micro_f1_ci95'][0]:.3f}, {ci['micro_f1_ci95'][1]:.3f}] "
                 f"| [{ci['macro_f1_ci95'][0]:.3f}, {ci['macro_f1_ci95'][1]:.3f}] |")

    # per-technique F1 for the best baseline (by macro-F1 mean)
    best = max(results, key=lambda n: results[n]["summary"]["macro_f1"]["mean"])
    pt = results[best]["per_technique_f1"]
    L.append(f"\n## Per-technique F1 — best baseline ({PRETTY.get(best, best)}, out-of-fold)\n")
    L.append("Best 10 and worst 10 techniques:\n")
    L.append("| Technique | Name | F1 |")
    L.append("|---|---|---|")
    ordered = sorted(pt.items(), key=lambda x: -x[1])
    for tid, f1 in ordered[:10] + ordered[-10:]:
        L.append(f"| {tid} | {names.get(tid, '')} | {f1:.3f} |")
    path.write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
