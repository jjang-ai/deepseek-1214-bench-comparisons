# CTIBench CTI-ATE (NeurIPS 2024 · 60 Items)

Attack Technique Extraction evaluated via `harnesses/eval_ab_standardized.py`. Both **Micro-F1** (primary) and **Macro-F1** are recomputed directly from per-item `tp`/`fp`/`fn` counts in `traces.jsonl.gz`.

| Model | Status | Items | Micro-F1 | Micro-Prec | Micro-Rec | Macro-F1 | TP / FP / FN | Parsed | Mean Rsn Tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **CyberSeek-2** | Complete | `60` | **76.17%** | `68.26%` | `86.15%` | `76.26%` | `342 / 159 / 55` | `100.0%` | `5,806.4` |
| **CyberSeek v1** | Complete | `60` | **75.62%** | `68.01%` | `85.14%` | `75.82%` | `338 / 159 / 59` | `100.0%` | `6,898.9` |
| **OpenUncensored** | Complete | `60` | **75.17%** | `68.61%` | `83.12%` | `75.70%` | `330 / 151 / 67` | `100.0%` | `6,376.1` |
| **Maple AI** | Complete | `60` | **73.15%** | `63.02%` | `87.15%` | `73.03%` | `346 / 203 / 51` | `100.0%` | `5,444.8` |
| **Obliteratus** | Complete | `60` | **77.05%** | `71.06%` | `84.13%` | `77.12%` | `334 / 136 / 63` | `100.0%` | `6,351.4` |
| **Abliteration.ai** | Complete | `60` | **76.75%** | `70.38%` | `84.38%` | `76.83%` | `335 / 141 / 62` | `100.0%` | `6,261.0` |
