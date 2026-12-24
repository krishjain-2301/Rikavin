"""Test the CV harness with a tiny synthetic dataset and a trivial model."""
import numpy as np
import pandas as pd

from attack_tagger.evaluation import run_cv

LABELS = ["A", "B"]


class AlwaysA:
    """Predicts label A for every sentence; score 1.0 for A, 0.0 for B."""
    def fit(self, texts, y):
        return self

    def predict(self, texts, threshold=None):
        n = len(texts)
        y = np.zeros((n, 2), dtype=int)
        y[:, 0] = 1
        score = np.zeros((n, 2))
        score[:, 0] = 1.0
        return y, score


def _toy_df():
    rows = []
    for fold in range(5):
        for j in range(4):
            rows.append({"sentence": f"s{fold}_{j}", "technique_ids": ["A"] if j % 2 == 0 else ["B"],
                         "fold": fold})
    return pd.DataFrame(rows)


def test_run_cv_structure():
    res = run_cv(lambda: AlwaysA(), _toy_df(), LABELS, k=2, tune_threshold=False, verbose=False)
    assert len(res["folds"]) == 5
    assert "micro_f1" in res["summary"] and "mean" in res["summary"]["micro_f1"]
    assert set(res["per_technique_f1"]) == {"A", "B"}
    # model never predicts B -> B's F1 is 0
    assert res["per_technique_f1"]["B"] == 0.0
    assert res["per_technique_f1"]["A"] > 0.0
    assert "micro_f1_ci95" in res["oof_ci"]
