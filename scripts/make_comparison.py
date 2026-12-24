"""Merge baseline + model result JSONs into one comparison table (reports/COMPARISON.md).

Run:  python scripts/make_comparison.py
Reads every reports/*_results.json produced by run_eval.py / train_secbert.py.
"""
from __future__ import annotations

import json

from attack_tagger.config import load_config, resolve_path

PRETTY = {
    "keyword": "Keyword matching",
    "tfidf_logreg": "TF-IDF + LogReg",
    "tfidf_svm": "TF-IDF + LinearSVC",
    "sbert_retrieval": "SBERT retrieval",
    "secbert": "SecBERT v1 (fine-tuned)",
    "secbert_aug": "SecBERT + augmentation",
    "secbert_final": "SecBERT + aug (robust thr)",
}


def _collect(reports):
    """Return {method_name: result_dict} from eval_results.json + any *_results.json models."""
    out = {}
    eval_path = reports / "eval_results.json"
    if eval_path.exists():
        out.update(json.loads(eval_path.read_text(encoding="utf-8")))
    for p in sorted(reports.glob("*_results.json")):
        if p.name == "eval_results.json":
            continue
        res = json.loads(p.read_text(encoding="utf-8"))
        if "summary" in res:  # a single-model result
            out[p.stem.replace("_results", "")] = res
    return out


def main() -> int:
    cfg = load_config()
    reports = resolve_path(cfg, "reports")
    results = _collect(reports)
    if not results:
        print("No result JSONs found. Run run_eval.py / train_secbert.py first.")
        return 1

    # order: baselines first, then models, by micro-F1
    order = sorted(results, key=lambda n: results[n]["summary"]["micro_f1"]["mean"])
    best_micro = max(results, key=lambda n: results[n]["summary"]["micro_f1"]["mean"])

    L = ["# Model Comparison (grouped 5-fold CV, mean +/- std)\n",
         "All methods scored through the identical Phase 3 harness.\n",
         "| Method | micro-F1 | macro-F1 | micro-P | micro-R | P@5 |",
         "|---|---|---|---|---|---|"]

    def cell(s, key):
        return f"{s[key]['mean']:.3f} ± {s[key]['std']:.3f}" if key in s else "-"

    for name in order:
        s = results[name]["summary"]
        star = " **(best)**" if name == best_micro else ""
        L.append(f"| {PRETTY.get(name, name)}{star} | {cell(s,'micro_f1')} | {cell(s,'macro_f1')} | "
                 f"{cell(s,'micro_precision')} | {cell(s,'micro_recall')} | {cell(s,'precision_at_5')} |")

    (reports / "COMPARISON.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    print(f"\nwritten: {reports / 'COMPARISON.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
