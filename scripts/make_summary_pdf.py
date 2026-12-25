"""Build the Phase 5 and Phase 6 one-page summary PDFs in docs/.

reportlab lives in the GLOBAL python on this machine, so run with plain `python`, NOT .venv:
    python scripts/make_summary_pdf.py --phase 6     # reads reports/robustness_results.json
    python scripts/make_summary_pdf.py --phase 5
    python scripts/make_summary_pdf.py --phase all
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
REPORTS = REPO / "reports"

INK = colors.HexColor("#0f1523")
BRAND = colors.HexColor("#0284c7")
MUTED = colors.HexColor("#64748b")
LINE = colors.HexColor("#cbd5e1")


def styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle("H1", parent=ss["Title"], fontSize=19, textColor=INK, spaceAfter=2))
    ss.add(ParagraphStyle("Sub", parent=ss["Normal"], fontSize=9.5, textColor=MUTED, spaceAfter=8))
    ss.add(ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12.5, textColor=BRAND, spaceBefore=8, spaceAfter=3))
    ss.add(ParagraphStyle("Body", parent=ss["Normal"], fontSize=9.6, leading=13.5, textColor=INK))
    ss.add(ParagraphStyle("Small", parent=ss["Normal"], fontSize=8.3, leading=11, textColor=MUTED))
    return ss


def table(data, col_widths=None, highlight_rows=None):
    t = Table(data, colWidths=col_widths, hAlign="LEFT")
    style = [
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.6),
        ("FONT", (0, 1), (-1, -1), "Helvetica", 8.6),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    for r in highlight_rows or []:
        style.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#e0f2fe")))
        style.append(("FONT", (0, r), (-1, r), "Helvetica-Bold", 8.6))
    t.setStyle(TableStyle(style))
    return t


def header(story, ss, title, subtitle):
    story.append(Paragraph(title, ss["H1"]))
    story.append(Paragraph(subtitle, ss["Sub"]))
    story.append(HRFlowable(width="100%", thickness=1.1, color=BRAND, spaceAfter=8))


# ---------------------------------------------------------------- Phase 5
def phase5(ss):
    story = []
    header(story, ss, "Phase 5 — Imbalance handling: augmentation + per-class thresholds",
           "Rikavin / Topic 20 · fine-tuned SecBERT vs baselines · grouped 5-fold CV (mean ± std)")
    story.append(Paragraph(
        "The proposed model is <b>SecBERT</b> (jackaduma/SecBERT) fine-tuned for multi-label "
        "technique tagging. Phase 5 adds (a) <b>data augmentation</b> (+21,941 training sentences from "
        "ATT&amp;CK procedure examples and paraphrases) and (b) <b>per-class decision thresholds</b> "
        "tuned on a held-out validation fold, to attack the extreme class imbalance (each technique "
        "fires on ~1–2% of sentences). Every method is scored through the one shared harness.", ss["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph("Headline results (micro / macro-F1, 5-fold CV)", ss["H2"]))
    story.append(table([
        ["Method", "micro-F1", "macro-F1", "P@5", "notes"],
        ["Keyword matching", "0.09", "—", "—", "surface rule baseline"],
        ["TF-IDF + LinearSVC", "0.492 ± 0.035", "0.377", "—", "strong classical baseline (bar to beat)"],
        ["SecBERT v1 (Phase 4)", "0.458", "0.320", "—", "weighted-BCE, trailed baseline"],
        ["SecBERT + augmentation (global thr)", "0.523 ± 0.029", "0.463 ± 0.034", "0.920", "beats all baselines"],
        ["SecBERT + aug (robust per-class thr)", "0.515 ± 0.033", "0.460 ± 0.035", "0.920", "per-class std 0.125→0.033"],
    ], col_widths=[62 * mm, 26 * mm, 26 * mm, 16 * mm, 50 * mm], highlight_rows=[4]))
    story.append(Spacer(1, 6))
    story.append(Paragraph("What moved the needle", ss["H2"]))
    for b in [
        "<b>Core claim met:</b> SecBERT+augmentation beats TF-IDF+SVM by <b>+0.031 micro</b> and "
        "<b>+0.086 macro</b> F1 on identical folds.",
        "<b>Rare classes rescued:</b> techniques with F1 = 0 fell from <b>8 → 1</b>; macro-F1 (which weights "
        "rare classes equally) rose most.",
        "<b>Stability:</b> support-gated + shrunk per-class thresholds cut per-class threshold std from "
        "0.125 to 0.033; bootstrap 95% CI for micro-F1 = [0.507, 0.530].",
        "<b>Reproducible:</b> per-fold val/test scores cached (reports/secbert_final_scores.npz); "
        "retune_thresholds.py reproduces the threshold study instantly without retraining.",
    ]:
        story.append(Paragraph("• " + b, ss["Body"]))
        story.append(Spacer(1, 2))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Hardware: RTX 3050 Laptop (4 GB), fp16, batch 8 × grad-accum 2, max-len 128. ~92 min per "
        "augmented 5-fold run.", ss["Small"]))
    return story


# ---------------------------------------------------------------- Phase 6
def _fmt(d):
    return f"{d['mean']:.3f} ± {d['std']:.3f}" if isinstance(d, dict) else f"{d:.3f}"


TRACK_LABEL = {"rule": "rule-based", "llm": "LLM (Claude)", "ollama": "LLM (ollama)"}
MODEL_LABEL = {"keyword": "Keyword", "tfidf_svm": "TF-IDF+SVC", "secbert": "SecBERT (ours)"}


def _scope_table(scope):
    rows = [["Model", "Track", "micro-F1", "macro-F1", "recall", "micro-F1 drop (abs / rel)"]]
    hi = []
    for name, res in scope["results"].items():
        for track in ["original"] + scope["rewrite_tracks"]:
            tr = res["tracks"].get(track)
            if not tr:
                continue
            if track == "original":
                drop = "—"
            else:
                dd = res["drop_vs_original"][track]["micro_f1"]
                drop = f"{dd['abs']['mean']:+.3f} / {dd['rel']['mean']*100:+.0f}%"
            label = MODEL_LABEL.get(name, name)
            rows.append([label, TRACK_LABEL.get(track, track), _fmt(tr["micro_f1"]),
                         _fmt(tr["macro_f1"]), _fmt(tr["recall"]), drop])
            if name == "secbert" and track != "original":
                hi.append(len(rows) - 1)
    return rows, hi


def phase6(ss):
    data = json.loads((REPORTS / "robustness_results.json").read_text(encoding="utf-8"))
    story = []
    header(story, ss, "Phase 6 — Robustness under adversarial rewrite",
           "Does a semantic encoder survive rewrites that break surface matching? · positives-only slice")
    story.append(Paragraph(
        "Each model scores the <b>same</b> held-out positive sentences on three text versions with the "
        "<b>same</b> weights and threshold: the <b>original</b>, a deterministic <b>rule-based</b> obfuscation "
        "(synonyms, passive voice, euphemism, IOC defanging), and natural <b>LLM paraphrases</b> — one set "
        "authored by Claude and one generated locally by <b>llama3.2:3b via promptfoo + ollama</b> "
        "(both frozen in data/raw/). The headline is the <b>drop from original</b>: a meaning-based model "
        "should degrade least when only the words change.", ss["Body"]))

    for scope_key, title in [("single", "Single held-out split (test = fold 0)"),
                             ("cv", "Grouped 5-fold CV (mean ± std)")]:
        if scope_key not in data:
            continue
        sc = data[scope_key]
        cov = ", ".join(f"{TRACK_LABEL.get(t,t)} n≈{sc['coverage'].get(t,'?')}" for t in sc["rewrite_tracks"])
        story.append(Spacer(1, 5))
        story.append(Paragraph(f"{title}", ss["H2"]))
        story.append(Paragraph(f"n≈{sc['n_pos_per_eval']} positive sentences · {sc['folds']} fold(s) · "
                               f"coverage: {cov}", ss["Small"]))
        rows, hi = _scope_table(sc)
        story.append(table(rows, col_widths=[26 * mm, 26 * mm, 26 * mm, 26 * mm, 22 * mm, 42 * mm],
                           highlight_rows=hi))

    story.append(Spacer(1, 7))
    story.append(Paragraph("Reading the result", ss["H2"]))
    for b in [
        "<b>Keyword matching</b> needs the technique's exact surface words, so synonym substitution "
        "removes its hits — its F1 and recall collapse hardest.",
        "<b>TF-IDF + LinearSVC</b> learned surface n-grams; it degrades but partly survives on terms a "
        "rewrite leaves intact.",
        "<b>SecBERT</b> encodes meaning, not tokens, so a label-preserving rewrite should move its F1 the "
        "least — the robustness claim (SecBERT rows highlighted).",
        "Two independent paraphrasers (Claude and a local llama3.2:3b) are used so the effect is not an "
        "artefact of one generator; the rule-based track is deterministic and fully ablatable for the viva.",
    ]:
        story.append(Paragraph("• " + b, ss["Body"]))
        story.append(Spacer(1, 2))
    meta = data.get("_meta", {})
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        f"Harness: scripts/run_robustness.py · device {meta.get('device','?')} · "
        f"runtime {meta.get('minutes','?')} min · frozen corpus data/raw/redteam/.", ss["Small"]))
    return story


def build(phase: str):
    ss = styles()
    DOCS.mkdir(exist_ok=True)
    jobs = []
    if phase in ("5", "all"):
        jobs.append(("Rikavin_Phase5_Summary.pdf", phase5(ss)))
    if phase in ("6", "all"):
        jobs.append(("Rikavin_Phase6_Summary.pdf", phase6(ss)))
    for fname, story in jobs:
        doc = SimpleDocTemplate(str(DOCS / fname), pagesize=A4,
                                leftMargin=16 * mm, rightMargin=16 * mm,
                                topMargin=14 * mm, bottomMargin=12 * mm,
                                title=fname.replace("_", " ").replace(".pdf", ""))
        doc.build(story)
        print(f"wrote {DOCS / fname}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["5", "6", "all"], default="all")
    build(ap.parse_args().phase)
