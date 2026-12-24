# Phase 1 Data Report

Canonical dataset for the Topic 20 ATT&CK tagger (TRAM multi-label + ATT&CK STIX 17.1).

## Overview

- Sentences: **19131**
- Labelled (>=1 technique): **4062** (21.2%)  |  Negatives (no technique): **15069** (78.8%)
- Source reports (group key): **151**
- Label space: **49** techniques (min 10 examples each)
- Multi-label: up to **15** techniques per sentence

## Splits (grouped by report -> no leakage)

| Split | Sentences | Reports | % positive |
|---|---|---|---|
| train | 13557 | 105 | 21.2% |
| val | 1633 | 15 | 23.5% |
| test | 3941 | 31 | 20.4% |

## 5-fold grouped CV (for mean +/- std reporting)

| Fold | Sentences | Reports |
|---|---|---|
| 0 | 3827 | 30 |
| 1 | 3823 | 31 |
| 2 | 3827 | 30 |
| 3 | 3826 | 30 |
| 4 | 3828 | 30 |

## Class imbalance (top 15 of label space)

| Technique | Name | Tactic(s) | Count |
|---|---|---|---|
| T1027 | Obfuscated Files or Information | Defense Evasion | 677 |
| T1140 | Deobfuscate/Decode Files or Information | Defense Evasion | 466 |
| T1059 | Command and Scripting Interpreter | Execution | 357 |
| T1055 | Process Injection | Defense Evasion, Privilege Escalation | 278 |
| T1105 | Ingress Tool Transfer | Command and Control | 261 |
| T1106 | Native API | Execution | 207 |
| T1078 | Valid Accounts | Defense Evasion, Persistence, Privilege Escalation, Initial Access | 161 |
| T1090 | Proxy | Command and Control | 149 |
| T1071 | Application Layer Protocol | Command and Control | 148 |
| T1082 | System Information Discovery | Discovery | 123 |
| T1053 | Scheduled Task/Job | Execution, Persistence, Privilege Escalation | 118 |
| T1003 | OS Credential Dumping | Credential Access | 112 |
| T1112 | Modify Registry | Defense Evasion, Persistence | 107 |
| T1021 | Remote Services | Lateral Movement | 99 |
| T1204 | User Execution | Execution | 96 |

Rarest classes: T1068 (10), T1072 (10), T1564 (16), T1210 (17), T1552 (22)
