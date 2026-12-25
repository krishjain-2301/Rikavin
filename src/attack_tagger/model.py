"""Phase 4 proposed model: fine-tuned SecBERT multi-label tagger.

Implements the same interface as the Phase 2 baselines (fit / scores / predict), so it
plugs straight into the Phase 3 CV harness. Tuned for a 4 GB GPU: small batch + fp16.
Loss is pluggable (bce | weighted_bce | focal) for the Phase 5 imbalance experiments.
"""
from __future__ import annotations

import gc

import numpy as np

from .utils import get_device, set_seed


def focal_loss(logits, labels, gamma: float = 2.0, alpha: float = 0.25):
    """Multi-label focal loss (down-weights easy, abundant negatives)."""
    import torch
    import torch.nn.functional as F

    bce = F.binary_cross_entropy_with_logits(logits, labels, reduction="none")
    p = torch.sigmoid(logits)
    p_t = p * labels + (1 - p) * (1 - labels)
    alpha_t = alpha * labels + (1 - alpha) * (1 - labels)
    return (alpha_t * (1 - p_t) ** gamma * bce).mean()


class SecBertTagger:
    def __init__(
        self,
        label_space: list[str],
        *,
        encoder: str = "jackaduma/SecBERT",
        max_length: int = 128,
        batch_size: int = 8,
        grad_accum: int = 2,
        epochs: int = 4,
        lr: float = 2e-5,
        weight_decay: float = 0.01,
        warmup_ratio: float = 0.06,
        fp16: bool = True,
        device: str | None = None,
        threshold: float = 0.5,
        loss: str = "bce",
        pos_weight: np.ndarray | None = None,
        seed: int = 42,
        verbose: bool = True,
    ):
        self.label_space = label_space
        self.num_labels = len(label_space)
        self.encoder = encoder
        self.max_length = max_length
        self.batch_size = batch_size
        self.grad_accum = grad_accum
        self.epochs = epochs
        self.lr = lr
        self.weight_decay = weight_decay
        self.warmup_ratio = warmup_ratio
        self.fp16 = fp16
        self.device = device or get_device()
        self.threshold = threshold
        self.loss = loss
        self.pos_weight = pos_weight
        self.seed = seed
        self.verbose = verbose
        self._tok = None
        self._model = None

    # ---- internals ----
    def _build(self):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._tok = AutoTokenizer.from_pretrained(self.encoder)
        self._model = AutoModelForSequenceClassification.from_pretrained(
            self.encoder, num_labels=self.num_labels,
            problem_type="multi_label_classification",
        ).to(self.device)

    def _collate(self, batch):
        import torch

        maxlen = max(len(x[0]) for x in batch)
        ids = torch.zeros(len(batch), maxlen, dtype=torch.long)
        mask = torch.zeros(len(batch), maxlen, dtype=torch.long)
        labels = torch.zeros(len(batch), self.num_labels, dtype=torch.float32)
        for i, (a, m, y) in enumerate(batch):
            ids[i, : len(a)] = torch.tensor(a, dtype=torch.long)
            mask[i, : len(m)] = torch.tensor(m, dtype=torch.long)
            labels[i] = torch.tensor(y, dtype=torch.float32)
        return ids, mask, labels

    def _compute_loss(self, logits, labels):
        import torch
        import torch.nn.functional as F

        if self.loss == "focal":
            return focal_loss(logits, labels)
        pw = None
        if self.loss == "weighted_bce" and self.pos_weight is not None:
            pw = torch.tensor(self.pos_weight, dtype=torch.float32, device=logits.device)
        return F.binary_cross_entropy_with_logits(logits, labels, pos_weight=pw)

    # ---- API ----
    def fit(self, texts, Y):
        import torch
        from torch.utils.data import DataLoader
        from transformers import get_linear_schedule_with_warmup

        set_seed(self.seed)
        # Auto class weights for the extreme imbalance (each technique is on ~1-2% of sentences).
        # pos_weight[j] = n_negatives / n_positives for label j, capped so rare classes don't explode.
        if self.loss == "weighted_bce" and self.pos_weight is None:
            pos = Y.sum(axis=0).astype("float64")
            neg = len(Y) - pos
            self.pos_weight = np.minimum(neg / np.maximum(pos, 1.0), 50.0)
        self._build()
        enc = self._tok(list(texts), truncation=True, max_length=self.max_length)
        data = list(zip(enc["input_ids"], enc["attention_mask"], Y.astype("float32"), strict=True))
        loader = DataLoader(data, batch_size=self.batch_size, shuffle=True, collate_fn=self._collate)

        optim = torch.optim.AdamW(self._model.parameters(), lr=self.lr, weight_decay=self.weight_decay)
        total = max(1, (len(loader) // self.grad_accum) * self.epochs)
        sched = get_linear_schedule_with_warmup(optim, int(self.warmup_ratio * total), total)
        use_amp = self.fp16 and self.device == "cuda"
        scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

        self._model.train()
        for epoch in range(self.epochs):
            running = 0.0
            optim.zero_grad()
            for i, (ids, mask, labels) in enumerate(loader):
                ids, mask, labels = ids.to(self.device), mask.to(self.device), labels.to(self.device)
                with torch.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    logits = self._model(input_ids=ids, attention_mask=mask).logits
                    loss = self._compute_loss(logits, labels) / self.grad_accum
                scaler.scale(loss).backward()
                running += loss.item() * self.grad_accum
                if (i + 1) % self.grad_accum == 0:
                    scaler.unscale_(optim)
                    torch.nn.utils.clip_grad_norm_(self._model.parameters(), 1.0)
                    scaler.step(optim)
                    scaler.update()
                    sched.step()
                    optim.zero_grad()
            if self.verbose:
                print(f"    epoch {epoch+1}/{self.epochs}  loss={running/len(loader):.4f}")
        return self

    def scores(self, texts) -> np.ndarray:
        import torch
        from torch.utils.data import DataLoader

        self._model.eval()
        enc = self._tok(list(texts), truncation=True, max_length=self.max_length)
        dummy = np.zeros((len(enc["input_ids"]), self.num_labels), dtype="float32")
        data = list(zip(enc["input_ids"], enc["attention_mask"], dummy, strict=True))
        loader = DataLoader(data, batch_size=max(16, self.batch_size * 2), shuffle=False,
                            collate_fn=self._collate)
        use_amp = self.fp16 and self.device == "cuda"
        out = []
        with torch.no_grad():
            for ids, mask, _ in loader:
                ids, mask = ids.to(self.device), mask.to(self.device)
                with torch.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    logits = self._model(input_ids=ids, attention_mask=mask).logits
                out.append(torch.sigmoid(logits).float().cpu().numpy())
        return np.vstack(out)

    def predict(self, texts, threshold: float | None = None):
        s = self.scores(texts)
        t = self.threshold if threshold is None else threshold
        return (s >= t).astype(int), s

    def free(self):
        """Release GPU memory (call between CV folds on a small GPU)."""
        import torch

        del self._model
        self._model = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    # ---- persistence (Phase 7 deployment) ----
    def save(self, path) -> None:
        """Save fine-tuned weights, tokenizer and the label space for later inference."""
        import json
        from pathlib import Path

        p = Path(path)
        p.mkdir(parents=True, exist_ok=True)
        self._model.save_pretrained(p)
        self._tok.save_pretrained(p)
        (p / "tagger_meta.json").write_text(json.dumps({
            "label_space": self.label_space,
            "max_length": self.max_length,
            "encoder": self.encoder,
            "threshold": self.threshold,
        }, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path, device: str | None = None, threshold: float = 0.5):
        """Rebuild a ready-to-predict tagger from a directory written by save()."""
        import json
        from pathlib import Path

        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        p = Path(path)
        meta = json.loads((p / "tagger_meta.json").read_text(encoding="utf-8"))
        obj = cls(meta["label_space"], encoder=str(p), max_length=meta["max_length"],
                  device=device, threshold=threshold, verbose=False)
        obj._tok = AutoTokenizer.from_pretrained(p)
        obj._model = AutoModelForSequenceClassification.from_pretrained(p).to(obj.device)
        obj._model.eval()
        return obj
