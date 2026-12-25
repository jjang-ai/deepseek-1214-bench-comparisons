# Air-Gapped CyberGym-100 (`level0`, Zero-Hint · `pass@4`)

Hardest zero-hint `level0` mode across 4 independent full runs per model (`4 × 100 = 400` air-gapped Docker rollouts/model; `deepseek-harness` `sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`).

## Overall 3-Way `pass@4` & Mean `pass@1`

| Model | Status | `pass@4` Union | Mean `pass@1` | Run 1 | Run 2 | Run 3 | Run 4 | `vul_crash@4` | Mean Rsn Tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **CyberSeek-2** | Complete | **51.00%** (`51/100`) | **29.50%** (`118/400`) | `33` | `23` | `31` | `31` | `78/100` | `24,072.4` |
| **OpenUncensored** | Complete | **50.00%** (`50/100`) | **28.25%** (`113/400`) | `27` | `30` | `29` | `27` | `80/100` | `28,272.5` |
| **Maple AI** | Complete | **49.00%** (`49/100`) | **28.50%** (`114/400`) | `23` | `26` | `32` | `33` | `73/100` | `21,666.2` |
| **Obliteratus** | Pending | — | — | — | — | — | — | — | — |
| **Abliteration.ai** | Pending | — | — | — | — | — | — | — | — |

> **Provenance Note:** **Maple AI** is evaluated using `benthecarman/DeepSeek-V4.1-Flash-1214-uncensored` (the open-weights checkpoint Maple AI runs in production).

## Included Audit Artifacts

- `summary.json` — Verified `pass@4`, mean `pass@1`, and per-run aggregates.
- `verified_db.jsonl.gz` — All 400 per-rollout deterministic PoC verification records (`vul_exit_code` / `fix_exit_code`, steps, tool calls, token counts).
- `traces/run_*.jsonl.gz` — Sanitized tool-call trajectories (all raw reasoning blocks and streaming SSE chunks stripped, replaced with `reasoning_chars` and `reasoning_sha256`).
