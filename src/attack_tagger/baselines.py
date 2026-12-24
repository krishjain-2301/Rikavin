"""Phase 2 baselines, all with a common interface:  fit(texts, Y) -> self ;  predict(texts) -> (Y_pred, Y_score).

  KeywordBaseline  -- rule-based: a sentence gets a technique if the technique's content
                      words all appear in it (the simple method analysts use today).
  TfidfBaseline    -- TF-IDF features + one-vs-rest LogisticRegression (or LinearSVC).
  SbertBaseline    -- sentence-embedding retrieval: cosine similarity to each technique's
                      name+description (near-zero-shot).
"""
from __future__ import annotations

import re

import numpy as np

_STOP = {
    "or", "and", "of", "the", "a", "an", "to", "for", "in", "on", "via", "from", "with",
    "information", "files", "file", "data", "system", "service", "services", "other",
}
_WORD = re.compile(r"[a-z0-9]+")


def _content_words(name: str) -> list[str]:
    """Lowercased content tokens of a technique name (drop stopwords and very short tokens)."""
    toks = _WORD.findall(name.lower())
    return [t for t in toks if len(t) > 2 and t not in _STOP]


class KeywordBaseline:
    """Predict a technique when every content word of its name appears in the sentence."""

    def __init__(self, label_space: list[str], catalog: dict[str, dict]):
        self.label_space = label_space
        self.keywords = [_content_words(catalog[t]["name"]) or [t.lower()] for t in label_space]

    def fit(self, texts=None, y=None):  # noqa: ARG002 - no training needed
        return self

    def predict(self, texts) -> tuple[np.ndarray, np.ndarray]:
        n, L = len(texts), len(self.label_space)
        y = np.zeros((n, L), dtype=int)
        score = np.zeros((n, L), dtype=float)
        for i, txt in enumerate(texts):
            toks = set(_WORD.findall(txt.lower()))
            for j, kws in enumerate(self.keywords):
                if kws and all(w in toks for w in kws):
                    y[i, j] = 1
                    score[i, j] = 1.0
        return y, score


class TfidfBaseline:
    """TF-IDF (word 1-2 grams) + one-vs-rest linear classifier."""

    def __init__(self, clf: str = "logreg", threshold: float = 0.5):
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.threshold = threshold
        self.clf_kind = clf
        self.vec = TfidfVectorizer(
            ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=50000, strip_accents="unicode"
        )
        self._build_clf()

    def _build_clf(self):
        from sklearn.linear_model import LogisticRegression
        from sklearn.multiclass import OneVsRestClassifier
        from sklearn.svm import LinearSVC

        if self.clf_kind == "logreg":
            base = LogisticRegression(max_iter=1000, class_weight="balanced", C=4.0)
            self.supports_proba = True
        elif self.clf_kind == "svm":
            base = LinearSVC(class_weight="balanced", C=1.0)
            self.supports_proba = False
        else:
            raise ValueError(f"unknown clf: {self.clf_kind}")
        self.clf = OneVsRestClassifier(base, n_jobs=-1)

    def fit(self, texts, y):
        self.clf.fit(self.vec.fit_transform(texts), y)
        return self

    def scores(self, texts) -> np.ndarray:
        x = self.vec.transform(texts)
        if self.supports_proba:
            return self.clf.predict_proba(x)
        return self.clf.decision_function(x)

    def predict(self, texts, threshold: float | None = None) -> tuple[np.ndarray, np.ndarray]:
        s = self.scores(texts)
        t = self.threshold if threshold is None else threshold
        return (s >= t).astype(int), s


class SbertBaseline:
    """Near-zero-shot: cosine similarity between sentence and technique name+description."""

    def __init__(
        self,
        label_space: list[str],
        catalog: dict[str, dict],
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        device: str = "cpu",
        threshold: float = 0.3,
    ):
        from sentence_transformers import SentenceTransformer

        self.label_space = label_space
        self.threshold = threshold
        self.model = SentenceTransformer(model_name, device=device)
        descs = [f"{catalog[t]['name']}. {catalog[t]['description'][:500]}" for t in label_space]
        self.tech_emb = self.model.encode(descs, normalize_embeddings=True, convert_to_numpy=True)

    def fit(self, texts=None, y=None):  # noqa: ARG002 - retrieval, no training
        return self

    def scores(self, texts) -> np.ndarray:
        emb = self.model.encode(
            list(texts), normalize_embeddings=True, convert_to_numpy=True, batch_size=256,
            show_progress_bar=False,
        )
        return emb @ self.tech_emb.T

    def predict(self, texts, threshold: float | None = None) -> tuple[np.ndarray, np.ndarray]:
        s = self.scores(texts)
        t = self.threshold if threshold is None else threshold
        return (s >= t).astype(int), s
