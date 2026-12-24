# Phase 3 Evaluation Results (grouped 5-fold CV)

Official baseline numbers: **mean +/- std** over 5 report-grouped folds. Thresholds tuned per fold on a held-out validation fold. 95% CIs are bootstrap over out-of-fold predictions.

| Method | micro-F1 | macro-F1 | micro-P | micro-R | P@5 |
|---|---|---|---|---|---|
| Keyword matching | 0.134 ± 0.017 | 0.127 ± 0.029 | 0.207 ± 0.034 | 0.099 ± 0.013 | 0.148 ± 0.023 |
| TF-IDF + LogReg | 0.487 ± 0.032 | 0.364 ± 0.028 | 0.490 ± 0.050 | 0.487 ± 0.026 | 0.881 ± 0.012 |
| TF-IDF + LinearSVC | 0.492 ± 0.035 | 0.377 ± 0.044 | 0.485 ± 0.034 | 0.501 ± 0.048 | 0.862 ± 0.012 |
| SBERT retrieval | 0.131 ± 0.020 | 0.133 ± 0.024 | 0.120 ± 0.029 | 0.154 ± 0.026 | 0.644 ± 0.012 |

## Bootstrap 95% CIs (out-of-fold micro-F1)

| Method | micro-F1 95% CI | macro-F1 95% CI |
|---|---|---|
| Keyword matching | [0.122, 0.147] | [0.117, 0.152] |
| TF-IDF + LogReg | [0.478, 0.502] | [0.372, 0.406] |
| TF-IDF + LinearSVC | [0.485, 0.509] | [0.385, 0.421] |
| SBERT retrieval | [0.123, 0.139] | [0.132, 0.154] |

## Per-technique F1 — best baseline (TF-IDF + LinearSVC, out-of-fold)

Best 10 and worst 10 techniques:

| Technique | Name | F1 |
|---|---|---|
| T1021 | Remote Services | 0.706 |
| T1003 | OS Credential Dumping | 0.701 |
| T1548 | Abuse Elevation Control Mechanism | 0.680 |
| T1140 | Deobfuscate/Decode Files or Information | 0.678 |
| T1574 | Hijack Execution Flow | 0.662 |
| T1053 | Scheduled Task/Job | 0.616 |
| T1055 | Process Injection | 0.615 |
| T1110 | Brute Force | 0.600 |
| T1047 | Windows Management Instrumentation | 0.588 |
| T1059 | Command and Scripting Interpreter | 0.585 |
| T1518 | Software Discovery | 0.213 |
| T1068 | Exploitation for Privilege Escalation | 0.182 |
| T1074 | Data Staged | 0.133 |
| T1036 | Masquerading | 0.125 |
| T1005 | Data from Local System | 0.116 |
| T1210 | Exploitation of Remote Services | 0.105 |
| T1012 | Query Registry | 0.067 |
| T1072 | Software Deployment Tools | 0.000 |
| T1564 | Hide Artifacts | 0.000 |
| T1569 | System Services | 0.000 |