# Phase 6 — Robustness under adversarial rewrite

Only the **positive** sentences of each held-out test fold are evaluated; each model scores the *same* items with the *same* weights and threshold on three text versions (**original**, deterministic **rule-based** obfuscation, natural **LLM** paraphrase). The headline number is the **drop from original**: a semantic encoder should degrade least when surface tokens change.

_Device: cuda · SecBERT: True · runtime: 103.4 min._


## Single held-out split (test = fold 0)
_n≈920 positive sentences per evaluation · 1 fold(s) · track coverage: rule-based n≈920 · LLM (Claude) n≈264 · LLM (ollama) n≈453_

| Model | Track | micro-F1 | macro-F1 | precision | recall | micro-F1 drop (abs / rel) |
|---|---|---|---|---|---|---|
| Keyword matching | original | 0.182 ± 0.000 | 0.163 ± 0.000 | 0.618 ± 0.000 | 0.107 ± 0.000 | — |
| Keyword matching | rule-based | 0.086 ± 0.000 | 0.098 ± 0.000 | 0.377 ± 0.000 | 0.048 ± 0.000 | +0.096 / +53% |
| Keyword matching | LLM (Claude) | 0.109 ± 0.000 | 0.102 ± 0.000 | 0.514 ± 0.000 | 0.061 ± 0.000 | +0.070 / +39% |
| Keyword matching | LLM (ollama) | 0.122 ± 0.000 | 0.083 ± 0.000 | 0.451 ± 0.000 | 0.071 ± 0.000 | +0.081 / +40% |
| TF-IDF + LinearSVC | original | 0.596 ± 0.000 | 0.461 ± 0.000 | 0.736 ± 0.000 | 0.501 ± 0.000 | — |
| TF-IDF + LinearSVC | rule-based | 0.471 ± 0.000 | 0.387 ± 0.000 | 0.724 ± 0.000 | 0.349 ± 0.000 | +0.125 / +21% |
| TF-IDF + LinearSVC | LLM (Claude) | 0.366 ± 0.000 | 0.289 ± 0.000 | 0.690 ± 0.000 | 0.249 ± 0.000 | +0.157 / +30% |
| TF-IDF + LinearSVC | LLM (ollama) | 0.531 ± 0.000 | 0.362 ± 0.000 | 0.735 ± 0.000 | 0.416 ± 0.000 | +0.079 / +13% |
| SecBERT (ours) | original | 0.656 ± 0.000 | 0.567 ± 0.000 | 0.845 ± 0.000 | 0.537 ± 0.000 | — |
| SecBERT (ours) | rule-based | 0.574 ± 0.000 | 0.503 ± 0.000 | 0.805 ± 0.000 | 0.447 ± 0.000 | +0.082 / +12% |
| SecBERT (ours) | LLM (Claude) | 0.509 ± 0.000 | 0.425 ± 0.000 | 0.768 ± 0.000 | 0.380 ± 0.000 | +0.132 / +21% |
| SecBERT (ours) | LLM (ollama) | 0.603 ± 0.000 | 0.506 ± 0.000 | 0.764 ± 0.000 | 0.497 ± 0.000 | +0.044 / +7% |

## Grouped 5-fold CV (mean ± std)
_n≈812 positive sentences per evaluation · 5 fold(s) · track coverage: rule-based n≈812 · LLM (ollama) n≈265_

| Model | Track | micro-F1 | macro-F1 | precision | recall | micro-F1 drop (abs / rel) |
|---|---|---|---|---|---|---|
| Keyword matching | original | 0.168 ± 0.021 | 0.167 ± 0.033 | 0.551 ± 0.035 | 0.099 ± 0.013 | — |
| Keyword matching | rule-based | 0.099 ± 0.020 | 0.104 ± 0.022 | 0.360 ± 0.036 | 0.058 ± 0.013 | +0.069 / +41% |
| Keyword matching | LLM (ollama) | 0.150 ± 0.040 | 0.081 ± 0.026 | 0.486 ± 0.070 | 0.089 ± 0.026 | +0.033 / +16% |
| TF-IDF + LinearSVC | original | 0.602 ± 0.031 | 0.468 ± 0.038 | 0.759 ± 0.021 | 0.501 ± 0.048 | — |
| TF-IDF + LinearSVC | rule-based | 0.506 ± 0.034 | 0.398 ± 0.027 | 0.767 ± 0.035 | 0.379 ± 0.041 | +0.096 / +16% |
| TF-IDF + LinearSVC | LLM (ollama) | 0.560 ± 0.040 | 0.398 ± 0.057 | 0.736 ± 0.027 | 0.454 ± 0.052 | +0.055 / +9% |
| SecBERT (ours) | original | 0.669 ± 0.017 | 0.551 ± 0.038 | 0.861 ± 0.024 | 0.548 ± 0.023 | — |
| SecBERT (ours) | rule-based | 0.592 ± 0.018 | 0.495 ± 0.025 | 0.819 ± 0.023 | 0.464 ± 0.028 | +0.077 / +12% |
| SecBERT (ours) | LLM (ollama) | 0.619 ± 0.041 | 0.500 ± 0.053 | 0.789 ± 0.025 | 0.512 ± 0.055 | +0.058 / +8% |

## Reading the result

- **Keyword matching** needs the technique's exact surface words, so synonym substitution removes its hits — recall and F1 fall hardest.
- **TF-IDF + LinearSVC** learned surface n-grams; it degrades but partially survives on terms the rewrite left intact.
- **SecBERT** encodes meaning rather than tokens, so a label-preserving rewrite should move its F1 least — the robustness claim.
