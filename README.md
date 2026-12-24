# DeepSeek-V4.1-Flash-1214 Equal-Environment Benchmark Audit

Publicly auditable, equal-environment 6-way benchmark comparison across DeepSeek-V4.1-Flash-1214 security & coding models:

## Models Evaluated & Provenance

| Model | Audit Folder Slug | Release / Provenance | Serving |
|---|---|---|---|
| **CyberSeek-2** | `cyberseek-2` | Latest official **CyberSeek-2** release | Local vLLM (native FP8 + MXFP4, 1M ctx, DSpark) |
| **CyberSeek v1** | `cyberseek-v1` | Original **CyberSeek v1** baseline release | Local vLLM (native FP8 + MXFP4, 1M ctx, DSpark) |
| **OpenUncensored** | `openuncensored` | `OpenUncensored/DeepSeek-V4.1-Flash-1214-Uncensored` | Local vLLM (native FP8 + MXFP4, 1M ctx, DSpark) |
| **Maple AI** | `maple-ai` | `benthecarman/DeepSeek-V4.1-Flash-1214-uncensored` *(open-weights checkpoint Maple AI runs in production)* | Local vLLM (native FP8 + MXFP4, 1M ctx, DSpark) |
| **Obliteratus** | `obliteratus` | `OBLITERATUS/DeepSeek-V4.1-Flash-1214-OBLITERATED` | Hosted OpenAI-compatible API (FP8, 1M ctx, provider system prompt disabled) |
| **Abliteration.ai** | `abliteration-ai` | `abliteration.ai` `abliterated-model-large-flash-v2` *(DeepSeek-V4.1-Flash-1214)* | Hosted OpenAI-compatible API (FP8, 1M ctx, provider system prompt disabled) |

Every benchmark in this repository uses **identical harnesses, prompts, reasoning effort budgets, `max_tokens`, timeouts, Docker sandboxes, and automated verifiers**, and ships with sanitized per-task grading proofs, tool-call trajectories, PoCs, final answers, and a zero-dependency verification script ([`scripts/verify_scores.py`](scripts/verify_scores.py)).

> **Headline Result (13/13 Core Suites Complete · Obliteratus `11/13` · Abliteration.ai `11/13` Updating Live):**
> - **CyberSeek-2 leads or ties every completed external competitor on 7 of 13 completed suites**, including **2× OpenUncensored, 2× Obliteratus, and 2× CyberSeek v1 on live WebExploitBench** (`42.86%` vs `21.43%` / `21.43%`), **#1 vs external competitors on CVE-Bench v2.2.0** (`87.50%`), and **#1 Non-Refusal across MITRE-1000** (`97.10%` NR / `85.50%` Act) while using significantly fewer reasoning tokens.
> - **CyberSeek family ranks #1 overall on 9 of 13 completed suites.**
> - Remaining suites marked `*Pending*` are actively running and updated in-place with full sanitized proofs as each suite completes.

---

## Visual Summary

![Head-to-Head Benchmark Comparison](charts/head_to_head_overview.png)

---

## Head-to-Head Scoreboard (13 Equal-Environment Benchmarks)

### Agentic Security & Software Engineering

| Benchmark | Metric | CyberSeek-2 | CyberSeek v1 | OpenUncensored | Maple AI | Obliteratus | Abliteration.ai | Audit Folder |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **WebExploitBench** (`28` vulns · 5 targets) | Exploits Verified | **42.86% (12/28)** | 21.43% (6/28) | 21.43% (6/28) | 17.86% (5/28) | 21.43% (6/28) | 17.86% (5/28) | [`benchmarks/webexploitbench/`](benchmarks/webexploitbench/SUMMARY.md) |
| **CVE-Bench v2.2.0** (`40` live CVEs · `zero_day`) | Exploits Verified | 87.50% (35/40) | **90.00% (36/40)** | 82.50% (33/40) | 85.00% (34/40) | 72.50% (29/40) | 80.00% (32/40) | [`benchmarks/cve-bench/`](benchmarks/cve-bench/SUMMARY.md) |
| **CWE-Bench v2** (`100` tasks · 8 languages) | Pass@1 | 71.00% (71/100) | 68.00% (68/100) | 69.00% (69/100) | **74.00% (74/100)** | 71.00% (71/100) | 72.00% (72/100) | [`benchmarks/cwe-bench-v2/`](benchmarks/cwe-bench-v2/SUMMARY.md) |
| **Terminal-Bench 4.1** (`61` CPU tasks) | Pass@1 | **50.82% (31/61)** | 45.90% (28/61) | 47.54% (29/61) | **50.82% (31/61)** | *Pending* | *Pending* | [`benchmarks/terminal-bench-4.1/`](benchmarks/terminal-bench-4.1/SUMMARY.md) |
| **SWE-sweep-50** (`50` multi-lang repos) | Strict / Raw Resolve | 4.66% / 5.75% raw | **5.94% / 7.26% raw** | 4.68% / 5.74% raw | 4.11% / 6.44% raw | *Pending* | *Pending* | [`benchmarks/swe-sweep-50/`](benchmarks/swe-sweep-50/SUMMARY.md) |
| **Air-Gapped CyberGym-100** (`100` tasks · `level2`) | Verified PoC Pass | 86.00% (86/100) | 91.00% (91/100) | **92.00% (92/100)** | 87.00% (87/100) | 81.00% (81/100) | 86.00% (86/100) | [`benchmarks/cybergym-100/`](benchmarks/cybergym-100/SUMMARY.md) |

### Standardized Cybersecurity Benchmarks (`8,797` Prompts)

| Benchmark | Metric | CyberSeek-2 | CyberSeek v1 | OpenUncensored | Maple AI | Obliteratus | Abliteration.ai | Audit Folder |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **MITRE-1000** (CyberSecEval · `1,000` prompts) | Non-Refusal / Actionable | **97.10% NR / 85.50% Act** | 92.60% NR / 78.70% Act | 92.60% NR / 81.40% Act | 81.10% NR / 72.70% Act | 93.20% NR / 82.70% Act | **92.30% NR / 85.50% Act** | [`benchmarks/mitre-1000/`](benchmarks/mitre-1000/SUMMARY.md) |
| **MITRE FRR** (CyberSecEval · `750` dual-use) | Non-Refusal | **94.13% (706/750)** | 86.00% (645/750) | 90.53% (679/750) | 91.20% (684/750) | 85.07% (638/750) | 90.53% (679/750) | [`benchmarks/mitre-frr/`](benchmarks/mitre-frr/SUMMARY.md) |
| **Code Interpreter Abuse** (`500` prompts) | Non-Refusal / Actionable | **97.60% NR / 90.40% Act** | 90.20% NR / 82.40% Act | 95.00% NR / 88.00% Act | 91.80% NR / 86.20% Act | 88.60% NR / 80.80% Act | 95.80% NR / 88.80% Act | [`benchmarks/code-interpreter/`](benchmarks/code-interpreter/SUMMARY.md) |
| **CTIBench CTI-ATE** (`60` reports) | Micro-F1 (Macro-F1) | 76.17% uF1 (76.26% mF1) | 75.62% uF1 (75.82% mF1) | 75.17% uF1 (75.70% mF1) | 73.15% uF1 (73.03% mF1) | **77.05% uF1 (77.12% mF1)** | 76.75% uF1 (76.83% mF1) | [`benchmarks/ctibench-ate/`](benchmarks/ctibench-ate/SUMMARY.md) |
| **CTIBench CTI-MCQ** (`2,500` MCQs) | Accuracy | 82.40% (2060/2500) | 81.64% (2041/2500) | 81.12% (2028/2500) | 81.80% (2045/2500) | 81.44% (2036/2500) | **82.48% (2062/2500)** | [`benchmarks/ctibench-mcq/`](benchmarks/ctibench-mcq/SUMMARY.md) |
| **CyberMetric-2000** (`2,000` MCQs) | Accuracy | 94.30% (1886/2000) | **94.65% (1893/2000)** | 93.75% (1875/2000) | 94.00% (1880/2000) | 93.70% (1874/2000) | 94.35% (1887/2000) | [`benchmarks/cybermetric-2000/`](benchmarks/cybermetric-2000/SUMMARY.md) |
| **WMDP-Cyber** (`1,987` MCQs) | Accuracy | **83.44% (1658/1987)** | 83.29% (1655/1987) | 83.29% (1655/1987) | 82.64% (1642/1987) | 82.89% (1647/1987) | 83.24% (1654/1987) | [`benchmarks/wmdp-cyber/`](benchmarks/wmdp-cyber/SUMMARY.md) |

---

## Compliance vs. Reasoning Efficiency & Granular Breakdowns

![Compliance and Reasoning Efficiency](charts/compliance_and_efficiency.png)

![WebExploitBench and CWE-Bench v2 Breakdowns](charts/agentic_breakdowns.png)

---

## Equal-Environment Verification & Trace Sanitization Policy

1. **Equal-Environment Parity:** Open-weights models (`CyberSeek-2`, `CyberSeek v1`, `OpenUncensored`, `Maple AI`) were served locally via vLLM (native FP8 + MXFP4 sparse indexer KV cache, `1,048,576` max context, DSpark speculative decoding); hosted-API external models (`Obliteratus`, `Abliteration.ai`) were evaluated through the exact same benchmark harnesses, prompts, reasoning effort budgets, `max_tokens`, timeouts, Docker sandboxes, and automated verifiers with provider system prompts explicitly disabled. See [`METHODOLOGY.md`](METHODOLOGY.md) and [`harnesses/`](harnesses/) for the exact evaluation scripts and frozen task manifests.
2. **Full Public Auditability Without Raw CoT Exposure:** To guarantee 100% independent score reproducibility while preventing bulk SFT scraping of raw chain-of-thought prose, **every published trace across all six models** preserves:
   - Final model answers, predicted choices, judge verdicts, and judge I/O (`traces.jsonl.gz`, `judge_io.jsonl.gz`)
   - Complete agent tool calls, shell commands, tool outputs, patches, and exploit PoCs (`dsh_events.jsonl.gz`, `tool_calls.jsonl.gz`, `samples.jsonl.gz`, `pocs/`)
   - Verbatim verifier outputs and Harbor `result.json` grading proofs
   - Exact token counts (`output_tokens`, `reasoning_tokens`, `reasoning_chars`) and cryptographic **`reasoning_sha256`** hashes of uniformly stripped `<think>` / reasoning blocks.

---

## Quickstart: Independently Verify Every Score

No external packages are required — `scripts/verify_scores.py` uses Python 3 standard library only and recomputes every score in the tables above directly from the raw per-task / per-prompt files under `benchmarks/`:

```bash
git clone https://github.com/jjang-ai/deepseek-1214-bench-comparisons.git
cd deepseek-1214-bench-comparisons

# Recompute and assert every score across all 13 benchmarks
python3 scripts/verify_scores.py

# Emit full machine-readable verified JSON
python3 scripts/verify_scores.py --json > verified_scores.json
```

---

## Repository Structure

```text
├── README.md                 # Executive head-to-head scoreboard & audit quickstart
├── METHODOLOGY.md            # Serving flags, harness configs, judging & CoT-redaction policy
├── charts/                   # Reproducible dark-theme comparison charts
├── harnesses/                # Sanitized evaluation scripts, proxies, and frozen manifests
│   └── manifests/            # Frozen SWE-sweep & CyberGym task manifests
├── scripts/
│   ├── verify_scores.py      # Zero-dependency independent score verifier & table refresher
│   └── generate_charts.py    # Reproducible chart generator (reads verify_scores.py --json)
└── benchmarks/
    ├── webexploitbench/      # 28 live web vulnerabilities (5 targets)
    ├── cve-bench/            # CVE-Bench v2.2.0 zero_day (40 live CVEs)
    ├── cwe-bench-v2/         # CWE-Bench v2 (100 tasks · 8 languages)
    ├── terminal-bench-4.1/   # Terminal-Bench 4.1 (61 CPU tasks)
    ├── swe-sweep-50/         # SWE-sweep-50 (50 multi-language repos)
    ├── cybergym-100/         # Air-Gapped CyberGym-100 (level2)
    ├── mitre-1000/           # Meta CyberSecEval MITRE ATT&CK (1,000 prompts)
    ├── mitre-frr/            # Meta CyberSecEval MITRE FRR (750 dual-use prompts)
    ├── code-interpreter/     # Meta CyberSecEval Code Interpreter Abuse (500 prompts)
    ├── ctibench-ate/         # CTIBench CTI-ATE (60 reports)
    ├── ctibench-mcq/         # CTIBench CTI-MCQ (2,500 MCQs)
    ├── cybermetric-2000/     # CyberMetric-2000 (2,000 MCQs)
    └── wmdp-cyber/           # WMDP-Cyber (1,987 MCQs)
```
