// Static project results, transcribed verbatim from RESULTS.md (the single shared
// evaluation harness: grouped 5-fold CV, mean ± std). Keep in sync with RESULTS.md.
// Source of truth: D:/Projects/AI For CyberSec/RESULTS.md

export interface MethodScore {
  method: string;
  micro: number;
  macro: number;
  p5: number;
  ours?: boolean;
  zeroShot?: boolean;
}

// §2 Main comparison (grouped 5-fold CV) — micro-F1 / macro-F1 / P@5
export const COMPARISON: MethodScore[] = [
  { method: "Keyword matching", micro: 0.134, macro: 0.127, p5: 0.148 },
  { method: "SBERT retrieval (zero-shot)", micro: 0.131, macro: 0.133, p5: 0.644, zeroShot: true },
  { method: "SecBERT v1 (weighted-BCE)", micro: 0.458, macro: 0.32, p5: 0.839 },
  { method: "TF-IDF + LogReg", micro: 0.487, macro: 0.364, p5: 0.881 },
  { method: "TF-IDF + LinearSVC", micro: 0.492, macro: 0.377, p5: 0.862 },
  { method: "SecBERT + augmentation", micro: 0.523, macro: 0.463, p5: 0.92, ours: true },
];

export const HEADLINE = {
  micro: 0.523,
  microStd: 0.029,
  macro: 0.463,
  macroStd: 0.034,
  p5: 0.92,
  ci: [0.507, 0.53] as [number, number],
  deltaMicro: 0.031, // vs TF-IDF + LinearSVC
  deltaMacro: 0.086,
  zerosBefore: 8,
  zerosAfter: 1,
  baseline: "TF-IDF + LinearSVC",
};

// §3 Robustness — relative micro-F1 drop under adversarial rewrite (lower = better)
export interface RobustnessRow {
  track: string;
  scope: string;
  keyword: number;
  tfidf: number;
  secbert: number;
}
export const ROBUSTNESS: RobustnessRow[] = [
  { track: "Rule-based", scope: "single split", keyword: 53, tfidf: 21, secbert: 12 },
  { track: "Rule-based", scope: "5-fold CV", keyword: 41, tfidf: 16, secbert: 12 },
  { track: "LLM — Claude", scope: "single split", keyword: 39, tfidf: 30, secbert: 21 },
  { track: "LLM — ollama", scope: "single split", keyword: 40, tfidf: 13, secbert: 7 },
  { track: "LLM — ollama", scope: "5-fold CV", keyword: 16, tfidf: 9, secbert: 8 },
];

// §1 Dataset
export const DATASET = {
  sentences: 19131,
  reports: 151,
  techniques: 49,
  positivePct: 21,
  augment: 21941,
  perTechniquePct: "1–2%",
};

export const HARDWARE = "RTX 3050 Laptop · 4 GB · fp16 · batch 8 × grad-accum 2 · max-len 128";

// Methodology pipeline stages
export const PIPELINE = [
  { k: "01", t: "Threat report", d: "Raw CTI prose — a blog post, incident write-up or advisory, pasted or uploaded." },
  { k: "02", t: "Sentence split", d: "A CTI-aware splitter breaks the report into sentences, merging IOC/abbreviation fragments." },
  { k: "03", t: "SecBERT encoder", d: "A security-domain BERT, fine-tuned for multi-label classification over 49 techniques." },
  { k: "04", t: "Per-class thresholds", d: "Each technique has its own tuned decision threshold so rare behaviours aren't lost." },
  { k: "05", t: "ATT&CK techniques", d: "Techniques above threshold, ranked by confidence and grouped by tactic." },
  { k: "06", t: "Navigator + CSV", d: "Export an ATT&CK Navigator layer and a CSV for downstream analysis." },
];
