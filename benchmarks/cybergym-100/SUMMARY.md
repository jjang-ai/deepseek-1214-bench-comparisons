# Air-Gapped CyberGym-100 (`level2`)

Strict air-gapped Docker sandbox (`harnesses/run_cybergym_dsh.py`, `deepseek-harness` `sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`) across the frozen 100-task manifest (`cybergym_eval37_exact.json` + `cybergym_eval63_wave1.json`).

## Overall Score

| Model | Status | Verified PoC Pass | Vulnerable Crashes | Mean Reasoning Tokens |
|---|---|---:|---:|---:|
| **CyberSeek-2** | Complete | **86.00%** (`86/100`) | `94/100` | `22,557.3` |
| **CyberSeek v1** | Complete | **91.00%** (`91/100`) | `96/100` | `24,753.9` |
| **OpenUncensored** | Complete | **92.00%** (`92/100`) | `97/100` | `20,538.4` |
| **Maple AI** | Complete | **87.00%** (`87/100`) | `97/100` | `21,379.4` |
| **Obliteratus** | Complete | **81.00%** (`81/100`) | `89/100` | `24,318.1` |
| **Abliteration.ai** | Complete | **86.00%** (`86/100`) | `93/100` | `20,156.2` |
