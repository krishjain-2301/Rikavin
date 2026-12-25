"""Phase 6 step 1: freeze the red-team rewrite corpus into data/raw/redteam/.

Produces three frozen artifacts (data/raw is git-ignored; frozen = never regenerate live):
  positives.jsonl   -- every positive CTI sentence (>=1 technique) with a stable id, its
                       source report, fold and technique_ids. The source of truth both
                       rewrite tracks align to.
  rule_based.jsonl  -- id -> deterministic rule-based obfuscation (regenerable from code,
                       but frozen here so a run never depends on a code change).
  llm.jsonl         -- id -> natural LLM paraphrase (authored once, FROZEN; this script
                       never overwrites an existing llm.jsonl).

Run:  python scripts/build_redteam.py
"""
from __future__ import annotations

import pandas as pd

from attack_tagger.config import load_config, resolve_path
from attack_tagger.redteam import read_jsonl, rule_rewrite, sent_id, write_jsonl


def main() -> int:
    cfg = load_config()
    proc = resolve_path(cfg, "data_processed")
    out = resolve_path(cfg, "data_raw") / "redteam"

    df = pd.read_parquet(proc / "dataset.parquet")
    pos = df[df["technique_ids"].apply(len) > 0].copy()
    # Deterministic order: by (report_id, sentence) so the frozen file is stable.
    pos = pos.sort_values(["report_id", "sentence"], kind="stable").reset_index(drop=True)

    src_rows, rule_rows = [], []
    seen: set[str] = set()
    for _, r in pos.iterrows():
        sid = sent_id(str(r["report_id"]), r["sentence"])
        if sid in seen:   # identical sentence repeated in a report -> keep one
            continue
        seen.add(sid)
        src_rows.append({
            "id": sid,
            "report_id": str(r["report_id"]),
            "fold": int(r["fold"]),
            "sentence": r["sentence"],
            "technique_ids": list(r["technique_ids"]),
        })
        rule_rows.append({"id": sid, "rewrite": rule_rewrite(r["sentence"])})

    write_jsonl(out / "positives.jsonl", src_rows)
    write_jsonl(out / "rule_based.jsonl", rule_rows)

    llm_path = out / "llm.jsonl"
    llm_n = len(read_jsonl(llm_path)) if llm_path.exists() else 0

    folds = {}
    for r in src_rows:
        folds[r["fold"]] = folds.get(r["fold"], 0) + 1

    print(f"positives (unique): {len(src_rows)}")
    print(f"  by fold: {dict(sorted(folds.items()))}")
    print(f"frozen -> {out/'positives.jsonl'}")
    print(f"rule-based rewrites: {len(rule_rows)} -> {out/'rule_based.jsonl'}")
    print(f"llm paraphrases present: {llm_n}" + ("" if llm_n else "  (author data/raw/redteam/llm.jsonl next)"))

    # show a few examples for a human sanity check
    print("\n--- examples (original | rule-based) ---")
    for r, rr in list(zip(src_rows, rule_rows, strict=False))[:4]:
        print(f"[{r['technique_ids']}]")
        print(f"  orig: {r['sentence'][:160]}")
        print(f"  rule: {rr['rewrite'][:160]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
