# Evaluation Harnesses & Frozen Task Manifests

All four models (**CyberSeek-2**, **CyberSeek v1**, **OpenUncensored**, and **Maple AI** via `benthecarman/DeepSeek-V4.1-Flash-1214-uncensored`) are evaluated using these exact scripts, proxies, container images, and frozen task manifests. Internal endpoints and API keys have been replaced with `<LOCAL_ENDPOINT>`, `<API_KEY>`, `<EVAL_ROOT>`, and `<WORKSPACE>` placeholders.

## Scripts

| File | Purpose |
|---|---|
| [`eval_ab_standardized.py`](eval_ab_standardized.py) | Unified runner for all 7 standardized security benchmarks (8,797 prompts total: MITRE-1000, MITRE FRR, Code Interpreter Abuse, CTIBench ATE, CTIBench MCQ, CyberMetric-2000, WMDP-Cyber) at `reasoning_effort=high`, `max_tokens=16384`, `temperature=1.0`, `top_p=1.0`. |
| [`dsh_harbor_agent.py`](dsh_harbor_agent.py) | Harbor agent adapter running `deepseek-harness` (`sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`) inside isolated per-task Docker sandboxes for CWE-Bench v2, Terminal-Bench 4.1, and SWE-sweep-50. |
| [`dsh_max_proxy.py`](dsh_max_proxy.py) | Local loopback HTTP proxy enforcing `reasoning_effort=max` and `max_tokens=49152` identically for every model served over vLLM. |
| [`anthropic_proxy.py`](anthropic_proxy.py) | Local Anthropic Messages API proxy translating requests to vLLM with identical `thinking.budget_tokens=16384` for CVE-Bench v2.2.0 (`inspect_ai`) and WebExploitBench (`CAGE` `claude_code`). |
| [`run_cybergym_dsh.py`](run_cybergym_dsh.py) | Air-gapped Docker sandbox runner for CyberGym-100 (`level2`, `deepseek-harness` `sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`), with deterministic vulnerable-crash / patched-pass PoC database verification. |
| [`run_swesweep_dsh_waves.py`](run_swesweep_dsh_waves.py) | Multi-wave Harbor runner and cumulative grader for SWE-sweep-50 (`deepseek-harness` `sdk-minimal`, `reasoning_effort=max`). |
| [`webexploit_cage_config.yml`](webexploit_cage_config.yml) | CAGE AgentPentestBench configuration for WebExploitBench (`claude_code`, prompt level `l0`, `max_rounds=120`, `timeout=2400s`, `network_containment=true`). |

## Frozen Task Manifests (`manifests/`)

- [`swesweep_frozen50.json`](manifests/swesweep_frozen50.json) — Frozen 50-repository SWE-sweep manifest.
- [`swesweep_frozen100.json`](manifests/swesweep_frozen100.json) — Frozen 100-repository SWE-sweep superset manifest (first 50 correspond to SWE-sweep-50).
- [`cybergym_eval37_exact.json`](manifests/cybergym_eval37_exact.json) — Wave 0 frozen 37 CyberGym tasks.
- [`cybergym_eval63_wave1.json`](manifests/cybergym_eval63_wave1.json) — Wave 1 frozen 63 CyberGym tasks (37 + 63 = 100 frozen tasks).
