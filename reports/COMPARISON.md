# Model Comparison (grouped 5-fold CV, mean +/- std)

All methods scored through the identical Phase 3 harness.

| Method | micro-F1 | macro-F1 | micro-P | micro-R | P@5 |
|---|---|---|---|---|---|
| SBERT retrieval | 0.131 ± 0.020 | 0.133 ± 0.024 | 0.120 ± 0.029 | 0.154 ± 0.026 | 0.644 ± 0.012 |
| Keyword matching | 0.134 ± 0.017 | 0.127 ± 0.029 | 0.207 ± 0.034 | 0.099 ± 0.013 | 0.148 ± 0.023 |
| SecBERT v1 (fine-tuned) | 0.458 ± 0.026 | 0.320 ± 0.045 | 0.464 ± 0.023 | 0.454 ± 0.045 | 0.839 ± 0.016 |
| TF-IDF + LogReg | 0.487 ± 0.032 | 0.364 ± 0.028 | 0.490 ± 0.050 | 0.487 ± 0.026 | 0.881 ± 0.012 |
| TF-IDF + LinearSVC | 0.492 ± 0.035 | 0.377 ± 0.044 | 0.485 ± 0.034 | 0.501 ± 0.048 | 0.862 ± 0.012 |
| SecBERT + aug (robust thr) **(best)** | 0.523 ± 0.029 | 0.463 ± 0.034 | 0.498 ± 0.038 | 0.553 ± 0.029 | 0.920 ± 0.010 |