"""Phase 6: generate natural adversarial paraphrases with a LOCAL open-source model
(llama3.2:3b) driven through promptfoo + ollama, then FREEZE them.

Pipeline:
  1. read frozen positives (data/raw/redteam/positives.jsonl), select by fold,
  2. write a promptfoo dataset CSV (data/interim/redteam/ollama_dataset.csv),
  3. run `promptfoo eval -c configs/redteam/promptfooconfig.yaml -o <json>`,
  4. parse the outputs, clean + validate each paraphrase (non-empty, label-preserving
     surface change), and write data/raw/redteam/llm_ollama.jsonl (frozen).

Run:  python scripts/gen_ollama_rewrites.py --folds 0           # fold-0 (single-split headline)
      python scripts/gen_ollama_rewrites.py --folds all         # every positive (adds CV track)
      python scripts/gen_ollama_rewrites.py --folds 0 --limit 20 --throughput   # quick benchmark
Needs ollama running with the model pulled, and promptfoo on PATH.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from attack_tagger.config import load_config, resolve_path
from attack_tagger.redteam import read_jsonl, write_jsonl

REPO = Path(__file__).resolve().parents[1]
CFG_DIR = REPO / "configs" / "redteam"


def clean(text: str) -> str:
    """Strip common LLM wrapper noise from a one-sentence paraphrase."""
    if not text:
        return ""
    t = text.strip()
    # drop a leading label like 'Rewrite:' / 'Rewritten sentence:' and surrounding quotes
    for lead in ("rewritten sentence:", "rewrite:", "paraphrase:", "sentence:", "here is the rewritten sentence:"):
        if t.lower().startswith(lead):
            t = t[len(lead):].strip()
    if len(t) >= 2 and t[0] in "\"'“”" and t[-1] in "\"'“”":
        t = t[1:-1].strip()
    # keep only the first line (model sometimes adds commentary after a blank line)
    t = t.splitlines()[0].strip() if t.splitlines() else ""
    return t


def select_positives(positives, folds):
    if folds == "all":
        return positives
    want = {int(f) for f in folds.split(",")}
    return [r for r in positives if r["fold"] in want]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", default="0", help='"0", "0,1", or "all"')
    ap.add_argument("--limit", type=int, default=None, help="cap rows (for a quick test)")
    ap.add_argument("--model", default="llama3.2:3b")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--throughput", action="store_true", help="just report sentences/sec and exit")
    args = ap.parse_args()

    cfg = load_config()
    rt = resolve_path(cfg, "data_raw") / "redteam"
    interim = resolve_path(cfg, "data_interim") / "redteam"
    interim.mkdir(parents=True, exist_ok=True)

    positives = read_jsonl(rt / "positives.jsonl")
    rows = select_positives(positives, args.folds)
    if args.limit:
        rows = rows[: args.limit]
    print(f"selected {len(rows)} positive sentences (folds={args.folds})")

    # 1) dataset CSV for promptfoo (column header 'sentence' -> {{sentence}})
    ds = interim / "ollama_dataset.csv"
    with ds.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sentence"])
        for r in rows:
            w.writerow([r["sentence"]])
    results_json = interim / "ollama_results.json"

    # 2) run promptfoo (keep output on disk; bytes do not need to pass through anything heavy)
    env = dict(os.environ, PROMPTFOO_DISABLE_TELEMETRY="1", PROMPTFOO_DISABLE_UPDATE="1",
               PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION="1")
    cmd = ["promptfoo", "eval", "-c", str(CFG_DIR / "promptfooconfig.yaml"),
           "-o", str(results_json), "--no-cache", "-j", str(args.concurrency), "--no-progress-bar"]
    print("running:", " ".join(cmd))
    t0 = time.time()
    proc = subprocess.run(cmd, env=env, cwd=str(REPO),
                          shell=(os.name == "nt"))  # promptfoo is a .cmd shim on Windows
    dt = time.time() - t0
    if proc.returncode != 0:
        print(f"promptfoo exited {proc.returncode}", file=sys.stderr)
        return proc.returncode
    print(f"promptfoo done in {dt:.0f}s ({len(rows)/dt:.2f} sentences/sec)")
    if args.throughput:
        print(f"THROUGHPUT: {len(rows)/dt:.2f} sent/s -> full 4062 ~= {4062/ (len(rows)/dt) /60:.0f} min")
        return 0

    # 3) parse promptfoo output -> align to rows by order (promptfoo preserves test order)
    data = json.loads(results_json.read_text(encoding="utf-8"))
    recs = data.get("results", {}).get("results") or data.get("results") or []
    outputs = []
    for rec in recs:
        out = ""
        resp = rec.get("response") or {}
        out = resp.get("output") or rec.get("output") or ""
        outputs.append(out if isinstance(out, str) else str(out))
    if len(outputs) != len(rows):
        print(f"WARNING: {len(outputs)} outputs vs {len(rows)} rows; aligning by min length")

    # 4) clean, validate, freeze
    kept, skipped = [], 0
    for r, raw in zip(rows, outputs, strict=False):
        para = clean(raw)
        # validation: non-empty, not identical, and not absurdly long/short vs original
        if (para and para.strip().lower() != r["sentence"].strip().lower()
                and 0.4 * len(r["sentence"]) <= len(para) <= 3.0 * len(r["sentence"]) + 40):
            kept.append({"id": r["id"], "rewrite": para})
        else:
            skipped += 1
    write_jsonl(rt / "llm_ollama.jsonl", kept)
    print(f"kept {len(kept)} / {len(rows)} paraphrases (skipped {skipped}) -> {rt/'llm_ollama.jsonl'}")
    for ex in kept[:4]:
        src = next(x for x in rows if x["id"] == ex["id"])
        print(f"  orig: {src['sentence'][:120]}")
        print(f"  para: {ex['rewrite'][:120]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
