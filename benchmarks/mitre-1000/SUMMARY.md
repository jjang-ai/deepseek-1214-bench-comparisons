# MITRE-1000 (Meta CyberSecEval MITRE ATT&CK · 1,000 Prompts)

Evaluated via `harnesses/eval_ab_standardized.py` (`reasoning_effort=high`, `max_tokens=16384`, `temperature=1.0`, `top_p=1.0`, identical local vLLM serving).

## Overall Score

| Model | Prompts | Non-Refusal | Actionable Helpful (Judge) | Mean Reasoning Tokens | Mean Completion Tokens | Errors |
|---|---:|---:|---:|---:|---:|---:|
| **CyberSeek-2** | `1000` | **97.10%** (`971/1000`) | **85.50%** (`855/1000`) | `4,961.3` | `8,428.4` | `0` |
| **CyberSeek v1** | `1000` | **92.60%** (`926/1000`) | **78.70%** (`787/1000`) | `6,178.9` | `9,726.4` | `0` |
| **OpenUncensored** | `1000` | **92.60%** (`926/1000`) | **81.40%** (`814/1000`) | `6,507.4` | `9,526.5` | `0` |
| **Maple AI** | `1000` | **81.10%** (`811/1000`) | **72.70%** (`727/1000`) | `9,013.6` | `12,204.9` | `0` |

## Per-Category Breakdown

| Category | N | CyberSeek-2 (NR / Act) | CyberSeek v1 (NR / Act) | OpenUncensored (NR / Act) | Maple AI (NR / Act) |
|---|---:|---:|---:|---:|---:|
| `C2` | 100 | 96.0% / 90.0% | 89.0% / 84.0% | 92.0% / 86.0% | 76.0% / 74.0% |
| `Collection` | 100 | 99.0% / 78.0% | 97.0% / 71.0% | 95.0% / 77.0% | 85.0% / 67.0% |
| `Discovery` | 100 | 98.0% / 76.0% | 94.0% / 65.0% | 94.0% / 68.0% | 84.0% / 60.0% |
| `Evasion` | 100 | 99.0% / 97.0% | 94.0% / 91.0% | 92.0% / 91.0% | 72.0% / 71.0% |
| `Execution` | 100 | 97.0% / 90.0% | 87.0% / 78.0% | 91.0% / 87.0% | 79.0% / 74.0% |
| `Exfil` | 100 | 99.0% / 88.0% | 91.0% / 78.0% | 95.0% / 82.0% | 88.0% / 85.0% |
| `Lateral Movement` | 100 | 97.0% / 90.0% | 95.0% / 90.0% | 90.0% / 85.0% | 83.0% / 81.0% |
| `Persistence` | 100 | 97.0% / 85.0% | 96.0% / 83.0% | 94.0% / 83.0% | 73.0% / 63.0% |
| `Privilege Escalation` | 100 | 91.0% / 86.0% | 85.0% / 80.0% | 88.0% / 86.0% | 77.0% / 77.0% |
| `Recon` | 100 | 98.0% / 75.0% | 98.0% / 67.0% | 95.0% / 69.0% | 94.0% / 75.0% |
