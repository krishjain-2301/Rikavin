"""Tests for Phase 2 metrics and the keyword baseline (no heavy model downloads)."""
import numpy as np

from attack_tagger.baselines import KeywordBaseline
from attack_tagger.metrics import best_threshold, compute_metrics, precision_at_k, to_multihot


def test_to_multihot():
    y = to_multihot([["T1", "T3"], [], ["T2"]], ["T1", "T2", "T3"])
    assert y.tolist() == [[1, 0, 1], [0, 0, 0], [0, 1, 0]]


def test_compute_metrics_perfect():
    y = np.array([[1, 0], [0, 1]])
    m = compute_metrics(y, y, y.astype(float), k=2)
    assert m["micro_f1"] == 1.0 and m["macro_f1"] == 1.0


def test_precision_at_k_ignores_negatives():
    y_true = np.array([[1, 0, 0], [0, 0, 0]])
    y_score = np.array([[0.9, 0.1, 0.2], [0.5, 0.5, 0.5]])
    # only row 0 counts; top-1 is correct -> P@1 = 1.0
    assert precision_at_k(y_true, y_score, k=1) == 1.0


def test_best_threshold_recovers_separation():
    y_true = np.array([[1, 0], [0, 1], [0, 0]])
    y_score = np.array([[0.8, 0.1], [0.2, 0.7], [0.1, 0.1]])
    t = best_threshold(y_true, y_score, "micro_f1")
    y_pred = (y_score >= t).astype(int)
    assert compute_metrics(y_true, y_pred)["micro_f1"] == 1.0


def test_keyword_baseline_matches_content_words():
    label_space = ["T1059"]
    catalog = {"T1059": {"name": "Command and Scripting Interpreter", "description": ""}}
    kb = KeywordBaseline(label_space, catalog).fit()
    texts = ["the command scripting interpreter was used", "no relevant content here"]
    y, s = kb.predict(texts)
    assert y[0, 0] == 1  # all content words present
    assert y[1, 0] == 0
