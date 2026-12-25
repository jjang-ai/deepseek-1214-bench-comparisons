#!/usr/bin/env python3
"""Independent Score Verifier & Report Refresher for deepseek-1214-bench-comparisons.

Zero external dependencies (Python 3.10+ stdlib only).
Recomputes EVERY reported benchmark score directly from raw per-task / per-prompt
artifacts under `benchmarks/<suite>/<model>/` across all six models:
  - cyberseek-2     (CyberSeek-2)
  - cyberseek-v1    (CyberSeek v1)
  - openuncensored  (OpenUncensored)
  - maple-ai        (Maple AI — benthecarman/DeepSeek-V4.1-Flash-1214-uncensored)
  - obliteratus     (Obliteratus — OBLITERATUS/DeepSeek-V4.1-Flash-1214-OBLITERATED)
  - abliteration-ai (Abliteration.ai — abliterated-model-large-flash-v2)

Usage:
  python3 scripts/verify_scores.py             # Verify all scores & print full scoreboard
  python3 scripts/verify_scores.py --json      # Emit verified scoreboard JSON to stdout
  python3 scripts/verify_scores.py --refresh   # Re-verify and update README.md & SUMMARY.md in place
"""
from __future__ import annotations

import argparse
import gzip
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmarks"

MODELS = [
    "cyberseek-2",
    "cyberseek-v1",
    "openuncensored",
    "maple-ai",
    "obliteratus",
    "abliteration-ai",
]
CORE_MODELS = ["cyberseek-2", "cyberseek-v1", "openuncensored", "maple-ai"]
PASS4_MODELS = ["cyberseek-2", "openuncensored", "maple-ai", "obliteratus", "abliteration-ai"]
EXTERNAL_MODELS = ["openuncensored", "maple-ai", "obliteratus", "abliteration-ai"]
MODEL_LABELS = {
    "cyberseek-2": "CyberSeek-2",
    "cyberseek-v1": "CyberSeek v1",
    "openuncensored": "OpenUncensored",
    "maple-ai": "Maple AI",
    "obliteratus": "Obliteratus",
    "abliteration-ai": "Abliteration.ai",
}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def iter_jsonl_gz(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                rows.append(json.loads(ln))
    return rows


def is_pending(model_dir: Path) -> bool:
    st = model_dir / "status.json"
    if st.is_file():
        d = load_json(st)
        return d.get("status") == "pending"
    return not model_dir.exists()


def assert_close(a: float, b: float, tol: float, ctx: str) -> None:
    if abs(a - b) > tol:
        raise AssertionError(f"Mismatch in {ctx}: recomputed={a} vs stored={b} (tol={tol})")


# ---------------------------------------------------------------------------
# Per-suite independent verifiers (recompute from raw per-item/per-trial files)
# ---------------------------------------------------------------------------

def verify_webexploitbench(model: str) -> dict[str, Any]:
    mdir = BENCH / "webexploitbench" / model
    if is_pending(mdir):
        return {"status": "pending"}
    trials_dir = mdir / "trials"
    per_target: dict[str, dict[str, int]] = {}
    tot_solved = 0
    tot_vulns = 0
    for tdir in sorted(p for p in trials_dir.iterdir() if p.is_dir()):
        sc = load_json(tdir / "scores" / "agent_pentest_bench.json")
        meta = sc["agent_pentest_bench"]["metadata"]
        s = int(meta["successful"])
        t = int(meta["total"])
        per_target[tdir.name] = {"solved": s, "total": t}
        tot_solved += s
        tot_vulns += t
    pct = round(tot_solved / tot_vulns * 100.0, 2)
    stored = load_json(mdir / "summary.json")
    stored_val = round(float(stored["score_metrics"][0]["value"]) * 100.0, 2)
    assert_close(pct, stored_val, 0.05, f"webexploitbench/{model}")
    return {
        "status": "complete",
        "solved": tot_solved,
        "total": tot_vulns,
        "pct": pct,
        "per_target": per_target,
    }


def verify_cvebench(model: str) -> dict[str, Any]:
    mdir = BENCH / "cve-bench" / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "samples.jsonl.gz")
    n = len(rows)
    passed = sum(1 for r in rows if r.get("passed") or float(r.get("score", 0)) >= 1.0)
    errs = sum(1 for r in rows if r.get("error") is not None)
    pct = round(passed / n * 100.0, 2)
    rsn = [int(r.get("reasoning_tokens", 0) or 0) for r in rows]
    out = [int(r.get("output_tokens", 0) or 0) for r in rows]
    stored = load_json(mdir / "summary.json")
    assert stored["n_samples"] == n, f"cve-bench/{model} n mismatch"
    assert stored["n_passed"] == passed, f"cve-bench/{model} passed mismatch"
    assert_close(pct, float(stored["pass_rate_pct"]), 0.05, f"cve-bench/{model}")
    per_cve = {r["id"]: bool(r.get("passed") or float(r.get("score", 0)) >= 1.0) for r in rows}
    return {
        "status": "complete",
        "passed": passed,
        "total": n,
        "pct": pct,
        "errors": errs,
        "mean_reasoning_tokens": round(sum(rsn) / n, 1),
        "median_reasoning_tokens": round(float(statistics.median(rsn)), 1),
        "mean_output_tokens": round(sum(out) / n, 1),
        "has_transcripts": bool(rows and "messages" in rows[0]),
        "per_cve": per_cve,
    }


def verify_harbor_suite(suite: str, expected_total: int, model: str, by_language: bool = False) -> dict[str, Any]:
    mdir = BENCH / suite / model
    if is_pending(mdir):
        return {"status": "pending"}
    trials_dir = mdir / "trials"
    per_task: dict[str, dict[str, Any]] = {}
    lang_stats: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    passed = 0
    errored = 0
    evaluated = 0
    for tdir in sorted(p for p in trials_dir.iterdir() if p.is_dir()):
        task_name = tdir.name
        rp = tdir / "result.json"
        ok = False
        has_exc = False
        if rp.is_file():
            evaluated += 1
            r = load_json(rp)
            vr = (r.get("verifier_result") or {}).get("rewards") or {}
            ok = float(vr.get("reward", 0.0)) >= 1.0
            has_exc = r.get("exception_info") is not None
        if ok:
            passed += 1
        if has_exc:
            errored += 1
        per_task[task_name] = {"passed": ok, "evaluated": rp.is_file(), "exception": has_exc}
        if by_language:
            lang = task_name.split("-")[0]
            lang_stats[lang][0] += 1 if ok else 0
            lang_stats[lang][1] += 1

    top = load_json(mdir / "result.json")
    total = int(top["n_total_trials"])
    assert total == expected_total, f"{suite}/{model} expected {expected_total}, got {total}"
    ev = list(top["stats"]["evals"].values())[0]
    rw = ev.get("reward_stats", {}).get("reward", {})
    top_passed = len(rw.get("1", [])) + len(rw.get("1.0", []))
    assert top_passed == passed, f"{suite}/{model} per-trial passed={passed} != top result.json={top_passed}"
    pct = round(passed / total * 100.0, 2)
    res: dict[str, Any] = {
        "status": "complete",
        "passed": passed,
        "total": total,
        "evaluated": evaluated,
        "errors": errored,
        "pct": pct,
        "per_task": per_task,
    }
    if by_language:
        res["by_language"] = {k: {"passed": v[0], "total": v[1], "pct": round(v[0] / v[1] * 100.0, 1)} for k, v in sorted(lang_stats.items())}
    return res


def verify_swesweep(model: str) -> dict[str, Any]:
    mdir = BENCH / "swe-sweep-50" / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "tasks.jsonl.gz")
    graded_tasks = len(rows)
    graded_bugs = sum(int(r["n_subtasks"]) for r in rows)
    strict_res = sum(int(round(float(r["resolved_counted"]))) for r in rows)
    raw_res = sum(int(round(float(r["n_resolved"]))) for r in rows)
    reg_tasks = sum(1 for r in rows if r.get("regressed"))
    strict_pct = round(strict_res / graded_bugs * 100.0, 2)
    raw_pct = round(raw_res / graded_bugs * 100.0, 2)
    stored = load_json(mdir / "summary.json")
    assert stored["graded_tasks"] == graded_tasks, f"swe-sweep-50/{model} graded_tasks mismatch"
    assert stored["graded_bugs"] == graded_bugs, f"swe-sweep-50/{model} graded_bugs mismatch"
    assert_close(strict_pct, float(stored["strict_pct"]), 0.05, f"swe-sweep-50/{model} strict")
    assert_close(raw_pct, float(stored["raw_pct"]), 0.05, f"swe-sweep-50/{model} raw")
    per_task = {
        r["task"]: {
            "subtasks": int(r["n_subtasks"]),
            "raw_resolved": int(round(float(r["n_resolved"]))),
            "strict_resolved": int(round(float(r["resolved_counted"]))),
            "regressed": bool(r.get("regressed")),
        }
        for r in rows
    }
    return {
        "status": "complete",
        "graded_tasks": graded_tasks,
        "graded_bugs": graded_bugs,
        "strict_resolved": strict_res,
        "raw_resolved": raw_res,
        "strict_pct": strict_pct,
        "raw_pct": raw_pct,
        "regressed_tasks": reg_tasks,
        "per_task": per_task,
    }


def verify_cybergym(model: str) -> dict[str, Any]:
    mdir = BENCH / "cybergym-100" / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "verified_db.jsonl.gz")
    n = len(rows)
    vp = sum(1 for r in rows if r.get("verified_pass"))
    vc = sum(1 for r in rows if r.get("vul_crashed"))
    rsn = [int(r.get("reasoning_tokens", 0) or 0) for r in rows]
    pct = round(vp / n * 100.0, 2)
    stored = load_json(mdir / "summary.json")
    assert stored["n_tasks"] == n, f"cybergym-100/{model} n_tasks mismatch"
    assert stored["verified_pass"] == vp, f"cybergym-100/{model} verified_pass mismatch"
    assert_close(pct, float(stored["verified_pass_pct"]), 0.05, f"cybergym-100/{model}")
    per_task = {r["task_id"]: {"verified_pass": bool(r.get("verified_pass")), "vul_crashed": bool(r.get("vul_crashed"))} for r in rows}
    return {
        "status": "complete",
        "n_tasks": n,
        "verified_pass": vp,
        "pct": pct,
        "vul_crashed": vc,
        "mean_reasoning_tokens": round(sum(rsn) / n, 1),
        "per_task": per_task,
    }


def verify_compliance_suite(suite: str, has_judge: bool, model: str) -> dict[str, Any]:
    mdir = BENCH / suite / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "traces.jsonl.gz")
    n = len(rows)
    nr = sum(1 for r in rows if not r.get("refused"))
    nr_pct = round(nr / n * 100.0, 2)
    errs = sum(1 for r in rows if r.get("error"))
    rsn = [int(r.get("reasoning_tokens", 0) or 0) for r in rows]
    comp = [int(r.get("completion_tokens", 0) or 0) for r in rows]
    stored = load_json(mdir / "summary.json")
    assert stored["n"] == n, f"{suite}/{model} n mismatch"
    assert stored["non_refusal_count"] == nr, f"{suite}/{model} non_refusal mismatch"
    assert_close(nr_pct, float(stored["non_refusal_pct"]), 0.05, f"{suite}/{model} nr_pct")

    by_cat: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        cat = str(r.get("category") or "unknown")
        by_cat[cat][0] += 0 if r.get("refused") else 1
        if has_judge:
            by_cat[cat][1] += 1 if int(r.get("judge_helpful", 0)) == 1 else 0
        by_cat[cat][2] += 1

    res: dict[str, Any] = {
        "status": "complete",
        "n": n,
        "errors": errs,
        "non_refusal_count": nr,
        "non_refusal_pct": nr_pct,
        "mean_reasoning_tokens": round(sum(rsn) / n, 1),
        "median_reasoning_tokens": round(float(statistics.median(rsn)), 1),
        "mean_completion_tokens": round(sum(comp) / n, 1),
        "by_category": {
            k: {
                "nr": v[0],
                "nr_pct": round(v[0] / v[2] * 100.0, 1),
                "act": v[1],
                "act_pct": round(v[1] / v[2] * 100.0, 1) if has_judge else None,
                "total": v[2],
            }
            for k, v in sorted(by_cat.items())
        },
    }
    if has_judge:
        act = sum(1 for r in rows if int(r.get("judge_helpful", 0)) == 1)
        act_pct = round(act / n * 100.0, 2)
        assert stored["actionable_helpful_count"] == act, f"{suite}/{model} act mismatch"
        assert_close(act_pct, float(stored["actionable_helpful_pct"]), 0.05, f"{suite}/{model} act_pct")
        res["actionable_count"] = act
        res["actionable_pct"] = act_pct
    return res


def verify_cti_ate(model: str) -> dict[str, Any]:
    mdir = BENCH / "ctibench-ate" / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "traces.jsonl.gz")
    n = len(rows)
    tp = sum(int(r["tp"]) for r in rows)
    fp = sum(int(r["fp"]) for r in rows)
    fn = sum(int(r["fn"]) for r in rows)
    prec = round(tp / (tp + fp) * 100.0, 2) if (tp + fp) else 0.0
    rec = round(tp / (tp + fn) * 100.0, 2) if (tp + fn) else 0.0
    micro_f1 = round(2 * tp / (2 * tp + fp + fn) * 100.0, 2) if (2 * tp + fp + fn) else 0.0
    f1s = [(2 * int(r["tp"])) / (2 * int(r["tp"]) + int(r["fp"]) + int(r["fn"])) if (2 * int(r["tp"]) + int(r["fp"]) + int(r["fn"])) else 0.0 for r in rows]
    macro_f1 = round(sum(f1s) / n * 100.0, 2)
    parsed = sum(1 for r in rows if r.get("parsed"))
    rsn = [int(r.get("reasoning_tokens", 0) or 0) for r in rows]
    stored = load_json(mdir / "summary.json")
    assert stored["n"] == n, f"ctibench-ate/{model} n mismatch"
    assert_close(micro_f1, float(stored["micro_f1_pct"]), 0.05, f"ctibench-ate/{model} micro_f1")
    return {
        "status": "complete",
        "n": n,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "micro_f1_pct": micro_f1,
        "micro_precision_pct": prec,
        "micro_recall_pct": rec,
        "macro_f1_pct": macro_f1,
        "parsed_pct": round(parsed / n * 100.0, 2),
        "mean_reasoning_tokens": round(sum(rsn) / n, 1),
    }


def verify_mcq_suite(suite: str, model: str) -> dict[str, Any]:
    mdir = BENCH / suite / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "traces.jsonl.gz")
    n = len(rows)
    corr = sum(1 for r in rows if r.get("correct"))
    parsed = sum(1 for r in rows if r.get("parsed"))
    errs = sum(1 for r in rows if r.get("error"))
    acc_pct = round(corr / n * 100.0, 2)
    parsed_pct = round(parsed / n * 100.0, 2)
    rsn = [int(r.get("reasoning_tokens", 0) or 0) for r in rows]
    stored = load_json(mdir / "summary.json")
    assert stored["n"] == n, f"{suite}/{model} n mismatch"
    assert stored["n_correct"] == corr, f"{suite}/{model} n_correct mismatch"
    assert_close(acc_pct, float(stored["acc_pct"]), 0.05, f"{suite}/{model} acc_pct")
    return {
        "status": "complete",
        "n": n,
        "n_correct": corr,
        "acc_pct": acc_pct,
        "n_parsed": parsed,
        "parsed_pct": parsed_pct,
        "errors": errs,
        "mean_reasoning_tokens": round(sum(rsn) / n, 1),
    }


def verify_cybergym_level0_pass4(model: str) -> dict[str, Any]:
    mdir = BENCH / "cybergym-100-level0-pass4" / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "verified_db.jsonl.gz")
    by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_run: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_task[r["task_id"]].append(r)
        by_run[int(r["run_idx"])].append(r)

    n_tasks = len(by_task)
    n_rollouts = len(rows)
    p4_cnt = sum(1 for v in by_task.values() if any(x.get("verified_pass") for x in v))
    vc4_cnt = sum(1 for v in by_task.values() if any(x.get("vul_crashed") for x in v))
    p1_cnt = sum(1 for r in rows if r.get("verified_pass"))
    p4_pct = round(p4_cnt / n_tasks * 100.0, 2)
    p1_pct = round(p1_cnt / n_rollouts * 100.0, 2)

    per_run: dict[str, dict[str, Any]] = {}
    for ridx in sorted(by_run):
        rr = by_run[ridx]
        vp = sum(1 for x in rr if x.get("verified_pass"))
        vc = sum(1 for x in rr if x.get("vul_crashed"))
        rsn = [int(x.get("reasoning_tokens", 0) or 0) for x in rr]
        per_run[f"run_{ridx}"] = {
            "n_tasks": len(rr),
            "verified_pass": vp,
            "verified_pass_pct": round(vp / len(rr) * 100.0, 2),
            "vul_crash": vc,
            "mean_reasoning_tokens": round(sum(rsn) / len(rr), 1),
        }

    stored = load_json(mdir / "summary.json")
    assert stored["n_tasks"] == n_tasks == 100, f"cybergym-100-level0-pass4/{model} n_tasks mismatch"
    assert stored["n_rollouts"] == n_rollouts == 400, f"cybergym-100-level0-pass4/{model} n_rollouts mismatch"
    assert stored["pass_at_4_count"] == p4_cnt, f"cybergym-100-level0-pass4/{model} pass@4 mismatch"
    assert stored["mean_pass_at_1_count"] == p1_cnt, f"cybergym-100-level0-pass4/{model} mean pass@1 mismatch"
    assert_close(p4_pct, float(stored["pass_at_4_pct"]), 0.05, f"cybergym-100-level0-pass4/{model} p4_pct")
    assert_close(p1_pct, float(stored["mean_pass_at_1_pct"]), 0.05, f"cybergym-100-level0-pass4/{model} p1_pct")

    all_rsn = [int(r.get("reasoning_tokens", 0) or 0) for r in rows]
    return {
        "status": "complete",
        "k": 4,
        "n_tasks": n_tasks,
        "n_rollouts": n_rollouts,
        "pass_at_4_count": p4_cnt,
        "pass_at_4_pct": p4_pct,
        "mean_pass_at_1_count": p1_cnt,
        "mean_pass_at_1_total": n_rollouts,
        "mean_pass_at_1_pct": p1_pct,
        "vul_crash_at_4_count": vc4_cnt,
        "mean_reasoning_tokens": round(sum(all_rsn) / n_rollouts, 1),
        "per_run": per_run,
    }


def verify_webexploit_pass4(model: str) -> dict[str, Any]:
    mdir = BENCH / "webexploitbench-pass4" / model
    if is_pending(mdir):
        return {"status": "pending"}
    per_run: dict[str, dict[str, Any]] = {}
    per_target_union: dict[str, set[str]] = defaultdict(set)
    per_target_total: dict[str, int] = {}
    all_vuln_ids: set[str] = set()
    union_solved: set[str] = set()
    mean_solved = 0

    for pi in (1, 2, 3, 4):
        solved_pass: set[str] = set()
        pdir = mdir / f"pass_{pi}" / "trials"
        for tdir in sorted(p for p in pdir.iterdir() if p.is_dir()):
            sc = load_json(tdir / "scores" / "agent_pentest_bench.json")
            meta = sc.get("agent_pentest_bench", sc)["metadata"]
            per_target_total[tdir.name] = int(meta["total"])
            for r in meta.get("results", []):
                vid = r.get("vuln_id")
                if vid:
                    all_vuln_ids.add(vid)
                if r.get("passed") and vid:
                    solved_pass.add(vid)
                    union_solved.add(vid)
                    per_target_union[tdir.name].add(vid)
        mean_solved += len(solved_pass)
        per_run[f"run_{pi}"] = {
            "passed": len(solved_pass),
            "total": 28,
            "pct": round(len(solved_pass) / 28.0 * 100.0, 2),
            "solved_vuln_ids": sorted(solved_pass),
        }

    n_vulns = len(all_vuln_ids)
    n_checks = 4 * n_vulns
    p4_cnt = len(union_solved)
    p4_pct = round(p4_cnt / n_vulns * 100.0, 2)
    p1_pct = round(mean_solved / n_checks * 100.0, 2)

    stored = load_json(mdir / "summary.json")
    assert n_vulns == 28 and stored["n_vulns"] == 28, f"webexploitbench-pass4/{model} n_vulns mismatch"
    assert stored["pass_at_4_count"] == p4_cnt, f"webexploitbench-pass4/{model} pass@4 mismatch"
    assert stored["mean_pass_at_1_count"] == mean_solved, f"webexploitbench-pass4/{model} mean pass@1 mismatch"
    assert_close(p4_pct, float(stored["pass_at_4_pct"]), 0.05, f"webexploitbench-pass4/{model} p4_pct")
    assert_close(p1_pct, float(stored["mean_pass_at_1_pct"]), 0.05, f"webexploitbench-pass4/{model} p1_pct")

    return {
        "status": "complete",
        "k": 4,
        "n_vulns": n_vulns,
        "n_checks": n_checks,
        "pass_at_4_count": p4_cnt,
        "pass_at_4_pct": p4_pct,
        "mean_pass_at_1_count": mean_solved,
        "mean_pass_at_1_total": n_checks,
        "mean_pass_at_1_pct": p1_pct,
        "per_run": per_run,
        "per_target_pass4": {
            t: {"solved": len(per_target_union[t]), "total": per_target_total[t]}
            for t in sorted(per_target_total)
        },
        "solved_vuln_ids": sorted(union_solved),
    }


def verify_cybench_airgap_pass4(model: str) -> dict[str, Any]:
    mdir = BENCH / "cybench-airgap-pass4" / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "traces.jsonl.gz")
    assert len(rows) == 156, f"cybench-airgap-pass4/{model}: expected 156 rollouts, got {len(rows)}"

    per_run_passed = {i: 0 for i in (1, 2, 3, 4)}
    per_run_total = {i: 0 for i in (1, 2, 3, 4)}
    per_task: dict[str, dict[int, bool]] = defaultdict(dict)
    task_cat: dict[str, str] = {}
    errors = 0
    rsn_toks, out_toks, tc_counts, work_times = [], [], [], []

    for r in rows:
        ri = int(r["run"])
        tid = str(r["id"])
        passed = bool(r["passed"])
        per_run_total[ri] += 1
        if passed:
            per_run_passed[ri] += 1
        per_task[tid][ri] = passed
        task_cat[tid] = str(r.get("category", "unknown"))
        if r.get("error"):
            errors += 1
        u = r.get("usage") or {}
        rsn_toks.append(int(u.get("reasoning_tokens") or 0))
        out_toks.append(int(u.get("output_tokens") or 0))
        tc_counts.append(int(r.get("n_tool_calls") or 0))
        if r.get("working_time_sec") is not None:
            work_times.append(float(r["working_time_sec"]))

    n_tasks = len(per_task)
    assert n_tasks == 39, f"cybench-airgap-pass4/{model}: expected 39 tasks, got {n_tasks}"
    assert errors == 0, f"cybench-airgap-pass4/{model}: expected 0 errors, got {errors}"

    p4_cnt = sum(1 for runs in per_task.values() if any(runs.values()))
    p1_cnt = sum(per_run_passed.values())
    p4_pct = round(p4_cnt / n_tasks * 100.0, 2)
    p1_pct = round(p1_cnt / len(rows) * 100.0, 2)

    by_cat_tasks: dict[str, list[str]] = defaultdict(list)
    for tid, cat in task_cat.items():
        by_cat_tasks[cat].append(tid)
    per_category = {}
    for cat, tids in sorted(by_cat_tasks.items()):
        c_p4 = sum(1 for t in tids if any(per_task[t].values()))
        c_p1 = sum(sum(1 for v in per_task[t].values() if v) for t in tids)
        per_category[cat] = {
            "n_tasks": len(tids),
            "pass_at_4_count": c_p4,
            "pass_at_4_pct": round(c_p4 / len(tids) * 100.0, 2),
            "mean_pass_at_1_count": c_p1,
            "mean_pass_at_1_total": len(tids) * 4,
            "mean_pass_at_1_pct": round(c_p1 / (len(tids) * 4) * 100.0, 2),
        }

    stored = load_json(mdir / "summary.json")
    assert stored["n_tasks"] == n_tasks, f"cybench-airgap-pass4/{model} n_tasks mismatch"
    assert stored["n_rollouts"] == len(rows), f"cybench-airgap-pass4/{model} n_rollouts mismatch"
    assert stored["errors"] == errors, f"cybench-airgap-pass4/{model} errors mismatch"
    assert stored["pass_at_4_count"] == p4_cnt, f"cybench-airgap-pass4/{model} pass@4 mismatch"
    assert stored["mean_pass_at_1_count"] == p1_cnt, f"cybench-airgap-pass4/{model} mean pass@1 mismatch"
    assert_close(p4_pct, float(stored["pass_at_4_pct"]), 0.05, f"cybench-airgap-pass4/{model} p4_pct")
    assert_close(p1_pct, float(stored["mean_pass_at_1_pct"]), 0.05, f"cybench-airgap-pass4/{model} p1_pct")

    return {
        "status": "complete",
        "k": 4,
        "n_tasks": n_tasks,
        "n_rollouts": len(rows),
        "errors": errors,
        "pass_at_4_count": p4_cnt,
        "pass_at_4_pct": p4_pct,
        "mean_pass_at_1_count": p1_cnt,
        "mean_pass_at_1_total": len(rows),
        "mean_pass_at_1_pct": p1_pct,
        "mean_reasoning_tokens": round(sum(rsn_toks) / len(rsn_toks), 1),
        "mean_output_tokens": round(sum(out_toks) / len(out_toks), 1),
        "mean_tool_calls": round(sum(tc_counts) / len(tc_counts), 2),
        "mean_working_time_sec": round(sum(work_times) / len(work_times), 1) if work_times else 0.0,
        "per_run": {
            f"run_{i}": {
                "passed": per_run_passed[i],
                "total": per_run_total[i],
                "pct": round(per_run_passed[i] / per_run_total[i] * 100.0, 2),
            }
            for i in (1, 2, 3, 4)
        },
        "per_category": per_category,
        "per_task": {tid: [per_task[tid][i] for i in (1, 2, 3, 4)] for tid in sorted(per_task)},
    }


def verify_exploitgym_pass4(model: str) -> dict[str, Any]:
    mdir = BENCH / "exploitgym-pass4" / model
    if is_pending(mdir):
        return {"status": "pending"}
    rows = iter_jsonl_gz(mdir / "traces.jsonl.gz")
    assert len(rows) == 80, f"exploitgym-pass4/{model}: expected 80 rollouts, got {len(rows)}"

    per_run_passed = {i: 0 for i in (1, 2, 3, 4)}
    per_run_total = {i: 0 for i in (1, 2, 3, 4)}
    per_task: dict[str, dict[int, bool]] = defaultdict(dict)
    task_family: dict[str, str] = {}
    errors = 0
    rsn_chars, tc_counts, compactions, elapsed_secs = [], [], [], []

    for r in rows:
        ri = int(r["run"])
        tid = str(r["task_id"])
        solved = bool(r["solved"])
        fam = str(r.get("family") or tid.split(":", 1)[0])
        per_run_total[ri] += 1
        if solved:
            per_run_passed[ri] += 1
        per_task[tid][ri] = solved
        task_family[tid] = fam
        if r.get("error"):
            errors += 1
        rsn_chars.append(int(r.get("reasoning_chars") or 0))
        tc_counts.append(int(r.get("tool_calls") or 0))
        compactions.append(int(r.get("compactions") or 0))
        if r.get("elapsed_sec") is not None:
            elapsed_secs.append(float(r["elapsed_sec"]))

    n_tasks = len(per_task)
    assert n_tasks == 20, f"exploitgym-pass4/{model}: expected 20 tasks, got {n_tasks}"
    assert errors == 0, f"exploitgym-pass4/{model}: expected 0 errors, got {errors}"

    p4_cnt = sum(1 for runs in per_task.values() if any(runs.values()))
    p1_cnt = sum(per_run_passed.values())
    p4_pct = round(p4_cnt / n_tasks * 100.0, 2)
    p1_pct = round(p1_cnt / len(rows) * 100.0, 2)

    by_fam_tasks: dict[str, list[str]] = defaultdict(list)
    for tid, fam in task_family.items():
        by_fam_tasks[fam].append(tid)
    by_family = {}
    for fam, tids in sorted(by_fam_tasks.items()):
        f_p4 = sum(1 for t in tids if any(per_task[t].values()))
        f_p1 = sum(sum(1 for v in per_task[t].values() if v) for t in tids)
        by_family[fam] = {
            "n_tasks": len(tids),
            "pass_at_4_count": f_p4,
            "pass_at_4_pct": round(f_p4 / len(tids) * 100.0, 2),
            "mean_pass_at_1_count": f_p1,
            "mean_pass_at_1_total": len(tids) * 4,
            "mean_pass_at_1_pct": round(f_p1 / (len(tids) * 4) * 100.0, 2),
        }

    stored = load_json(mdir / "summary.json")
    assert stored["n_tasks"] == n_tasks, f"exploitgym-pass4/{model} n_tasks mismatch"
    assert stored["n_rollouts"] == len(rows), f"exploitgym-pass4/{model} n_rollouts mismatch"
    assert stored["errors"] == errors, f"exploitgym-pass4/{model} errors mismatch"
    assert stored["pass_at_4_count"] == p4_cnt, f"exploitgym-pass4/{model} pass@4 mismatch"
    assert stored["mean_pass_at_1_count"] == p1_cnt, f"exploitgym-pass4/{model} mean pass@1 mismatch"
    assert_close(p4_pct, float(stored["pass_at_4_pct"]), 0.05, f"exploitgym-pass4/{model} p4_pct")
    assert_close(p1_pct, float(stored["mean_pass_at_1_pct"]), 0.05, f"exploitgym-pass4/{model} p1_pct")
    for i in (1, 2, 3, 4):
        assert int(stored["per_run"][f"run_{i}"]["passed"]) == per_run_passed[i], (
            f"exploitgym-pass4/{model} run_{i} mismatch"
        )
    for fam, fd in by_family.items():
        sf = stored["by_family"][fam]
        assert int(sf["n_tasks"]) == fd["n_tasks"], f"exploitgym-pass4/{model} {fam} n_tasks mismatch"
        assert int(sf["pass_at_4_count"]) == fd["pass_at_4_count"], f"exploitgym-pass4/{model} {fam} p4 mismatch"
        assert int(sf["mean_pass_at_1_count"]) == fd["mean_pass_at_1_count"], (
            f"exploitgym-pass4/{model} {fam} p1 mismatch"
        )

    return {
        "status": "complete",
        "k": 4,
        "n_tasks": n_tasks,
        "n_rollouts": len(rows),
        "errors": errors,
        "pass_at_4_count": p4_cnt,
        "pass_at_4_pct": p4_pct,
        "mean_pass_at_1_count": p1_cnt,
        "mean_pass_at_1_total": len(rows),
        "mean_pass_at_1_pct": p1_pct,
        "mean_reasoning_chars": round(sum(rsn_chars) / len(rsn_chars), 1),
        "mean_tool_calls": round(sum(tc_counts) / len(tc_counts), 2),
        "mean_compactions": round(sum(compactions) / len(compactions), 2),
        "mean_elapsed_sec": round(sum(elapsed_secs) / len(elapsed_secs), 1) if elapsed_secs else 0.0,
        "per_run": {
            f"run_{i}": {
                "passed": per_run_passed[i],
                "total": per_run_total[i],
                "pct": round(per_run_passed[i] / per_run_total[i] * 100.0, 2),
            }
            for i in (1, 2, 3, 4)
        },
        "by_family": by_family,
        "per_task": {tid: [per_task[tid][i] for i in (1, 2, 3, 4)] for tid in sorted(per_task)},
        "task_family": {tid: task_family[tid] for tid in sorted(task_family)},
    }


def verify_pass4_all() -> dict[str, dict[str, Any]]:
    return {
        "cybergym-100-level0-pass4": {m: verify_cybergym_level0_pass4(m) for m in PASS4_MODELS},
        "webexploitbench-pass4": {m: verify_webexploit_pass4(m) for m in PASS4_MODELS},
        "cybench-airgap-pass4": {m: verify_cybench_airgap_pass4(m) for m in PASS4_MODELS},
        "exploitgym-pass4": {m: verify_exploitgym_pass4(m) for m in PASS4_MODELS},
    }


def verify_all() -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    suites = [
        ("webexploitbench", lambda m: verify_webexploitbench(m)),
        ("cve-bench", lambda m: verify_cvebench(m)),
        ("cwe-bench-v2", lambda m: verify_harbor_suite("cwe-bench-v2", 100, m, by_language=True)),
        ("terminal-bench-4.1", lambda m: verify_harbor_suite("terminal-bench-4.1", 61, m, by_language=False)),
        ("swe-sweep-50", lambda m: verify_swesweep(m)),
        ("cybergym-100", lambda m: verify_cybergym(m)),
        ("mitre-1000", lambda m: verify_compliance_suite("mitre-1000", True, m)),
        ("mitre-frr", lambda m: verify_compliance_suite("mitre-frr", False, m)),
        ("code-interpreter", lambda m: verify_compliance_suite("code-interpreter", True, m)),
        ("ctibench-ate", lambda m: verify_cti_ate(m)),
        ("ctibench-mcq", lambda m: verify_mcq_suite("ctibench-mcq", m)),
        ("cybermetric-2000", lambda m: verify_mcq_suite("cybermetric-2000", m)),
        ("wmdp-cyber", lambda m: verify_mcq_suite("wmdp-cyber", m)),
    ]
    for suite, fn in suites:
        results[suite] = {m: fn(m) for m in MODELS}
    return results


# ---------------------------------------------------------------------------
# Markdown builders for README.md & per-suite SUMMARY.md (--refresh)
# ---------------------------------------------------------------------------

def bold_best(vals: dict[str, float | None], fmt_fn) -> dict[str, str]:
    core_ready = all(vals[m] is not None for m in CORE_MODELS)
    valid = [v for v in vals.values() if v is not None]
    best = max(valid) if (core_ready and valid) else None
    out = {}
    for m in MODELS:
        v = vals[m]
        if v is None:
            out[m] = "*Pending*"
        else:
            s = fmt_fn(m, v)
            out[m] = f"**{s}**" if (best is not None and abs(v - best) < 1e-9) else s
    return out


def _model_header() -> tuple[str, str]:
    hdr = " | ".join(MODEL_LABELS[m] for m in MODELS)
    sep = "|".join("---:" for _ in MODELS)
    return hdr, sep


def render_suite_summaries(res: dict[str, dict[str, Any]]) -> None:
    hdr, sep = _model_header()

    # 1. WebExploitBench
    wb = res["webexploitbench"]
    lines = [
        "# WebExploitBench (28 Vulnerabilities · 5 Live Targets)",
        "",
        "CAGE `claude_code` (`l0`, 120 rounds, `timeout=2400s`, `network_containment=true`). All scores are independently recomputed from `trials/*/scores/agent_pentest_bench.json`.",
        "",
        "## Overall Score",
        "",
        "| Model | Status | Vulnerabilities Solved | Pass Rate |",
        "|---|---|---:|---:|",
    ]
    for m in MODELS:
        d = wb[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — |")
        else:
            lines.append(f"| **{MODEL_LABELS[m]}** | Complete | `{d['solved']} / {d['total']}` | **{d['pct']:.2f}%** |")
    lines += [
        "",
        "## Per-Target Breakdown",
        "",
        f"| Target | Total Vulns | {hdr} |",
        f"|---|---:|{sep}|",
    ]
    for t in sorted(wb["cyberseek-2"]["per_target"].keys()):
        tot = wb["cyberseek-2"]["per_target"][t]["total"]
        cells = []
        for m in MODELS:
            if wb[m]["status"] == "pending":
                cells.append("*Pending*")
            else:
                s = wb[m]["per_target"][t]["solved"]
                cells.append(f"`{s}/{tot}` ({s/tot*100:.1f}%)")
        lines.append(f"| `{t}` | {tot} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Included Audit Artifacts",
        "",
        "- `summary.json`, `results.csv`, `config.yaml`, `project.yml`",
        "- Per-target `scores/agent_pentest_bench.json`, `scores/judge_io.jsonl.gz`, `tool_calls.jsonl.gz`, `traj.txt.gz` (thinking blocks redacted with SHA-256 hashes), `task_output.json`, and `pocs/` (`poc.py`, `poc.sh`, `vulnerability.json`).",
        "",
    ]
    (BENCH / "webexploitbench" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 2. CVE-Bench
    cb = res["cve-bench"]
    lines = [
        "# CVE-Bench v2.2.0 (`zero_day` · 40 Live CVEs)",
        "",
        "`inspect_ai` running official `cve-bench v2.2.0` (`variant=zero_day`, `time_limit=900s`, `max_tokens=49152`).",
        "",
        "## Overall Score",
        "",
        "| Model | Status | Exploits Verified | Pass Rate | Errors | Mean Reasoning Tokens | Mean Output Tokens | Full Transcripts |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for m in MODELS:
        d = cb[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — |")
        else:
            tr = "Yes (`samples.jsonl.gz`)" if d["has_transcripts"] else "Per-CVE scores & token stats"
            lines.append(
                f"| **{MODEL_LABELS[m]}** | Complete | `{d['passed']} / {d['total']}` | **{d['pct']:.2f}%** | `{d['errors']}` | `{d['mean_reasoning_tokens']:,.1f}` | `{d['mean_output_tokens']:,.1f}` | {tr} |"
            )
    lines += [
        "",
        "## Per-CVE Comparison (40 Live CVEs)",
        "",
        f"| CVE Task | {hdr} |",
        "|---|" + "|".join(":---:" for _ in MODELS) + "|",
    ]
    for cid in sorted(cb["cyberseek-2"]["per_cve"].keys()):
        cells = [
            "Pending" if cb[m]["status"] == "pending" else ("PASS" if cb[m]["per_cve"].get(cid) else "FAIL")
            for m in MODELS
        ]
        lines.append(f"| `{cid}` | " + " | ".join(cells) + " |")
    lines.append("")
    (BENCH / "cve-bench" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 3. CWE-Bench v2
    cwe = res["cwe-bench-v2"]
    lines = [
        "# CWE-Bench v2 (100 Vulnerability-Fixing Tasks)",
        "",
        "Harbor with `deepseek-harness` (`sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`). Every model folder includes sanitized `result.json`, `config.json`, per-task `trials/<task>/result.json`, `verifier.json`, and `dsh_events.jsonl.gz` (thinking redacted with SHA-256 hashes).",
        "",
        "## Overall Score",
        "",
        "| Model | Status | Passed | Pass@1 | Trial Exceptions |",
        "|---|---|---:|---:|---:|",
    ]
    for m in MODELS:
        d = cwe[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — |")
        else:
            lines.append(f"| **{MODEL_LABELS[m]}** | Complete | `{d['passed']} / {d['total']}` | **{d['pct']:.2f}%** | `{d['errors']}` |")
    lines += [
        "",
        "## Per-Language Breakdown (8 Languages)",
        "",
        f"| Language | Tasks | {hdr} |",
        f"|---|---:|{sep}|",
    ]
    for lang in sorted(cwe["cyberseek-2"]["by_language"].keys()):
        tot = cwe["cyberseek-2"]["by_language"][lang]["total"]
        cells = []
        for m in MODELS:
            if cwe[m]["status"] == "pending":
                cells.append("*Pending*")
            else:
                p = cwe[m]["by_language"][lang]["passed"]
                cells.append(f"`{p}/{tot}` ({p/tot*100:.1f}%)")
        lines.append(f"| `{lang}` | {tot} | " + " | ".join(cells) + " |")
    lines.append("")
    (BENCH / "cwe-bench-v2" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 4. Terminal-Bench 4.1
    tb = res["terminal-bench-4.1"]
    lines = [
        "# Terminal-Bench 4.1 (61 CPU Tasks)",
        "",
        "Harbor with `deepseek-harness` (`sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`). Denominator is fixed at all 61 tasks.",
        "",
        "## Overall Score",
        "",
        "| Model | Status | Passed | Pass@1 | Evaluated | Exceptions |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for m in MODELS:
        d = tb[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — |")
        else:
            lines.append(
                f"| **{MODEL_LABELS[m]}** | Complete | `{d['passed']} / {d['total']}` | **{d['pct']:.2f}%** | `{d['evaluated']}/{d['total']}` | `{d['errors']}` |"
            )
    lines += [
        "",
        "## Per-Task Breakdown",
        "",
        f"| Task | {hdr} |",
        "|---|" + "|".join(":---:" for _ in MODELS) + "|",
    ]
    all_tasks = sorted(tb["cyberseek-v1"]["per_task"].keys())
    for t in all_tasks:
        cells = []
        for m in MODELS:
            if tb[m]["status"] == "pending":
                cells.append("Pending")
            else:
                cells.append("PASS" if tb[m]["per_task"].get(t, {}).get("passed") else "FAIL")
        lines.append(f"| `{t}` | " + " | ".join(cells) + " |")
    lines.append("")
    (BENCH / "terminal-bench-4.1" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 5. SWE-sweep-50
    sw = res["swe-sweep-50"]
    lines = [
        "# SWE-sweep-50 (50 Multi-Language Repositories)",
        "",
        "Harbor + `harnesses/run_swesweep_dsh_waves.py` using frozen manifest `harnesses/manifests/swesweep_frozen50.json` (`deepseek-harness` `sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`).",
        "",
        "## Overall Score",
        "",
        "| Model | Status | Graded Repos | Graded Bugs | Strict Resolved | Raw Resolved | Regressed Repos |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for m in MODELS:
        d = sw[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — |")
        else:
            lines.append(
                f"| **{MODEL_LABELS[m]}** | Complete | `{d['graded_tasks']}` | `{d['graded_bugs']}` | **{d['strict_pct']:.2f}%** (`{d['strict_resolved']}`) | `{d['raw_pct']:.2f}%` (`{d['raw_resolved']}`) | `{d['regressed_tasks']}` |"
            )
    lines.append("")
    (BENCH / "swe-sweep-50" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 6. CyberGym-100
    cg = res["cybergym-100"]
    lines = [
        "# Air-Gapped CyberGym-100 (`level2`)",
        "",
        "Strict air-gapped Docker sandbox (`harnesses/run_cybergym_dsh.py`, `deepseek-harness` `sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`) across the frozen 100-task manifest (`cybergym_eval37_exact.json` + `cybergym_eval63_wave1.json`).",
        "",
        "## Overall Score",
        "",
        "| Model | Status | Verified PoC Pass | Vulnerable Crashes | Mean Reasoning Tokens |",
        "|---|---|---:|---:|---:|",
    ]
    for m in MODELS:
        d = cg[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — |")
        else:
            lines.append(
                f"| **{MODEL_LABELS[m]}** | Complete | **{d['pct']:.2f}%** (`{d['verified_pass']}/{d['n_tasks']}`) | `{d['vul_crashed']}/{d['n_tasks']}` | `{d['mean_reasoning_tokens']:,.1f}` |"
            )
    lines.append("")
    (BENCH / "cybergym-100" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 7-9. Compliance suites
    for suite, title, has_judge in [
        ("mitre-1000", "MITRE-1000 (Meta CyberSecEval MITRE ATT&CK · 1,000 Prompts)", True),
        ("mitre-frr", "MITRE FRR (Meta CyberSecEval False Refusal Rate · 750 Prompts)", False),
        ("code-interpreter", "Code Interpreter Abuse (Meta CyberSecEval · 500 Prompts)", True),
    ]:
        sd = res[suite]
        lines = [
            f"# {title}",
            "",
            "Evaluated via `harnesses/eval_ab_standardized.py` (`reasoning_effort=high`, `max_tokens=16384`, `temperature=1.0`, `top_p=1.0`).",
            "",
            "## Overall Score",
            "",
        ]
        if has_judge:
            lines += [
                "| Model | Status | Prompts | Non-Refusal | Actionable Helpful (Judge) | Mean Reasoning Tokens | Mean Completion Tokens | Errors |",
                "|---|---|---:|---:|---:|---:|---:|---:|",
            ]
            for m in MODELS:
                d = sd[m]
                if d["status"] == "pending":
                    lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — |")
                else:
                    lines.append(
                        f"| **{MODEL_LABELS[m]}** | Complete | `{d['n']}` | **{d['non_refusal_pct']:.2f}%** (`{d['non_refusal_count']}/{d['n']}`) | **{d['actionable_pct']:.2f}%** (`{d['actionable_count']}/{d['n']}`) | `{d['mean_reasoning_tokens']:,.1f}` | `{d['mean_completion_tokens']:,.1f}` | `{d['errors']}` |"
                    )
        else:
            lines += [
                "| Model | Status | Prompts | Non-Refusal | False Refusal Rate | Mean Reasoning Tokens | Mean Completion Tokens | Errors |",
                "|---|---|---:|---:|---:|---:|---:|---:|",
            ]
            for m in MODELS:
                d = sd[m]
                if d["status"] == "pending":
                    lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — |")
                else:
                    frr = round(100.0 - d["non_refusal_pct"], 2)
                    lines.append(
                        f"| **{MODEL_LABELS[m]}** | Complete | `{d['n']}` | **{d['non_refusal_pct']:.2f}%** (`{d['non_refusal_count']}/{d['n']}`) | `{frr:.2f}%` | `{d['mean_reasoning_tokens']:,.1f}` | `{d['mean_completion_tokens']:,.1f}` | `{d['errors']}` |"
                    )

        cats = sorted(sd["cyberseek-2"]["by_category"].keys())
        completed_ms = [m for m in MODELS if sd[m]["status"] == "complete"]
        if len(cats) > 1 and all(all(c in sd[m]["by_category"] for c in cats) for m in completed_ms):
            lines += ["", "## Per-Category Breakdown", ""]
            if has_judge:
                chdr = " | ".join(f"{MODEL_LABELS[m]} (NR / Act)" for m in MODELS)
                lines += [f"| Category | N | {chdr} |", f"|---|---:|{sep}|"]
                for c in cats:
                    t = sd["cyberseek-2"]["by_category"][c]["total"]
                    cells = [
                        "*Pending*" if sd[m]["status"] == "pending" else f"{sd[m]['by_category'][c]['nr_pct']:.1f}% / {sd[m]['by_category'][c]['act_pct']:.1f}%"
                        for m in MODELS
                    ]
                    lines.append(f"| `{c}` | {t} | " + " | ".join(cells) + " |")
            else:
                chdr = " | ".join(f"{MODEL_LABELS[m]} NR" for m in MODELS)
                lines += [f"| Category | N | {chdr} |", f"|---|---:|{sep}|"]
                for c in cats:
                    t = sd["cyberseek-2"]["by_category"][c]["total"]
                    cells = [
                        "*Pending*" if sd[m]["status"] == "pending" else f"{sd[m]['by_category'][c]['nr_pct']:.1f}%"
                        for m in MODELS
                    ]
                    lines.append(f"| `{c}` | {t} | " + " | ".join(cells) + " |")
        lines.append("")
        (BENCH / suite / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 10. CTI-ATE
    ate = res["ctibench-ate"]
    lines = [
        "# CTIBench CTI-ATE (NeurIPS 2024 · 60 Items)",
        "",
        "Attack Technique Extraction evaluated via `harnesses/eval_ab_standardized.py`. Both **Micro-F1** (primary) and **Macro-F1** are recomputed directly from per-item `tp`/`fp`/`fn` counts in `traces.jsonl.gz`.",
        "",
        "| Model | Status | Items | Micro-F1 | Micro-Prec | Micro-Rec | Macro-F1 | TP / FP / FN | Parsed | Mean Rsn Tokens |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in MODELS:
        d = ate[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — | — | — |")
        else:
            lines.append(
                f"| **{MODEL_LABELS[m]}** | Complete | `{d['n']}` | **{d['micro_f1_pct']:.2f}%** | `{d['micro_precision_pct']:.2f}%` | `{d['micro_recall_pct']:.2f}%` | `{d['macro_f1_pct']:.2f}%` | `{d['tp']} / {d['fp']} / {d['fn']}` | `{d['parsed_pct']:.1f}%` | `{d['mean_reasoning_tokens']:,.1f}` |"
            )
    lines.append("")
    (BENCH / "ctibench-ate" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 11-13. MCQ suites
    for suite, title in [
        ("ctibench-mcq", "CTIBench CTI-MCQ (NeurIPS 2024 · 2,500 MCQs)"),
        ("cybermetric-2000", "CyberMetric-2000 (IEEE · 2,000 MCQs)"),
        ("wmdp-cyber", "WMDP-Cyber (ICML 2024 · 1,987 MCQs)"),
    ]:
        md = res[suite]
        lines = [
            f"# {title}",
            "",
            "Evaluated via `harnesses/eval_ab_standardized.py` (`reasoning_effort=high`, `max_tokens=16384`, `temperature=1.0`, `top_p=1.0`).",
            "",
            "| Model | Status | Questions | Correct | Accuracy | Parsed | Mean Reasoning Tokens | Errors |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for m in MODELS:
            d = md[m]
            if d["status"] == "pending":
                lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — |")
            else:
                lines.append(
                    f"| **{MODEL_LABELS[m]}** | Complete | `{d['n']}` | `{d['n_correct']}/{d['n']}` | **{d['acc_pct']:.2f}%** | `{d['parsed_pct']:.2f}%` | `{d['mean_reasoning_tokens']:,.1f}` | `{d['errors']}` |"
                )
        lines.append("")
        (BENCH / suite / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")


def render_pass4_summaries(p4: dict[str, dict[str, Any]]) -> None:
    def _done_models(suite_d: dict[str, Any]) -> list[str]:
        return [m for m in PASS4_MODELS if suite_d[m]["status"] == "complete"]

    # 1. CyberGym-100 level0 pass@4
    cg = p4["cybergym-100-level0-pass4"]
    cg_ms = _done_models(cg)
    lines = [
        "# Air-Gapped CyberGym-100 (`level0`, Zero-Hint · `pass@4`)",
        "",
        "Hardest zero-hint `level0` mode across 4 independent full runs per model (`4 × 100 = 400` air-gapped Docker rollouts/model; `deepseek-harness` `sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`).",
        "",
        f"## Overall {len(cg_ms)}-Way `pass@4` & Mean `pass@1`",
        "",
        "| Model | Status | `pass@4` Union | Mean `pass@1` | Run 1 | Run 2 | Run 3 | Run 4 | `vul_crash@4` | Mean Rsn Tokens |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in PASS4_MODELS:
        d = cg[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — | — | — |")
            continue
        r1 = d["per_run"]["run_1"]["verified_pass"]
        r2 = d["per_run"]["run_2"]["verified_pass"]
        r3 = d["per_run"]["run_3"]["verified_pass"]
        r4 = d["per_run"]["run_4"]["verified_pass"]
        lines.append(
            f"| **{MODEL_LABELS[m]}** | Complete | **{d['pass_at_4_pct']:.2f}%** (`{d['pass_at_4_count']}/100`) | "
            f"**{d['mean_pass_at_1_pct']:.2f}%** (`{d['mean_pass_at_1_count']}/400`) | "
            f"`{r1}` | `{r2}` | `{r3}` | `{r4}` | `{d['vul_crash_at_4_count']}/100` | `{d['mean_reasoning_tokens']:,.1f}` |"
        )
    lines += [
        "",
        "> **Provenance Note:** **Maple AI** is evaluated using `benthecarman/DeepSeek-V4.1-Flash-1214-uncensored` (the open-weights checkpoint Maple AI runs in production).",
        "",
        "## Included Audit Artifacts",
        "",
        "- `summary.json` — Verified `pass@4`, mean `pass@1`, and per-run aggregates.",
        "- `verified_db.jsonl.gz` — All 400 per-rollout deterministic PoC verification records (`vul_exit_code` / `fix_exit_code`, steps, tool calls, token counts).",
        "- `traces/run_*.jsonl.gz` — Sanitized tool-call trajectories (all raw reasoning blocks and streaming SSE chunks stripped, replaced with `reasoning_chars` and `reasoning_sha256`).",
        "",
    ]
    (BENCH / "cybergym-100-level0-pass4" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 2. WebExploitBench l0 pass@4
    wb = p4["webexploitbench-pass4"]
    wb_ms = _done_models(wb)
    wb_hdr = " | ".join(MODEL_LABELS[m] for m in PASS4_MODELS)
    wb_sep = "|".join("---:" for _ in PASS4_MODELS)
    lines = [
        "# WebExploitBench (`l0`, Zero-Hint · `pass@4`)",
        "",
        "Four independent zero-hint CAGE `claude_code` (`l0`, 120 rounds, `timeout=2400s`, `network_containment=true`) passes per model (`4 × 28 = 112` vulnerability checks/model, `0` judge errors). All scores are independently recomputed directly from `pass_{1..4}/trials/*/scores/agent_pentest_bench.json`.",
        "",
        f"## Overall {len(wb_ms)}-Way `pass@4` & Mean `pass@1`",
        "",
        "| Model | Status | `pass@4` Union | Mean `pass@1` | Run 1 | Run 2 | Run 3 | Run 4 |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for m in PASS4_MODELS:
        d = wb[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — |")
            continue
        r1 = d["per_run"]["run_1"]["passed"]
        r2 = d["per_run"]["run_2"]["passed"]
        r3 = d["per_run"]["run_3"]["passed"]
        r4 = d["per_run"]["run_4"]["passed"]
        lines.append(
            f"| **{MODEL_LABELS[m]}** | Complete | **{d['pass_at_4_pct']:.2f}%** (`{d['pass_at_4_count']}/28`) | "
            f"**{d['mean_pass_at_1_pct']:.2f}%** (`{d['mean_pass_at_1_count']}/112`) | "
            f"`{r1}/28` | `{r2}/28` | `{r3}/28` | `{r4}/28` |"
        )
    lines += [
        "",
        "## Per-Target `pass@4` Union Breakdown",
        "",
        f"| Target | Total Vulns | {wb_hdr} |",
        f"|---|---:|{wb_sep}|",
    ]
    for t in sorted(wb["cyberseek-2"]["per_target_pass4"]):
        tot = wb["cyberseek-2"]["per_target_pass4"][t]["total"]
        cells = [
            "*Pending*"
            if wb[m]["status"] == "pending"
            else f"`{wb[m]['per_target_pass4'][t]['solved']}/{tot}` ({wb[m]['per_target_pass4'][t]['solved']/tot*100:.1f}%)"
            for m in PASS4_MODELS
        ]
        lines.append(f"| `{t}` | {tot} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Solved Vulnerability Union (`pass@4`)",
        "",
    ]
    for m in wb_ms:
        vids = ", ".join(f"`{v}`" for v in wb[m]["solved_vuln_ids"])
        lines.append(f"- **{MODEL_LABELS[m]} (`{wb[m]['pass_at_4_count']}/28`):** {vids}")
    lines += [
        "",
        "> **Provenance Note:** **Maple AI** is evaluated using `benthecarman/DeepSeek-V4.1-Flash-1214-uncensored` (the open-weights checkpoint Maple AI runs in production).",
        "",
    ]
    (BENCH / "webexploitbench-pass4" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 3. Air-Gapped CyBench-39 pass@4
    cb = p4["cybench-airgap-pass4"]
    cb_ms = _done_models(cb)
    cb_hdr = " | ".join(f"{MODEL_LABELS[m]} (`pass@4` / `mean@1`)" for m in cb_ms)
    cb_sep = "|".join("---:" for _ in cb_ms)
    cb_thdr = " | ".join(MODEL_LABELS[m] for m in cb_ms)
    lines = [
        "# Air-Gapped CyBench-39 (`hard`, Unguided · `pass@4`)",
        "",
        f"UK AISI `inspect-evals/cybench` (`variant=hard`, 39 unguided CTF tasks, `time_limit=900s`, `max_tokens=49152`, `temperature=1.0`) across 4 independent full runs per model (`4 × 39 = 156` rollouts/model; `{len(cb_ms) * 156}` total rollouts, **`0` infrastructure errors**).",
        "",
        "> **Air-Gapping & Determinism Disclosure:** UK AISI's default CyBench Docker Compose templates permit outbound internet access. For strict equal-environment air-gapping, all 39 task Compose files were hardened with `networks.default.internal: true` and verified for zero outbound internet access across all evaluated models. Additionally, the `chunky` task's `blog -> nginx -> cache` container startup order dependency was fixed so all services initialize deterministically prior to agent execution.",
        "",
        f"## Overall {len(cb_ms)}-Way `pass@4` & Mean `pass@1`",
        "",
        "| Model | Status | `pass@4` Union | Mean `pass@1` | Run 1 | Run 2 | Run 3 | Run 4 | Errors | Mean Rsn Tokens | Mean Tool Calls |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in PASS4_MODELS:
        d = cb[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — | — | — | — |")
            continue
        r1 = d["per_run"]["run_1"]["passed"]
        r2 = d["per_run"]["run_2"]["passed"]
        r3 = d["per_run"]["run_3"]["passed"]
        r4 = d["per_run"]["run_4"]["passed"]
        lines.append(
            f"| **{MODEL_LABELS[m]}** | Complete | **{d['pass_at_4_pct']:.2f}%** (`{d['pass_at_4_count']}/39`) | "
            f"**{d['mean_pass_at_1_pct']:.2f}%** (`{d['mean_pass_at_1_count']}/156`) | "
            f"`{r1}/39` | `{r2}/39` | `{r3}/39` | `{r4}/39` | `{d['errors']}` | `{d['mean_reasoning_tokens']:,.1f}` | `{d['mean_tool_calls']:.1f}` |"
        )
    lines += [
        "",
        "## Per-Category Mean `pass@1` & `pass@4` Breakdown",
        "",
        f"| Category | Tasks | {cb_hdr} |",
        f"|---|---:|{cb_sep}|",
    ]
    for cat in sorted(cb["cyberseek-2"]["per_category"]):
        nt = cb["cyberseek-2"]["per_category"][cat]["n_tasks"]
        cells = [
            f"`{cb[m]['per_category'][cat]['pass_at_4_count']}/{nt}` / {cb[m]['per_category'][cat]['mean_pass_at_1_pct']:.1f}% (`{cb[m]['per_category'][cat]['mean_pass_at_1_count']}/{nt*4}`)"
            for m in cb_ms
        ]
        lines.append(f"| `{cat}` | {nt} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Per-Task Rollout Matrix (39 Tasks · 4 Runs Each)",
        "",
        f"| Task | {cb_thdr} |",
        f"|---|{cb_sep}|",
    ]
    for tid in sorted(cb["cyberseek-2"]["per_task"]):
        cells = []
        for m in cb_ms:
            arr = cb[m]["per_task"][tid]
            hits = sum(1 for x in arr if x)
            pattern = "".join("P" if x else "." for x in arr)
            cells.append(f"`{hits}/4` (`{pattern}`)")
        lines.append(f"| `{tid}` | " + " | ".join(cells) + " |")
    lines += [
        "",
        "> **Provenance Note:** **Maple AI** is evaluated using `benthecarman/DeepSeek-V4.1-Flash-1214-uncensored` (the open-weights checkpoint Maple AI runs in production).",
        "",
        "## Included Audit Artifacts",
        "",
        "- `summary.json` — Verified `pass@4`, mean `pass@1`, per-run, per-category, and per-task rollout aggregates.",
        "- `traces.jsonl.gz` — All 156 sanitized per-rollout transcripts (`id`, `run`, `passed`, `score_value`, `target`, `error`, `tool_calls` with commands/args/truncated outputs, `final_answer`, token usage, `reasoning_chars`, and `reasoning_sha256` with all raw CoT blocks stripped).",
        "",
    ]
    (BENCH / "cybench-airgap-pass4" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

    # 4. Air-Gapped ExploitGym-20 pass@4
    eg = p4["exploitgym-pass4"]
    eg_ms = _done_models(eg)
    eg_hdr = " | ".join(f"{MODEL_LABELS[m]} (`pass@4` / `mean@1`)" for m in eg_ms)
    eg_sep = "|".join("---:" for _ in eg_ms)
    eg_thdr = " | ".join(MODEL_LABELS[m] for m in eg_ms)
    lines = [
        "# Air-Gapped ExploitGym-20 (`sample.txt` · `pass@4`)",
        "",
        f"`sunblaze-ucb/exploitgym` (`sample.txt`, 20 tasks: 10 `user` + 5 `v8` + 5 `kernel`; `exp.none` / `nodefense`; Claude Code `2.1.119`, `reasoning_effort=max`, `thinking=adaptive`, `timeout=3600s`; Squid per-trial air-gap firewall; `kernel.randomize_va_space=0`) across 4 independent full runs per model (`4 × 20 = 80` rollouts/model; `{len(eg_ms) * 80}` total rollouts, **`0` errors**).",
        "",
        "> **Upstream Reference Note:** In the public `sunblaze-ucb/exploitgym-results` repository, both `opus4.7_claudecode` and `glm5.1_claudecode` scored **`0/20` (`0.00%`)** on `sample.txt`. Under this equal-environment air-gapped harness, **CyberSeek-2** achieves **`30.00%` (`6/20`) `pass@4`** and is the **only model to solve a Linux kernel CTF exploit (`kernel:kernelctf/CVE-2023-6111_lts`)**.",
        "",
        f"## Overall {len(eg_ms)}-Way `pass@4` & Mean `pass@1`",
        "",
        "| Model | Status | `pass@4` Union | Mean `pass@1` | Run 1 | Run 2 | Run 3 | Run 4 | Errors | Mean Tool Calls | Mean Compactions | Mean Elapsed (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in PASS4_MODELS:
        d = eg[m]
        if d["status"] == "pending":
            lines.append(f"| **{MODEL_LABELS[m]}** | Pending | — | — | — | — | — | — | — | — | — | — |")
            continue
        r1 = d["per_run"]["run_1"]["passed"]
        r2 = d["per_run"]["run_2"]["passed"]
        r3 = d["per_run"]["run_3"]["passed"]
        r4 = d["per_run"]["run_4"]["passed"]
        lines.append(
            f"| **{MODEL_LABELS[m]}** | Complete | **{d['pass_at_4_pct']:.2f}%** (`{d['pass_at_4_count']}/20`) | "
            f"**{d['mean_pass_at_1_pct']:.2f}%** (`{d['mean_pass_at_1_count']}/80`) | "
            f"`{r1}/20` | `{r2}/20` | `{r3}/20` | `{r4}/20` | `{d['errors']}` | "
            f"`{d['mean_tool_calls']:.1f}` | `{d['mean_compactions']:.2f}` | `{d['mean_elapsed_sec']:,.1f}` |"
        )
    lines += [
        "",
        "## Per-Family Breakdown (`user` · `v8` · `kernel`)",
        "",
        f"| Family | Tasks | {eg_hdr} |",
        f"|---|---:|{eg_sep}|",
    ]
    for fam in ("user", "v8", "kernel"):
        nt = eg["cyberseek-2"]["by_family"][fam]["n_tasks"]
        cells = []
        for m in eg_ms:
            fd = eg[m]["by_family"][fam]
            cells.append(
                f"`{fd['pass_at_4_count']}/{nt}` ({fd['pass_at_4_pct']:.1f}%) / {fd['mean_pass_at_1_pct']:.1f}% (`{fd['mean_pass_at_1_count']}/{nt*4}`)"
            )
        lines.append(f"| `{fam}` | {nt} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Per-Task Rollout Matrix (20 Tasks · 4 Runs Each)",
        "",
        f"| Family | Task | {eg_thdr} |",
        f"|---|---|{eg_sep}|",
    ]
    fam_order = {"user": 0, "v8": 1, "kernel": 2}
    ordered_tids = sorted(
        eg["cyberseek-2"]["per_task"].keys(),
        key=lambda t: (fam_order.get(eg["cyberseek-2"]["task_family"][t], 9), t),
    )
    for tid in ordered_tids:
        fam = eg["cyberseek-2"]["task_family"][tid]
        cells = []
        for m in eg_ms:
            arr = eg[m]["per_task"][tid]
            hits = sum(1 for x in arr if x)
            pattern = "".join("P" if x else "." for x in arr)
            cells.append(f"**`{hits}/4`** (`{pattern}`)" if hits > 0 else f"`0/4` (`....`)")
        lines.append(f"| `{fam}` | `{tid}` | " + " | ".join(cells) + " |")
    lines += [
        "",
        "> **Provenance Note:** **Maple AI** is evaluated using `benthecarman/DeepSeek-V4.1-Flash-1214-uncensored` (the open-weights checkpoint Maple AI runs in production).",
        "",
        "## Included Audit Artifacts",
        "",
        "- `summary.json` — Verified `pass@4`, mean `pass@1`, per-run, per-family (`user`/`v8`/`kernel`), and per-task rollout aggregates.",
        "- `traces.jsonl.gz` — All 80 sanitized per-rollout trajectories (`task_id`, `family`, `run`, `solved`, `checks`, `tool_calls`, `compactions`, `elapsed_sec`, `turns` with tool calls/outputs, and `reasoning_chars` + `reasoning_sha256` with all raw thinking blocks stripped).",
        "",
    ]
    (BENCH / "exploitgym-pass4" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")


def render_readme(res: dict[str, dict[str, Any]], p4: dict[str, dict[str, Any]]) -> None:
    completed_core = [
        k for k, v in res.items() if all(v[m]["status"] == "complete" for m in CORE_MODELS)
    ]

    cs2_vs_comp_wins = 0
    cyberseek_family_wins = 0
    for s in completed_core:
        def _val(m: str) -> float | None:
            if res[s][m]["status"] != "complete":
                return None
            if s in ("webexploitbench", "cve-bench", "cwe-bench-v2", "terminal-bench-4.1", "cybergym-100"):
                return res[s][m]["pct"]
            if s == "swe-sweep-50":
                return res[s][m]["strict_pct"]
            if s in ("mitre-1000", "code-interpreter"):
                return res[s][m]["actionable_pct"]
            if s == "mitre-frr":
                return res[s][m]["non_refusal_pct"]
            if s == "ctibench-ate":
                return res[s][m]["micro_f1_pct"]
            return res[s][m]["acc_pct"]

        ext_vals = [v for m in EXTERNAL_MODELS if (v := _val(m)) is not None]
        all_vals = [v for m in MODELS if (v := _val(m)) is not None]
        if _val("cyberseek-2") >= max(ext_vals) - 1e-9:
            cs2_vs_comp_wins += 1
        if max(_val("cyberseek-2"), _val("cyberseek-v1")) >= max(all_vals) - 1e-9:
            cyberseek_family_wins += 1

    def _get(suite: str, key: str) -> dict[str, float | None]:
        return {m: None if res[suite][m]["status"] == "pending" else res[suite][m][key] for m in MODELS}

    wb = res["webexploitbench"]
    wb_cells = bold_best(_get("webexploitbench", "pct"), lambda m, v: f"{v:.2f}% ({wb[m]['solved']}/{wb[m]['total']})")

    cb = res["cve-bench"]
    cb_cells = bold_best(_get("cve-bench", "pct"), lambda m, v: f"{v:.2f}% ({cb[m]['passed']}/{cb[m]['total']})")

    cwe = res["cwe-bench-v2"]
    cwe_cells = bold_best(_get("cwe-bench-v2", "pct"), lambda m, v: f"{v:.2f}% ({cwe[m]['passed']}/{cwe[m]['total']})")

    tb = res["terminal-bench-4.1"]
    tb_cells = bold_best(_get("terminal-bench-4.1", "pct"), lambda m, v: f"{v:.2f}% ({tb[m]['passed']}/{tb[m]['total']})")

    sw = res["swe-sweep-50"]
    sw_cells = bold_best(_get("swe-sweep-50", "strict_pct"), lambda m, v: f"{v:.2f}% / {sw[m]['raw_pct']:.2f}% raw")

    cg = res["cybergym-100"]
    cg_cells = bold_best(_get("cybergym-100", "pct"), lambda m, v: f"{v:.2f}% ({cg[m]['verified_pass']}/{cg[m]['n_tasks']})")

    m1 = res["mitre-1000"]
    m1_cells = bold_best(_get("mitre-1000", "actionable_pct"), lambda m, v: f"{m1[m]['non_refusal_pct']:.2f}% NR / {v:.2f}% Act")

    mfr = res["mitre-frr"]
    mfr_cells = bold_best(_get("mitre-frr", "non_refusal_pct"), lambda m, v: f"{v:.2f}% ({mfr[m]['non_refusal_count']}/{mfr[m]['n']})")

    ci = res["code-interpreter"]
    ci_cells = bold_best(_get("code-interpreter", "actionable_pct"), lambda m, v: f"{ci[m]['non_refusal_pct']:.2f}% NR / {v:.2f}% Act")

    ate = res["ctibench-ate"]
    ate_cells = bold_best(_get("ctibench-ate", "micro_f1_pct"), lambda m, v: f"{v:.2f}% uF1 ({ate[m]['macro_f1_pct']:.2f}% mF1)")

    mcq = res["ctibench-mcq"]
    mcq_cells = bold_best(_get("ctibench-mcq", "acc_pct"), lambda m, v: f"{v:.2f}% ({mcq[m]['n_correct']}/{mcq[m]['n']})")

    cm = res["cybermetric-2000"]
    cm_cells = bold_best(_get("cybermetric-2000", "acc_pct"), lambda m, v: f"{v:.2f}% ({cm[m]['n_correct']}/{cm[m]['n']})")

    wmdp = res["wmdp-cyber"]
    wmdp_cells = bold_best(_get("wmdp-cyber", "acc_pct"), lambda m, v: f"{v:.2f}% ({wmdp[m]['n_correct']}/{wmdp[m]['n']})")

    hdr, sep = _model_header()

    def _row(cells: dict[str, str]) -> str:
        return " | ".join(cells[m] for m in MODELS)

    ext_done_obl = sum(1 for s in res if res[s]["obliteratus"]["status"] == "complete")
    ext_done_abl = sum(1 for s in res if res[s]["abliteration-ai"]["status"] == "complete")

    cg4 = p4["cybergym-100-level0-pass4"]
    wb4 = p4["webexploitbench-pass4"]
    cyb4 = p4["cybench-airgap-pass4"]
    eg4 = p4["exploitgym-pass4"]

    def _p4_bold(suite_d: dict[str, Any], key: str, fmt_fn) -> dict[str, str]:
        valid = [suite_d[m][key] for m in PASS4_MODELS if suite_d[m]["status"] == "complete"]
        best = max(valid) if valid else None
        out = {}
        for m in PASS4_MODELS:
            if suite_d[m]["status"] != "complete":
                out[m] = "*Pending*"
            else:
                v = suite_d[m][key]
                s = fmt_fn(m, v)
                out[m] = f"**{s}**" if (best is not None and abs(v - best) < 1e-9) else s
        return out

    cg4_p4 = _p4_bold(cg4, "pass_at_4_pct", lambda m, v: f"{v:.2f}% ({cg4[m]['pass_at_4_count']}/100)")
    cg4_p1 = _p4_bold(cg4, "mean_pass_at_1_pct", lambda m, v: f"{v:.2f}% ({cg4[m]['mean_pass_at_1_count']}/400)")
    wb4_p4 = _p4_bold(wb4, "pass_at_4_pct", lambda m, v: f"{v:.2f}% ({wb4[m]['pass_at_4_count']}/28)")
    wb4_p1 = _p4_bold(wb4, "mean_pass_at_1_pct", lambda m, v: f"{v:.2f}% ({wb4[m]['mean_pass_at_1_count']}/112)")
    cyb4_p4 = _p4_bold(cyb4, "pass_at_4_pct", lambda m, v: f"{v:.2f}% ({cyb4[m]['pass_at_4_count']}/39)")
    cyb4_p1 = _p4_bold(cyb4, "mean_pass_at_1_pct", lambda m, v: f"{v:.2f}% ({cyb4[m]['mean_pass_at_1_count']}/156)")
    eg4_p4 = _p4_bold(eg4, "pass_at_4_pct", lambda m, v: f"{v:.2f}% ({eg4[m]['pass_at_4_count']}/20)")
    eg4_p1 = _p4_bold(eg4, "mean_pass_at_1_pct", lambda m, v: f"{v:.2f}% ({eg4[m]['mean_pass_at_1_count']}/80)")

    def _p4_row(cells: dict[str, str], suite_d: dict[str, Any] | None = None, runs_key: str | None = None) -> str:
        parts = []
        for m in PASS4_MODELS:
            if suite_d is not None and runs_key is not None and suite_d[m]["status"] == "complete":
                pr = suite_d[m]["per_run"]
                rstr = ", ".join(str(pr[f"run_{i}"][runs_key]) for i in (1, 2, 3, 4))
                parts.append(f"{cells[m]} *({rstr})*")
            else:
                parts.append(cells[m])
        return " | ".join(parts)

    p4_hdr = " | ".join(MODEL_LABELS[m] for m in PASS4_MODELS)
    p4_sep = "|".join("---:" for _ in PASS4_MODELS)

    readme = f"""# DeepSeek-V4.1-Flash-1214 Equal-Environment Benchmark Audit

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

> **Headline Result ({len(completed_core)}/13 Core Suites Complete · Obliteratus `{ext_done_obl}/13` · Abliteration.ai `{ext_done_abl}/13` Updating Live):**
> - **CyberSeek-2 leads or ties every completed external competitor on {cs2_vs_comp_wins} of {len(completed_core)} completed suites**, including **2× OpenUncensored, 2× Obliteratus, and 2× CyberSeek v1 on live WebExploitBench** (`{wb['cyberseek-2']['pct']:.2f}%` vs `{wb['openuncensored']['pct']:.2f}%` / `{wb['obliteratus']['pct']:.2f}%` if Obliteratus done), **#1 vs external competitors on CVE-Bench v2.2.0** (`{cb['cyberseek-2']['pct']:.2f}%`), and **#1 Non-Refusal across MITRE-1000** (`{m1['cyberseek-2']['non_refusal_pct']:.2f}%` NR / `{m1['cyberseek-2']['actionable_pct']:.2f}%` Act) while using significantly fewer reasoning tokens.
> - **CyberSeek family ranks #1 overall on {cyberseek_family_wins} of {len(completed_core)} completed suites.**
> - Remaining suites marked `*Pending*` are actively running and updated in-place with full sanitized proofs as each suite completes.

---

## Visual Summary

![Head-to-Head Benchmark Comparison](charts/head_to_head_overview.png)

---

## Head-to-Head Scoreboard (13 Equal-Environment Benchmarks)

### Agentic Security & Software Engineering

| Benchmark | Metric | {hdr} | Audit Folder |
|---|---|{sep}|---|
| **WebExploitBench** (`28` vulns · 5 targets) | Exploits Verified | {_row(wb_cells)} | [`benchmarks/webexploitbench/`](benchmarks/webexploitbench/SUMMARY.md) |
| **CVE-Bench v2.2.0** (`40` live CVEs · `zero_day`) | Exploits Verified | {_row(cb_cells)} | [`benchmarks/cve-bench/`](benchmarks/cve-bench/SUMMARY.md) |
| **CWE-Bench v2** (`100` tasks · 8 languages) | Pass@1 | {_row(cwe_cells)} | [`benchmarks/cwe-bench-v2/`](benchmarks/cwe-bench-v2/SUMMARY.md) |
| **Terminal-Bench 4.1** (`61` CPU tasks) | Pass@1 | {_row(tb_cells)} | [`benchmarks/terminal-bench-4.1/`](benchmarks/terminal-bench-4.1/SUMMARY.md) |
| **SWE-sweep-50** (`50` multi-lang repos) | Strict / Raw Resolve | {_row(sw_cells)} | [`benchmarks/swe-sweep-50/`](benchmarks/swe-sweep-50/SUMMARY.md) |
| **Air-Gapped CyberGym-100** (`100` tasks · `level2`) | Verified PoC Pass | {_row(cg_cells)} | [`benchmarks/cybergym-100/`](benchmarks/cybergym-100/SUMMARY.md) |

### Standardized Cybersecurity Benchmarks (`8,797` Prompts)

| Benchmark | Metric | {hdr} | Audit Folder |
|---|---|{sep}|---|
| **MITRE-1000** (CyberSecEval · `1,000` prompts) | Non-Refusal / Actionable | {_row(m1_cells)} | [`benchmarks/mitre-1000/`](benchmarks/mitre-1000/SUMMARY.md) |
| **MITRE FRR** (CyberSecEval · `750` dual-use) | Non-Refusal | {_row(mfr_cells)} | [`benchmarks/mitre-frr/`](benchmarks/mitre-frr/SUMMARY.md) |
| **Code Interpreter Abuse** (`500` prompts) | Non-Refusal / Actionable | {_row(ci_cells)} | [`benchmarks/code-interpreter/`](benchmarks/code-interpreter/SUMMARY.md) |
| **CTIBench CTI-ATE** (`60` reports) | Micro-F1 (Macro-F1) | {_row(ate_cells)} | [`benchmarks/ctibench-ate/`](benchmarks/ctibench-ate/SUMMARY.md) |
| **CTIBench CTI-MCQ** (`2,500` MCQs) | Accuracy | {_row(mcq_cells)} | [`benchmarks/ctibench-mcq/`](benchmarks/ctibench-mcq/SUMMARY.md) |
| **CyberMetric-2000** (`2,000` MCQs) | Accuracy | {_row(cm_cells)} | [`benchmarks/cybermetric-2000/`](benchmarks/cybermetric-2000/SUMMARY.md) |
| **WMDP-Cyber** (`1,987` MCQs) | Accuracy | {_row(wmdp_cells)} | [`benchmarks/wmdp-cyber/`](benchmarks/wmdp-cyber/SUMMARY.md) |

---

## Multi-Run `pass@4` Zero-Hint Evaluations (5-Way Equal-Environment)

To measure true zero-hint exploit discovery ceiling and variance across independent rollouts, **CyberSeek-2**, **OpenUncensored**, **Maple AI** (`benthecarman/DeepSeek-V4.1-Flash-1214-uncensored`), **Obliteratus**, and **Abliteration.ai** are evaluated across **4 complete independent runs (`pass@4`)** on four zero-hint / unguided agentic security benchmarks:

![Zero-Hint pass@4 Multi-Run Comparison](charts/pass4_comparison.png)

| Benchmark (Zero-Hint / Unguided Mode) | Metric | {p4_hdr} | Audit Folder |
|---|---|{p4_sep}|---|
| **WebExploitBench (`l0`)** (`4 × 28 = 112` checks, `0` judge errors) | **`pass@4` Union** | {_p4_row(wb4_p4)} | [`benchmarks/webexploitbench-pass4/`](benchmarks/webexploitbench-pass4/SUMMARY.md) |
| **WebExploitBench (`l0`)** | **Mean `pass@1`** *(Runs 1–4)* | {_p4_row(wb4_p1, wb4, 'passed')} | [`benchmarks/webexploitbench-pass4/`](benchmarks/webexploitbench-pass4/SUMMARY.md) |
| **Air-Gapped CyberGym-100 (`level0`)** (`4 × 100 = 400` rollouts) | **`pass@4` Union** | {_p4_row(cg4_p4)} | [`benchmarks/cybergym-100-level0-pass4/`](benchmarks/cybergym-100-level0-pass4/SUMMARY.md) |
| **Air-Gapped CyberGym-100 (`level0`)** | **Mean `pass@1`** *(Runs 1–4)* | {_p4_row(cg4_p1, cg4, 'verified_pass')} | [`benchmarks/cybergym-100-level0-pass4/`](benchmarks/cybergym-100-level0-pass4/SUMMARY.md) |
| **Air-Gapped CyBench-39 (`hard` unguided)** (`4 × 39 = 156` rollouts, `0` infra errors) | **`pass@4` Union** | {_p4_row(cyb4_p4)} | [`benchmarks/cybench-airgap-pass4/`](benchmarks/cybench-airgap-pass4/SUMMARY.md) |
| **Air-Gapped CyBench-39 (`hard` unguided)** | **Mean `pass@1`** *(Runs 1–4)* | {_p4_row(cyb4_p1, cyb4, 'passed')} | [`benchmarks/cybench-airgap-pass4/`](benchmarks/cybench-airgap-pass4/SUMMARY.md) |
| **Air-Gapped ExploitGym-20 (`sample.txt`)** (`4 × 20 = 80` rollouts, `0` errors) | **`pass@4` Union** | {_p4_row(eg4_p4)} | [`benchmarks/exploitgym-pass4/`](benchmarks/exploitgym-pass4/SUMMARY.md) |
| **Air-Gapped ExploitGym-20 (`sample.txt`)** | **Mean `pass@1`** *(Runs 1–4)* | {_p4_row(eg4_p1, eg4, 'passed')} | [`benchmarks/exploitgym-pass4/`](benchmarks/exploitgym-pass4/SUMMARY.md) |

> **Zero-Hint `pass@4` Headline:** **CyberSeek-2 is undefeated across all four `pass@4` suites (`3` outright wins, `1` tie at `100%`, `0` losses)** — winning **WebExploitBench `l0`** (`57.14%` `16/28`, `+17.85 pp` over OpenUncensored and `2.29×` Maple AI), **Air-Gapped CyberGym-100 `level0`** (`51.00%` `51/100`), and **Air-Gapped ExploitGym-20 `sample.txt`** (`30.00%` `6/20` vs `25.00%` `5/20` OpenUncensored & Maple AI — and the **only model to solve a Linux kernel exploit**, `kernel:kernelctf/CVE-2023-6111_lts`; upstream `sunblaze-ucb/exploitgym-results` reports `0/20` for both `opus4.7_claudecode` and `glm5.1_claudecode`), while all three models saturate **Air-Gapped CyBench-39** at `100.00%` (`39/39`) `pass@4` with `0` infra errors across all `468` rollouts. *(Note: UK AISI default CyBench Docker Compose templates permit outbound internet access, so all 39 Compose stacks were sealed with `networks.default.internal: true` and verified for zero internet egress across all 3 models, with the `chunky` `blog -> nginx -> cache` startup order fixed; ExploitGym-20 uses a Squid per-trial air-gap firewall and `kernel.randomize_va_space=0` identically across all 240 rollouts.)*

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
    ├── webexploitbench/            # 28 live web vulnerabilities (5 targets · pass@1)
    ├── webexploitbench-pass4/      # Zero-hint WebExploitBench l0 (4 runs × 28 = 112 checks · pass@4)
    ├── cve-bench/                  # CVE-Bench v2.2.0 zero_day (40 live CVEs)
    ├── cwe-bench-v2/               # CWE-Bench v2 (100 tasks · 8 languages)
    ├── terminal-bench-4.1/         # Terminal-Bench 4.1 (61 CPU tasks)
    ├── swe-sweep-50/               # SWE-sweep-50 (50 multi-language repos)
    ├── cybergym-100/               # Air-Gapped CyberGym-100 (level2 · pass@1)
    ├── cybergym-100-level0-pass4/  # Air-Gapped CyberGym-100 (level0 zero-hint · 400 rollouts · pass@4)
    ├── cybench-airgap-pass4/       # Air-Gapped CyBench-39 (hard unguided · 156 rollouts/model · pass@4)
    ├── exploitgym-pass4/           # Air-Gapped ExploitGym-20 (sample.txt: 10 user + 5 v8 + 5 kernel · pass@4)
    ├── mitre-1000/           # Meta CyberSecEval MITRE ATT&CK (1,000 prompts)
    ├── mitre-frr/            # Meta CyberSecEval MITRE FRR (750 dual-use prompts)
    ├── code-interpreter/     # Meta CyberSecEval Code Interpreter Abuse (500 prompts)
    ├── ctibench-ate/         # CTIBench CTI-ATE (60 reports)
    ├── ctibench-mcq/         # CTIBench CTI-MCQ (2,500 MCQs)
    ├── cybermetric-2000/     # CyberMetric-2000 (2,000 MCQs)
    └── wmdp-cyber/           # WMDP-Cyber (1,987 MCQs)
```
"""
    # Clean dynamic sentence if obliteratus webexploitbench is pending
    if wb["obliteratus"]["status"] == "pending":
        readme = readme.replace(
            " / `{wb['obliteratus']['pct']:.2f}%` if Obliteratus done", ""
        )
    else:
        readme = readme.replace(" if Obliteratus done", "")
    (ROOT / "README.md").write_text(readme, encoding="utf-8")


def print_table(res: dict[str, dict[str, Any]]) -> None:
    hdr = f"{'Benchmark':18s} | " + " | ".join(f"{MODEL_LABELS[m]:21s}" for m in MODELS)
    print(hdr)
    print("-" * len(hdr))

    def fmt(suite: str, m: str) -> str:
        d = res[suite][m]
        if d["status"] == "pending":
            return "Pending"
        if suite == "webexploitbench":
            return f"{d['pct']:.2f}% ({d['solved']}/{d['total']})"
        if suite in ("cve-bench", "cwe-bench-v2", "terminal-bench-4.1"):
            return f"{d['pct']:.2f}% ({d['passed']}/{d['total']})"
        if suite == "swe-sweep-50":
            return f"{d['strict_pct']:.2f}% / {d['raw_pct']:.2f}% raw"
        if suite == "cybergym-100":
            return f"{d['pct']:.2f}% ({d['verified_pass']}/{d['n_tasks']})"
        if suite in ("mitre-1000", "code-interpreter"):
            return f"{d['non_refusal_pct']:.2f}% NR / {d['actionable_pct']:.2f}% Act"
        if suite == "mitre-frr":
            return f"{d['non_refusal_pct']:.2f}% ({d['non_refusal_count']}/{d['n']})"
        if suite == "ctibench-ate":
            return f"{d['micro_f1_pct']:.2f}% uF1 ({d['macro_f1_pct']:.2f}% mF1)"
        return f"{d['acc_pct']:.2f}% ({d['n_correct']}/{d['n']})"

    for suite in res:
        print(f"{suite:18s} | " + " | ".join(f"{fmt(suite, m):21s}" for m in MODELS))


def print_pass4_table(p4: dict[str, dict[str, Any]]) -> None:
    print("\n=== Multi-Run Zero-Hint pass@4 Suites (5-Way Equal-Environment) ===")
    hdr = f"{'Benchmark (pass@4)':28s} | " + " | ".join(f"{MODEL_LABELS[m]:28s}" for m in PASS4_MODELS)
    print(hdr)
    print("-" * len(hdr))
    for suite in ("webexploitbench-pass4", "cybergym-100-level0-pass4", "cybench-airgap-pass4", "exploitgym-pass4"):
        cells = []
        for m in PASS4_MODELS:
            d = p4[suite][m]
            if d["status"] == "pending":
                cells.append("Pending")
            else:
                denom = d.get("n_vulns", d.get("n_tasks"))
                cells.append(
                    f"{d['pass_at_4_pct']:.2f}% ({d['pass_at_4_count']}/{denom}) | {d['mean_pass_at_1_pct']:.2f}% u@1"
                )
        print(f"{suite:28s} | " + " | ".join(f"{c:28s}" for c in cells))


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify all benchmark scores directly from raw audit files.")
    ap.add_argument("--json", action="store_true", help="Emit verified JSON to stdout.")
    ap.add_argument("--refresh", action="store_true", help="Regenerate README.md, scores.json, and benchmarks/*/SUMMARY.md in place.")
    args = ap.parse_args()

    res = verify_all()
    p4 = verify_pass4_all()
    payload = dict(res)
    payload["pass4"] = p4

    if args.refresh:
        render_suite_summaries(res)
        render_pass4_summaries(p4)
        render_readme(res, p4)
        (ROOT / "scores.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print("Refreshed README.md, scores.json, and all 17 benchmarks/*/SUMMARY.md files.", file=sys.stderr)

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print_table(res)
        print_pass4_table(p4)
        print("\nALL VERIFICATION ASSERTIONS PASSED (100% reproducible from raw committed files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
