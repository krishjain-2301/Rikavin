# Phase 2 Baseline Results

Evaluated on the held-out **test** split (3941 sentences, 49 techniques). Thresholds tuned on validation. Single run (Phase 3 adds 5-fold mean +/- std).

| Baseline | micro-F1 | macro-F1 | micro-P | micro-R | P@5 | thr |
|---|---|---|---|---|---|---|
| Keyword matching | 0.092 | 0.081 | 0.158 | 0.065 | 0.102 | - |
| TF-IDF + LogReg | 0.480 | 0.424 | 0.434 | 0.536 | 0.856 | 0.3752 |
| TF-IDF + LinearSVC | 0.492 | 0.443 | 0.446 | 0.548 | 0.848 | -0.3508 |
| SBERT retrieval | 0.102 | 0.122 | 0.124 | 0.086 | 0.627 | 0.5076 |

micro-F1 weights every sentence equally (dominated by common techniques); macro-F1 averages the 49 techniques equally (punishes ignoring rare ones).