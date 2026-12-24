"""Phase 1 entry point: build the canonical ATT&CK-tagging dataset.

Run:  python scripts/build_dataset.py

Reads TRAM multi_label.json + ATT&CK STIX from data/raw/, writes:
  data/processed/dataset.parquet        one row per sentence (see attack_tagger.data)
  data/processed/label_vocab.json       the 50-technique label space + names/tactics/counts
  data/processed/technique_catalog.json name+description+tactics (for keyword/SBERT baselines)
  reports/DATA_REPORT.md                human-readable stats + imbalance + leakage check
"""
from __future__ import annotations

import json
from collections import Counter

from attack_tagger.config import load_config, resolve_path
from attack_tagger.data import assert_no_leakage, build_canonical
from attack_tagger.utils import set_seed

TRAM_FILE = "tram/multi_label.json"
ATTACK_FILE = "attack/enterprise-attack-17.1.json"


def main() -> int:
    cfg = load_config()
    set_seed(cfg["project"]["seed"])

    raw_dir = resolve_path(cfg, "data_raw")
    proc_dir = resolve_path(cfg, "data_processed")
    reports_dir = resolve_path(cfg, "reports")
    proc_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    tram_path = raw_dir / TRAM_FILE
    attack_path = raw_dir / ATTACK_FILE
    for p in (tram_path, attack_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing raw file: {p} (run the Phase 1 download first)")

    df, label_space, kb = build_canonical(
        tram_path, attack_path,
        min_examples=cfg["data"]["min_examples_per_label"],
        n_folds=cfg["eval"]["cv_folds"],
        test_frac=cfg["data"]["test_size"],
        val_frac=cfg["data"]["val_size"],
        seed=cfg["project"]["seed"],
    )
    assert_no_leakage(df)

    # --- save dataset ---
    out_parquet = proc_dir / "dataset.parquet"
    df.to_parquet(out_parquet, index=False)

    # --- label vocab (ordered, with names/tactics/counts) ---
    techniques = kb["techniques"]
    counts = Counter(t for ls in df["technique_ids"] for t in ls)
    label_vocab = []
    for i, tid in enumerate(label_space):
        meta = techniques.get(tid, {})
        label_vocab.append({
            "index": i,
            "technique_id": tid,
            "name": meta.get("name", ""),
            "tactic_ids": meta.get("tactic_ids", []),
            "tactic_names": meta.get("tactic_names", []),
            "count": counts.get(tid, 0),
        })
    (proc_dir / "label_vocab.json").write_text(
        json.dumps({"n_labels": len(label_space), "labels": label_vocab}, indent=2), encoding="utf-8")

    # --- technique catalog (name + description, for baselines) ---
    catalog = {tid: {
        "name": techniques.get(tid, {}).get("name", ""),
        "description": techniques.get(tid, {}).get("description", ""),
        "tactic_ids": techniques.get(tid, {}).get("tactic_ids", []),
    } for tid in label_space}
    (proc_dir / "technique_catalog.json").write_text(
        json.dumps(catalog, indent=2), encoding="utf-8")

    # --- data report ---
    write_report(reports_dir / "DATA_REPORT.md", df, label_vocab, cfg)

    # --- console summary ---
    n = len(df)
    pos = int((df["n_labels"] > 0).sum())
    print("=" * 60)
    print("Phase 1 dataset built")
    print("=" * 60)
    print(f"sentences        : {n}")
    print(f"labelled / neg   : {pos} / {n - pos}  ({100*pos/n:.1f}% positive)")
    print(f"reports (groups) : {df['report_id'].nunique()}")
    print(f"label space      : {len(label_space)} techniques")
    for s in ("train", "val", "test"):
        sub = df[df["split"] == s]
        print(f"  {s:<5}: {len(sub):>6} sentences, {sub['report_id'].nunique():>3} reports")
    print(f"written          : {out_parquet}")
    print("Leakage check passed (no report spans multiple splits).")
    return 0


def write_report(path, df, label_vocab, cfg) -> None:
    n = len(df)
    pos = int((df["n_labels"] > 0).sum())
    lines = []
    lines.append("# Phase 1 Data Report\n")
    lines.append("Canonical dataset for the Topic 20 ATT&CK tagger "
                 "(TRAM multi-label + ATT&CK STIX 17.1).\n")
    lines.append("## Overview\n")
    lines.append(f"- Sentences: **{n}**")
    lines.append(f"- Labelled (>=1 technique): **{pos}** ({100*pos/n:.1f}%)  |  "
                 f"Negatives (no technique): **{n-pos}** ({100*(n-pos)/n:.1f}%)")
    lines.append(f"- Source reports (group key): **{df['report_id'].nunique()}**")
    lines.append(f"- Label space: **{len(label_vocab)}** techniques "
                 f"(min {cfg['data']['min_examples_per_label']} examples each)")
    lines.append(f"- Multi-label: up to **{int(df['n_labels'].max())}** techniques per sentence\n")

    lines.append("## Splits (grouped by report -> no leakage)\n")
    lines.append("| Split | Sentences | Reports | % positive |")
    lines.append("|---|---|---|---|")
    for s in ("train", "val", "test"):
        sub = df[df["split"] == s]
        p = 100 * (sub["n_labels"] > 0).mean() if len(sub) else 0
        lines.append(f"| {s} | {len(sub)} | {sub['report_id'].nunique()} | {p:.1f}% |")
    lines.append("")

    lines.append("## 5-fold grouped CV (for mean +/- std reporting)\n")
    lines.append("| Fold | Sentences | Reports |")
    lines.append("|---|---|---|")
    for f in sorted(df["fold"].unique()):
        sub = df[df["fold"] == f]
        lines.append(f"| {f} | {len(sub)} | {sub['report_id'].nunique()} |")
    lines.append("")

    lines.append("## Class imbalance (top 15 of label space)\n")
    lines.append("| Technique | Name | Tactic(s) | Count |")
    lines.append("|---|---|---|---|")
    for e in sorted(label_vocab, key=lambda x: -x["count"])[:15]:
        tac = ", ".join(e["tactic_names"]) or "-"
        lines.append(f"| {e['technique_id']} | {e['name']} | {tac} | {e['count']} |")
    rare = sorted(label_vocab, key=lambda x: x["count"])[:5]
    lines.append("")
    lines.append("Rarest classes: " + ", ".join(f"{e['technique_id']} ({e['count']})" for e in rare))
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
