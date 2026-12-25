"""Phase 7 CLI demo: tag a threat report and export an ATT&CK Navigator layer + heatmap.

Run:  python scripts/predict.py --text "The malware uses PowerShell to download a payload."
      python scripts/predict.py --file report.txt --out reports/figures/demo
Writes <out>.navigator.json (import at mitre-attack.github.io/attack-navigator) and <out>.png.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from attack_tagger.config import load_config, resolve_path
from attack_tagger.inference import AttackTagger


def heatmap(scores: dict, catalog: dict, path: Path, title: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not scores:
        return
    ids = list(scores)[:20]
    labels = [f"{t}  {catalog.get(t, {}).get('name', '')[:34]}" for t in ids]
    vals = [scores[t] for t in ids]
    fig, ax = plt.subplots(figsize=(9, max(2.5, 0.42 * len(ids))))
    ax.barh(range(len(ids)), vals, color=plt.cm.Reds([0.4 + 0.5 * v for v in vals]))
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels(labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("confidence")
    ax.set_xlim(0, 1)
    ax.set_title(title, fontsize=11)
    for i, v in enumerate(vals):
        ax.text(v + 0.01, i, f"{v:.2f}", va="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", type=str, default=None)
    ap.add_argument("--file", type=str, default=None)
    ap.add_argument("--model", type=str, default=None)
    ap.add_argument("--out", type=str, default=None)
    args = ap.parse_args()

    cfg = load_config()
    model_dir = args.model or (resolve_path(cfg, "models") / "secbert_final")
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    elif args.text:
        text = args.text
    else:
        text = ("The threat actor sent a spearphishing email with a malicious attachment. "
                "Once opened, the macro uses PowerShell to download a payload. "
                "The malware establishes persistence via a scheduled task and exfiltrates data over HTTPS.")

    tagger = AttackTagger(model_dir)
    preds = tagger.tag_report(text)
    scores = tagger.technique_scores(preds)

    print(f"\n{len(preds)} sentences, {len(scores)} techniques detected:\n")
    for p in preds:
        hits = [f"{t['id']} {t['name']} ({t['score']:.2f})" for t in p["techniques"] if t["hit"]]
        print(f"• {p['sentence'][:90]}")
        print(f"    -> {', '.join(hits) if hits else '(no technique above threshold)'}")

    out = Path(args.out) if args.out else resolve_path(cfg, "figures") / "demo_prediction"
    out.parent.mkdir(parents=True, exist_ok=True)
    layer = tagger.navigator_layer(preds)
    (out.with_suffix(".navigator.json")).write_text(json.dumps(layer, indent=2), encoding="utf-8")
    heatmap(scores, tagger.catalog, out.with_suffix(".png"), "Detected ATT&CK techniques")
    print(f"\nNavigator layer -> {out.with_suffix('.navigator.json')}")
    print(f"heatmap         -> {out.with_suffix('.png')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
