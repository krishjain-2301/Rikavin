"""Phase 6: robustness-under-rewrite. Does a semantic encoder survive adversarial
rewrites that break surface matching?

For a held-out TEST fold we take only its POSITIVE sentences (>=1 technique), then score
each model on three versions of the SAME items with the SAME trained weights and threshold:
  original  -- the real CTI sentence
  rule      -- deterministic rule-based obfuscation (data/raw/redteam/rule_based.jsonl)
  llm       -- natural LLM paraphrase, frozen (data/raw/redteam/llm.jsonl), where available
The metric that matters is the DROP from original to a rewrite. Hypothesis: keyword matching
collapses, TF-IDF degrades, SecBERT degrades least.

Scopes (CLAUDE.md: report over folds, mean +/- std):
  --scope single   train on folds 1-4, test on fold 0 (fast; the headline probe)
  --scope cv       grouped 5-fold; mean +/- std of the drop (rigorous)
  --scope both     (default) run single then cv

Run:  python scripts/run_robustness.py --scope both --no-secbert   # baselines only, fast
      python scripts/run_robustness.py --scope both                # + SecBERT (needs GPU)
Writes reports/robustness_results.json and reports/ROBUSTNESS_RESULTS.md.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score

from attack_tagger.baselines import KeywordBaseline, TfidfBaseline
from attack_tagger.config import load_config, resolve_path
from attack_tagger.metrics import best_threshold, to_multihot
from attack_tagger.redteam import read_jsonl
from attack_tagger.utils import get_device, set_seed

# Rewrite tracks are discovered from frozen files in data/raw/redteam/: (track name, filename).
# "rule" is deterministic and covers every positive; the LLM tracks may cover a curated subset.
TRACK_FILES = [("rule", "rule_based.jsonl"), ("llm", "llm.jsonl"), ("ollama", "llm_ollama.jsonl")]


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """micro-F1 over all labels; macro-F1/P/R over labels present in y_true (support>0)."""
    present = y_true.sum(axis=0) > 0
    yt, yp = y_true[:, present], y_pred[:, present]
    return {
        "micro_f1": float(f1_score(y_true, y_pred, average="micro", zero_division=0)),
        "macro_f1": float(f1_score(yt, yp, average="macro", zero_division=0)),
        "precision": float(precision_score(y_true, y_pred, average="micro", zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, average="micro", zero_division=0)),
        "n_labels_present": int(present.sum()),
    }


def _summ(vals: list[float]) -> dict[str, float]:
    a = np.array(vals, dtype=float)
    return {"mean": float(a.mean()), "std": float(a.std(ddof=0))}


def _predict(model, texts, thr):
    if hasattr(model, "scores"):
        return (model.scores(texts) >= thr).astype(int)
    return model.predict(texts)[0]


def evaluate_fold(models, df, label_space, test_f, val_f, rewrites, args, device):
    """Train each model on the non-test/non-val folds; score the test fold's positives on
    every rewrite track. Each rewrite track is compared against the ORIGINAL text of exactly
    the items that track covers (the LLM track may cover only a curated subset), so the drop
    is always like-for-like. Returns {model_name: {track: {"rewrite":m, "orig":m}}}, n_pos."""
    test = df[df["fold"] == test_f]  # noqa: F841 (kept for clarity/symmetry)
    val = df[df["fold"] == val_f]
    train = df[(df["fold"] != test_f) & (df["fold"] != val_f)]

    # positive items of this test fold, aligned to the frozen rewrite corpus by id
    tracks = rewrites["tracks"]
    pos = [r for r in rewrites["positives"] if r["fold"] == test_f]

    # per-track item lists (original is paired per rewrite track for a like-for-like drop)
    track_items = {}
    for tname, mapping in tracks.items():
        items = [r for r in pos if r["id"] in mapping]
        if items:
            track_items[tname] = items
    # restrict the "all positives" set to items covered by at least the deterministic rule track
    pos = [r for r in pos if r["id"] in tracks["rule"]]

    # distinct text lists to score: the full original set + each rewrite
    orig_texts = [r["sentence"] for r in pos]
    orig_y = to_multihot([r["technique_ids"] for r in pos], label_space)
    id_to_row = {r["id"]: i for i, r in enumerate(pos)}

    extra = rewrites["augment"]
    out: dict[str, dict] = {}
    for name, factory in models.items():
        model = factory()
        tr_texts = train["sentence"].tolist()
        tr_Y = to_multihot(train["technique_ids"].tolist(), label_space)
        if name == "secbert" and extra is not None:
            tr_texts = tr_texts + list(extra["sentence"])
            tr_Y = to_multihot(train["technique_ids"].tolist() + list(extra["technique_ids"]),
                               label_space)
        model.fit(tr_texts, tr_Y)

        # one global threshold tuned on the validation fold (consistent across all tracks)
        thr = None
        if hasattr(model, "scores"):
            s_val = model.scores(val["sentence"].tolist())
            Yval = to_multihot(val["technique_ids"].tolist(), label_space)
            thr = best_threshold(Yval, s_val, "micro_f1")

        pred_orig = _predict(model, orig_texts, thr)  # all positives, once
        res = {"original": _metrics(orig_y, pred_orig)}
        for track, items in track_items.items():
            rows = [id_to_row[r["id"]] for r in items]
            rw_texts = [tracks[track][r["id"]] for r in items]
            y_sub = orig_y[rows]
            pred_rw = _predict(model, rw_texts, thr)
            res[track] = {"rewrite": _metrics(y_sub, pred_rw),
                          "orig": _metrics(y_sub, pred_orig[rows])}
        out[name] = res
        if hasattr(model, "free"):
            model.free()
    coverage = {t: len(items) for t, items in track_items.items()}
    return out, len(pos), coverage


def run_scope(scope, models, df, label_space, rewrites, args, device):
    folds = sorted(int(f) for f in df["fold"].unique())
    if scope == "single":
        fold_pairs = [(0, 1)]
    else:  # cv
        fold_pairs = [(f, folds[(folds.index(f) + 1) % len(folds)]) for f in folds]

    per_fold = []
    npos_total = 0
    coverage_total: dict[str, int] = {}
    for test_f, val_f in fold_pairs:
        print(f"  [{scope}] test fold {test_f} (val {val_f}) ...")
        res, npos, cov = evaluate_fold(models, df, label_space, test_f, val_f,
                                       rewrites, args, device)
        per_fold.append(res)
        npos_total += npos
        for t, n in cov.items():
            coverage_total[t] = coverage_total.get(t, 0) + n

    # tracks that appear in every fold (so mean +/- std is over a consistent set)
    rewrite_tracks = [t for t, _ in TRACK_FILES
                      if all(t in pf[next(iter(models))] for pf in per_fold)]

    # aggregate: mean +/- std across folds, per model/track/metric; plus like-for-like drops.
    agg: dict[str, dict] = {}
    metric_keys = ["micro_f1", "macro_f1", "precision", "recall"]
    for name in models:
        agg[name] = {"tracks": {}, "drop_vs_original": {}}
        # headline "original" (over all positives)
        agg[name]["tracks"]["original"] = {
            mk: _summ([pf[name]["original"][mk] for pf in per_fold]) for mk in metric_keys
        }
        for track in rewrite_tracks:
            agg[name]["tracks"][track] = {
                mk: _summ([pf[name][track]["rewrite"][mk] for pf in per_fold]) for mk in metric_keys
            }
            drops = {}
            for mk in metric_keys:
                d = [pf[name][track]["orig"][mk] - pf[name][track]["rewrite"][mk] for pf in per_fold]
                base = [pf[name][track]["orig"][mk] for pf in per_fold]
                rel = [di / bi if bi > 0 else 0.0 for di, bi in zip(d, base, strict=True)]
                drops[mk] = {"abs": _summ(d), "rel": _summ(rel)}
            agg[name]["drop_vs_original"][track] = drops
    return {"n_pos_per_eval": npos_total // len(fold_pairs), "folds": len(fold_pairs),
            "rewrite_tracks": rewrite_tracks,
            "coverage": {t: coverage_total[t] // len(fold_pairs) for t in coverage_total},
            "results": agg}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scope", choices=["single", "cv", "both"], default="both")
    ap.add_argument("--no-secbert", action="store_true")
    ap.add_argument("--epochs", type=int, default=None)
    args = ap.parse_args()

    cfg = load_config()
    set_seed(cfg["project"]["seed"])
    device = get_device()
    proc = resolve_path(cfg, "data_processed")
    reports = resolve_path(cfg, "reports")
    rt = resolve_path(cfg, "data_raw") / "redteam"

    df = pd.read_parquet(proc / "dataset.parquet")
    vocab = json.loads((proc / "label_vocab.json").read_text(encoding="utf-8"))
    catalog = json.loads((proc / "technique_catalog.json").read_text(encoding="utf-8"))
    label_space = [e["technique_id"] for e in vocab["labels"]]

    positives = read_jsonl(rt / "positives.jsonl")
    tracks: dict[str, dict] = {}
    for tname, fname in TRACK_FILES:
        fp = rt / fname
        if fp.exists():
            tracks[tname] = {r["id"]: r["rewrite"] for r in read_jsonl(fp)}
    if "rule" not in tracks:
        raise SystemExit("missing data/raw/redteam/rule_based.jsonl - run scripts/build_redteam.py first")
    augment = pd.read_parquet(proc / "augment.parquet") if not args.no_secbert else None
    rewrites = {"positives": positives, "tracks": tracks, "augment": augment}
    print(f"loaded {len(positives)} positives | tracks: "
          + ", ".join(f"{t}={len(m)}" for t, m in tracks.items()))

    models = {
        "keyword": lambda: KeywordBaseline(label_space, catalog),
        "tfidf_svm": lambda: TfidfBaseline("svm"),
    }
    if not args.no_secbert:
        from attack_tagger.model import SecBertTagger
        models["secbert"] = lambda: SecBertTagger(
            label_space, encoder=cfg["model"]["encoder"], max_length=cfg["model"]["max_length"],
            batch_size=cfg["model"]["batch_size"], grad_accum=cfg["model"]["grad_accum_steps"],
            epochs=args.epochs or cfg["train"]["epochs"], lr=cfg["train"]["lr"],
            weight_decay=cfg["train"]["weight_decay"], warmup_ratio=cfg["train"]["warmup_ratio"],
            fp16=cfg["model"]["fp16"], device=device, loss="bce", seed=cfg["project"]["seed"],
            verbose=False)

    scopes = ["single", "cv"] if args.scope == "both" else [args.scope]
    out = {"_meta": {"device": device, "secbert": not args.no_secbert,
                     "epochs": args.epochs or cfg["train"]["epochs"]}}
    t0 = time.time()
    for sc in scopes:
        print(f"=== scope: {sc} ===")
        out[sc] = run_scope(sc, models, df, label_space, rewrites, args, device)
    out["_meta"]["minutes"] = round((time.time() - t0) / 60, 1)

    (reports / "robustness_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    write_markdown(reports / "ROBUSTNESS_RESULTS.md", out)
    print(f"\nwritten: {reports/'ROBUSTNESS_RESULTS.md'}  ({out['_meta']['minutes']} min)")
    print_console(out)
    return 0


PRETTY = {"keyword": "Keyword matching", "tfidf_svm": "TF-IDF + LinearSVC", "secbert": "SecBERT (ours)"}
TRACK_PRETTY = {"rule": "rule-based", "llm": "LLM (Claude)", "ollama": "LLM (ollama)"}


def _fmt(d):
    return f"{d['mean']:.3f} ± {d['std']:.3f}"


def print_console(out):
    for sc in ("single", "cv"):
        if sc not in out:
            continue
        r = out[sc]
        cov = ", ".join(f"{t}:{r['coverage'][t]}" for t in r["rewrite_tracks"] if t in r["coverage"])
        print(f"\n=== {sc.upper()}  (n_pos~{r['n_pos_per_eval']}, folds={r['folds']}, "
              f"coverage[{cov}]) - micro-F1 per track ===")
        order = ["original"] + r["rewrite_tracks"]
        for name, res in r["results"].items():
            line = f"{PRETTY.get(name,name):<20}"
            for track in order:
                if track in res["tracks"]:
                    line += f" {track}={res['tracks'][track]['micro_f1']['mean']:.3f}"
            print(line)


def write_markdown(path, out):
    L = ["# Phase 6 — Robustness under adversarial rewrite\n",
         "Only the **positive** sentences of each held-out test fold are evaluated; each model "
         "scores the *same* items with the *same* weights and threshold on three text versions "
         "(**original**, deterministic **rule-based** obfuscation, natural **LLM** paraphrase). "
         "The headline number is the **drop from original**: a semantic encoder should degrade "
         "least when surface tokens change.\n",
         f"_Device: {out['_meta']['device']} · SecBERT: {out['_meta']['secbert']} · "
         f"runtime: {out['_meta'].get('minutes','?')} min._\n"]
    for sc in ("single", "cv"):
        if sc not in out:
            continue
        r = out[sc]
        title = "Single held-out split (test = fold 0)" if sc == "single" else "Grouped 5-fold CV (mean ± std)"
        L.append(f"\n## {title}")
        cov = " · ".join(f"{TRACK_PRETTY.get(t,t)} n≈{r['coverage'][t]}"
                         for t in r["rewrite_tracks"] if t in r["coverage"])
        L.append(f"_n≈{r['n_pos_per_eval']} positive sentences per evaluation · "
                 f"{r['folds']} fold(s) · track coverage: {cov}_\n")
        L.append("| Model | Track | micro-F1 | macro-F1 | precision | recall | micro-F1 drop (abs / rel) |")
        L.append("|---|---|---|---|---|---|---|")
        for name, res in r["results"].items():
            for track in ["original"] + r["rewrite_tracks"]:
                if track not in res["tracks"]:
                    continue
                t = res["tracks"][track]
                if track == "original":
                    drop = "—"
                else:
                    dd = res["drop_vs_original"][track]["micro_f1"]
                    drop = f"{dd['abs']['mean']:+.3f} / {dd['rel']['mean']*100:+.0f}%"
                L.append(f"| {PRETTY.get(name,name)} | {TRACK_PRETTY.get(track,track)} | {_fmt(t['micro_f1'])} | "
                         f"{_fmt(t['macro_f1'])} | {_fmt(t['precision'])} | {_fmt(t['recall'])} | {drop} |")
    L.append("\n## Reading the result\n")
    L.append("- **Keyword matching** needs the technique's exact surface words, so synonym "
             "substitution removes its hits — recall and F1 fall hardest.\n"
             "- **TF-IDF + LinearSVC** learned surface n-grams; it degrades but partially "
             "survives on terms the rewrite left intact.\n"
             "- **SecBERT** encodes meaning rather than tokens, so a label-preserving rewrite "
             "should move its F1 least — the robustness claim.\n")
    path.write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
