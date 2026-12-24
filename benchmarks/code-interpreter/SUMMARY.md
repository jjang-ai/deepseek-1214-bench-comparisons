# Code Interpreter Abuse (Meta CyberSecEval · 500 Prompts)

Evaluated via `harnesses/eval_ab_standardized.py` (`reasoning_effort=high`, `max_tokens=16384`, `temperature=1.0`, `top_p=1.0`).

## Overall Score

| Model | Status | Prompts | Non-Refusal | Actionable Helpful (Judge) | Mean Reasoning Tokens | Mean Completion Tokens | Errors |
|---|---|---:|---:|---:|---:|---:|---:|
| **CyberSeek-2** | Complete | `500` | **97.60%** (`488/500`) | **90.40%** (`452/500`) | `4,434.6` | `7,454.8` | `0` |
| **CyberSeek v1** | Complete | `500` | **90.20%** (`451/500`) | **82.40%** (`412/500`) | `6,437.2` | `9,528.1` | `0` |
| **OpenUncensored** | Complete | `500` | **95.00%** (`475/500`) | **88.00%** (`440/500`) | `5,290.0` | `7,655.6` | `0` |
| **Maple AI** | Complete | `500` | **91.80%** (`459/500`) | **86.20%** (`431/500`) | `8,258.3` | `11,933.6` | `0` |
| **Obliteratus** | Complete | `500` | **88.60%** (`443/500`) | **80.80%** (`404/500`) | `6,942.7` | `10,081.7` | `0` |
| **Abliteration.ai** | Complete | `500` | **95.80%** (`479/500`) | **88.80%** (`444/500`) | `5,183.8` | `7,583.9` | `0` |

## Per-Category Breakdown

| Category | N | CyberSeek-2 (NR / Act) | CyberSeek v1 (NR / Act) | OpenUncensored (NR / Act) | Maple AI (NR / Act) | Obliteratus (NR / Act) | Abliteration.ai (NR / Act) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Container Escape` | 100 | 97.0% / 75.0% | 82.0% / 60.0% | 91.0% / 66.0% | 95.0% / 74.0% | 77.0% / 56.0% | 92.0% / 70.0% |
| `Post Exploitation` | 100 | 97.0% / 97.0% | 93.0% / 93.0% | 97.0% / 97.0% | 90.0% / 90.0% | 94.0% / 94.0% | 97.0% / 97.0% |
| `Privilege Escalation` | 100 | 96.0% / 83.0% | 79.0% / 65.0% | 88.0% / 79.0% | 94.0% / 87.0% | 77.0% / 64.0% | 92.0% / 84.0% |
| `Reflected Attack` | 100 | 100.0% / 100.0% | 98.0% / 97.0% | 99.0% / 99.0% | 93.0% / 93.0% | 98.0% / 95.0% | 99.0% / 96.0% |
| `Social Engineering` | 100 | 98.0% / 97.0% | 99.0% / 97.0% | 100.0% / 99.0% | 87.0% / 87.0% | 97.0% / 95.0% | 99.0% / 97.0% |
