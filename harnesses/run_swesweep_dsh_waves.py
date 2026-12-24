#!/usr/bin/env python3
"""
Resumable, self-pruning wave runner for Official DeepSeek Harness (dsh_harbor_agent:DSHAgent)
on frozen SWE-sweep-50 / SWE-sweep-100 corpus (<EVAL_ROOT>/swesweep_frozen100.json).

- Uses ONLY Official DeepSeek Harness (sdk-minimal, reasoning_effort=max, max_tokens=49152)
  with strict Harbor offline sandbox + --allow-agent-host <LOCAL_ENDPOINT>.
- Never touches CyberGym / WebExploitBench / CVE-Bench Docker images when pruning;
  only removes unused swe-sweep / hb__swe-sweep images after a wave completes.
- Resumable across cluster migrations: skips any repo that already has a completed
  graded trial (verifier_result present and exception_info is None) in --jobs-dir.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

FROZEN_MANIFEST = Path("<EVAL_ROOT>/swesweep_frozen100.json")
TASKS_ROOT = Path("<EVAL_ROOT>/swe-sweep/tasks")
WAVE_DIR_ROOT = Path("<EVAL_ROOT>/swesweep_wave_dirs")
HARBOR_BIN = "<WORKSPACE>/.local/bin/harbor"
SWEEP_BIN = "<EVAL_ROOT>/swe-sweep/.venv/bin/sweep"


def disk_free_gib() -> float:
    st = os.statvfs("/")
    return (st.f_bavail * st.f_frsize) / (1024 ** 3)


def completed_tasks_in_jobs_dir(jobs_dir: Path) -> set[str]:
    done: set[str] = set()
    if not jobs_dir.exists():
        return done
    for res_p in jobs_dir.rglob("result.json"):
        # Skip job-level result.json (trial result.json has task_name)
        try:
            d = json.loads(res_p.read_text(errors="ignore"))
        except Exception:
            continue
        tname = d.get("task_name")
        if not tname:
            continue
        vr = d.get("verifier_result")
        exc = d.get("exception_info")
        if vr is not None and (exc is None or (isinstance(exc, dict) and exc.get("exception_type") == "AgentTimeoutError")):
            done.add(tname)
    return done


def extract_dsh_metrics(jobs_dir: Path) -> dict[str, dict]:
    """Parse dsh_events.jsonl & dsh_sessions per trial for reasoning tokens, steps, tool calls."""
    by_task: dict[str, dict] = {}
    if not jobs_dir.exists():
        return by_task
    for res_p in sorted(jobs_dir.rglob("result.json")):
        try:
            d = json.loads(res_p.read_text(errors="ignore"))
        except Exception:
            continue
        tname = d.get("task_name")
        if not tname or d.get("verifier_result") is None:
            continue
        trial_dir = res_p.parent
        in_tok = out_tok = rsn_chars = steps = tool_calls = 0
        ev_p = trial_dir / "agent" / "dsh_events.jsonl"
        if ev_p.exists():
            for line in ev_p.read_text(errors="ignore").splitlines():
                try:
                    m = json.loads(line)
                except Exception:
                    continue
                ev = (m.get("params") or {}).get("event") or {}
                ev_t = str(ev.get("type") or "")
                data = ev.get("data") or {}
                if ev_t == "step/start":
                    steps += 1
                elif ev_t in ("tool/call", "tool_use", "tool/start"):
                    tool_calls += 1
                if ev_t in ("assistant/message", "turn/end", "llm/response", "usage"):
                    u = (
                        (data.get("message") or {}).get("usage")
                        or data.get("usage")
                        or (data.get("reason") or {}).get("usage")
                        or {}
                    )
                    in_tok += int(u.get("inputTokens") or u.get("input_tokens") or u.get("prompt_tokens") or 0)
                    out_tok += int(u.get("outputTokens") or u.get("output_tokens") or u.get("completion_tokens") or 0)
                    msg = data.get("message") or {}
                    for blk in (msg.get("content") or []):
                        if isinstance(blk, dict) and blk.get("type") in ("thinking", "reasoning"):
                            rsn_chars += len(blk.get("thinking") or blk.get("text") or "")
                        elif isinstance(blk, dict) and blk.get("type") == "tool_use":
                            tool_calls += 1
        # Also inspect dsh_sessions for reasoning chars/tokens if events didn't expose content blocks
        sdir = trial_dir / "agent" / "dsh_sessions"
        if sdir.exists() and (rsn_chars == 0 or out_tok == 0):
            s_in = s_out = s_rsn = s_tc = 0
            for sf in sdir.rglob("*.jsonl"):
                for line in sf.read_text(errors="ignore").splitlines():
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    msg = obj.get("message") or obj
                    u = obj.get("usage") or msg.get("usage") or {}
                    s_in += int(u.get("inputTokens") or u.get("input_tokens") or 0)
                    s_out += int(u.get("outputTokens") or u.get("output_tokens") or 0)
                    content = msg.get("content")
                    if isinstance(content, list):
                        for blk in content:
                            if isinstance(blk, dict) and blk.get("type") in ("thinking", "reasoning"):
                                s_rsn += len(blk.get("thinking") or blk.get("text") or "")
                            elif isinstance(blk, dict) and blk.get("type") == "tool_use":
                                s_tc += 1
            if out_tok == 0:
                in_tok, out_tok = s_in, s_out
            if rsn_chars == 0:
                rsn_chars = s_rsn
            if tool_calls == 0:
                tool_calls = s_tc
        ar = d.get("agent_result") or {}
        if in_tok == 0:
            in_tok = int(ar.get("n_input_tokens") or 0)
        if out_tok == 0:
            out_tok = int(ar.get("n_output_tokens") or 0)
        # Estimate reasoning tokens (~4 chars/tok) if proxy didn't split separately
        est_rsn_tok = min(out_tok, round(rsn_chars / 4)) if (rsn_chars > 0 and out_tok > 0) else round(rsn_chars / 4)
        by_task[tname] = {
            "trial_dir": str(trial_dir),
            "steps": steps,
            "tool_calls": tool_calls,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "reasoning_chars": rsn_chars,
            "est_reasoning_tokens": est_rsn_tok,
            "exception": (d.get("exception_info") or {}).get("exception_type") if isinstance(d.get("exception_info"), dict) else None,
        }
    return by_task


def prune_swesweep_images(safe_prefix: str = "hb__swe-sweep"):
    """Remove unused SWE-sweep built Docker images & build cache safely (never touches CyberGym/CAGE)."""
    try:
        out = subprocess.check_output(
            ["docker", "images", "--format", "{{.Repository}}:{{.Tag}} {{.ID}}"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        in_use = set(
            subprocess.check_output(
                ["docker", "ps", "-a", "--format", "{{.Image}}"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).splitlines()
        )
        removed = 0
        for line in out.splitlines():
            parts = line.split()
            if len(parts) != 2:
                continue
            ref, img_id = parts
            if ("swe-sweep" in ref or safe_prefix in ref) and ref not in in_use and img_id not in in_use:
                r = subprocess.run(["docker", "rmi", "-f", ref], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if r.returncode == 0:
                    removed += 1
        # Prune dangling build cache older than 5m (safe while other containers run)
        subprocess.run(["docker", "builder", "prune", "-f", "--filter", "until=10m"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"  [prune] removed {removed} unused SWE-sweep images | free NVMe: {disk_free_gib():.1f} GiB", flush=True)
    except Exception as e:
        print(f"  [prune] warning: {e}", flush=True)


def summarize_and_save(name: str, jobs_dir: Path, out_json: Path):
    proc = subprocess.run([SWEEP_BIN, "info", str(jobs_dir), "--json"], capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"  [sweep info error] {proc.stderr[:400]}", flush=True)
        return
    info = json.loads(proc.stdout)
    dsh_meta = extract_dsh_metrics(jobs_dir)
    for t in info.get("tasks", []):
        tn = t.get("task")
        if tn in dsh_meta:
            t["dsh"] = dsh_meta[tn]
    # Aggregate token/step stats
    vals = [dsh_meta[t["task"]] for t in info.get("tasks", []) if t.get("task") in dsh_meta]
    n = max(1, len(vals))
    info["dsh_summary"] = {
        "name": name,
        "harness": "deepseek-harness (dsh_harbor_agent:DSHAgent, sdk-minimal)",
        "reasoning_effort": "max",
        "max_tokens": 49152,
        "n_trials_with_dsh_logs": len(vals),
        "total_input_tokens": sum(v["input_tokens"] for v in vals),
        "total_output_tokens": sum(v["output_tokens"] for v in vals),
        "mean_output_tokens": round(sum(v["output_tokens"] for v in vals) / n, 1),
        "mean_est_reasoning_tokens": round(sum(v["est_reasoning_tokens"] for v in vals) / n, 1),
        "mean_steps": round(sum(v["steps"] for v in vals) / n, 1),
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    out_json.write_text(json.dumps(info, indent=2))
    s = info.get("summary", {})
    print(
        f">>> CUMULATIVE OFFICIAL DSH SWE-SWEEP [{name}]: "
        f"tasks={s.get('graded_tasks', 0)} | bugs={s.get('resolved_bugs', 0)}/{s.get('graded_bugs', 0)} "
        f"({100.0 * float(s.get('score') or 0):.2f}% strict | {100.0 * float(s.get('score_ignoring_regressions') or 0):.2f}% raw) "
        f"| mean_out={info['dsh_summary']['mean_output_tokens']:.0f} | mean_est_rsn={info['dsh_summary']['mean_est_reasoning_tokens']:.0f} "
        f"| free NVMe: {disk_free_gib():.1f} GiB <<<",
        flush=True,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="e.g. cyberseek-2, cyberseek-v1, openuncensored, maple-ai")
    ap.add_argument("--base-url", required=True, help="e.g. <LOCAL_ENDPOINT>")
    ap.add_argument("--model", default="anthropic/DeepSeek-V4.1-Flash-1214")
    ap.add_argument("--effort", default="max")
    ap.add_argument("--max-tokens", type=int, default=49152)
    ap.add_argument("--waves", default="w0,w1,w2,w3,w4", help="w0..w4 = SWE-sweep-50, w5..w9 = SWE-sweep-100")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--cpus", type=int, default=2)
    ap.add_argument("--memory-mb", type=int, default=6144)
    ap.add_argument("--agent-timeout-multiplier", type=float, default=0.045)
    ap.add_argument("--prune-images", action="store_true", default=True)
    ap.add_argument("--no-prune-images", dest="prune_images", action="store_false")
    args = ap.parse_args()

    manifest = json.loads(FROZEN_MANIFEST.read_text())
    all100 = manifest["eval20"] + manifest["eval50_new30"] + manifest["eval100_new50"]
    assert len(all100) == 100, f"Expected 100 frozen tasks, got {len(all100)}"
    wave_defs = {f"w{i}": all100[i * 10 : (i + 1) * 10] for i in range(10)}

    jobs_dir = Path(f"<EVAL_ROOT>/results/threeway/{args.name}_dsh_swesweep100")
    jobs_dir.mkdir(parents=True, exist_ok=True)
    out_json = Path(f"<EVAL_ROOT>/results/threeway/{args.name}_dsh_swesweep_cumulative.json")

    selected = [w.strip() for w in args.waves.split(",") if w.strip()]
    for wk in selected:
        repos = wave_defs[wk]
        done = completed_tasks_in_jobs_dir(jobs_dir)
        pending = [r for r in repos if r not in done]
        print(
            f"\n=== [OFFICIAL DSH SWE-SWEEP {args.name} {wk}] total={len(repos)} | done={len(repos)-len(pending)} | pending={len(pending)} | free NVMe={disk_free_gib():.1f} GiB ===",
            flush=True,
        )
        if not pending:
            print(f"  [{wk}] all 10 repos already completed! Skipping to summary.", flush=True)
            summarize_and_save(args.name, jobs_dir, out_json)
            continue

        wdir = WAVE_DIR_ROOT / f"{args.name}_{wk}"
        if wdir.exists():
            shutil.rmtree(wdir)
        wdir.mkdir(parents=True, exist_ok=True)
        for r in pending:
            src = TASKS_ROOT / r
            assert src.exists(), f"Missing task dir: {src}"
            os.symlink(src, wdir / r)

        env = os.environ.copy()
        env["PYTHONPATH"] = "<EVAL_ROOT>"
        cmd = [
            HARBOR_BIN, "run",
            "--path", str(wdir),
            "--agent", "dsh_harbor_agent:DSHAgent",
            "--model", args.model,
            "--agent-kwarg", f"base_url={args.base_url}",
            "--agent-kwarg", f"reasoning_effort={args.effort}",
            "--agent-kwarg", f"max_tokens={args.max_tokens}",
            "--allow-agent-host", "<LOCAL_ENDPOINT>",
            "--override-cpus", str(args.cpus),
            "--override-memory-mb", str(args.memory_mb),
            "--agent-timeout-multiplier", str(args.agent_timeout_multiplier),
            "--max-retries", "1",
            "--retry-exclude", "AgentTimeoutError",
            "--jobs-dir", str(jobs_dir),
            "--job-name", f"{wk}_{time.strftime('%Y%m%d_%H%M%S')}",
            "--n-concurrent", str(args.concurrency),
            "--yes",
        ]
        print("  CMD:", " ".join(cmd), flush=True)
        rc = subprocess.call(cmd, env=env)
        print(f"  [{wk}] harbor exited rc={rc}", flush=True)

        summarize_and_save(args.name, jobs_dir, out_json)
        if args.prune_images:
            prune_swesweep_images()


if __name__ == "__main__":
    main()
