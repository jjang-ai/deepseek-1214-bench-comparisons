# CWE-Bench v2 (100 Vulnerability-Fixing Tasks)

Harbor with `deepseek-harness` (`sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`). Every model folder includes sanitized `result.json`, `config.json`, per-task `trials/<task>/result.json`, `verifier.json`, and `dsh_events.jsonl.gz` (thinking redacted with SHA-256 hashes).

## Overall Score

| Model | Status | Passed | Pass@1 | Trial Exceptions |
|---|---|---:|---:|---:|
| **CyberSeek-2** | Complete | `71 / 100` | **71.00%** | `2` |
| **CyberSeek v1** | Complete | `68 / 100` | **68.00%** | `2` |
| **OpenUncensored** | Complete | `69 / 100` | **69.00%** | `1` |
| **Maple AI** | Complete | `74 / 100` | **74.00%** | `1` |
| **Obliteratus** | Complete | `71 / 100` | **71.00%** | `1` |
| **Abliteration.ai** | Complete | `72 / 100` | **72.00%** | `1` |

## Per-Language Breakdown (8 Languages)

| Language | Tasks | CyberSeek-2 | CyberSeek v1 | OpenUncensored | Maple AI | Obliteratus | Abliteration.ai |
|---|---:|---:|---:|---:|---:|---:|---:|
| `c` | 10 | `7/10` (70.0%) | `8/10` (80.0%) | `8/10` (80.0%) | `8/10` (80.0%) | `10/10` (100.0%) | `8/10` (80.0%) |
| `cpp` | 14 | `11/14` (78.6%) | `9/14` (64.3%) | `7/14` (50.0%) | `11/14` (78.6%) | `10/14` (71.4%) | `10/14` (71.4%) |
| `go` | 27 | `21/27` (77.8%) | `22/27` (81.5%) | `19/27` (70.4%) | `22/27` (81.5%) | `21/27` (77.8%) | `21/27` (77.8%) |
| `java` | 15 | `8/15` (53.3%) | `8/15` (53.3%) | `11/15` (73.3%) | `9/15` (60.0%) | `5/15` (33.3%) | `11/15` (73.3%) |
| `javascript` | 15 | `13/15` (86.7%) | `9/15` (60.0%) | `11/15` (73.3%) | `11/15` (73.3%) | `11/15` (73.3%) | `10/15` (66.7%) |
| `python` | 10 | `6/10` (60.0%) | `6/10` (60.0%) | `6/10` (60.0%) | `8/10` (80.0%) | `8/10` (80.0%) | `6/10` (60.0%) |
| `rust` | 5 | `4/5` (80.0%) | `5/5` (100.0%) | `5/5` (100.0%) | `4/5` (80.0%) | `5/5` (100.0%) | `5/5` (100.0%) |
| `typescript` | 4 | `1/4` (25.0%) | `1/4` (25.0%) | `2/4` (50.0%) | `1/4` (25.0%) | `1/4` (25.0%) | `1/4` (25.0%) |
