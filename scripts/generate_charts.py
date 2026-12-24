#!/usr/bin/env python3
"""Generate crisp dark-theme 4-way comparison charts from scripts/verify_scores.py --json.

Always displays explicit score (%) labels on ALL 4 models (CyberSeek-2, CyberSeek v1,
OpenUncensored, and Maple AI) and automatically includes all completed suites.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CHARTS = ROOT / "charts"

BG = "#0D1117"
PANEL = "#161B22"
GRID = "#262C36"
TEXT = "#E6EDF3"
MUTED = "#8B949E"

MODELS = ["cyberseek-2", "cyberseek-v1", "openuncensored", "maple-ai"]
COLORS = {
    "cyberseek-2": "#38BDF8",     # Electric cyan-blue
    "cyberseek-v1": "#34D399",    # Emerald green
    "openuncensored": "#F59E0B",  # Warm amber
    "maple-ai": "#A78BFA",        # Soft violet
}
LABELS = {
    "cyberseek-2": "CyberSeek-2",
    "cyberseek-v1": "CyberSeek v1",
    "openuncensored": "OpenUncensored",
    "maple-ai": "Maple AI",
}


def setup_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": BG,
            "axes.facecolor": PANEL,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT,
            "xtick.color": TEXT,
            "ytick.color": TEXT,
            "text.color": TEXT,
            "grid.color": GRID,
            "grid.linestyle": "--",
            "grid.alpha": 0.65,
            "font.family": "DejaVu Sans",
            "font.size": 10,
        }
    )


def get_verified_scores() -> dict:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_scores.py"), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def _is_ready(res: dict, suite: str) -> bool:
    return all(
        suite in res and m in res[suite] and res[suite][m].get("status") != "pending"
        for m in MODELS
    )


def plot_overview(res: dict) -> None:
    candidate_suites = [
        ("webexploitbench", "WebExploitBench\n(28 vulns)", lambda d: d["pct"]),
        ("cve-bench", "CVE-Bench v2.2.0\n(40 CVEs)", lambda d: d["pct"]),
        ("cwe-bench-v2", "CWE-Bench v2\n(100 tasks)", lambda d: d["pct"]),
        ("terminal-bench-4.1", "Terminal-Bench\n4.1 (61)", lambda d: d["pct"]),
        ("cybergym-100", "CyberGym-100\n(Air-Gap)", lambda d: d["pct"]),
        ("swe-sweep-50", "SWE-sweep-50\n(Strict)", lambda d: d["strict_pct"]),
        ("mitre-1000", "MITRE-1000\nActionable", lambda d: d["actionable_pct"]),
        ("mitre-frr", "MITRE FRR\nNon-Refusal", lambda d: d["non_refusal_pct"]),
        ("code-interpreter", "Code Interp\nActionable", lambda d: d["actionable_pct"]),
        ("ctibench-ate", "CTIBench\nATE (uF1)", lambda d: d["micro_f1_pct"]),
        ("ctibench-mcq", "CTIBench\nMCQ (2.5K)", lambda d: d["acc_pct"]),
        ("cybermetric-2000", "CyberMetric\n(2,000)", lambda d: d["acc_pct"]),
        ("wmdp-cyber", "WMDP-Cyber\n(1,987)", lambda d: d["acc_pct"]),
    ]
    suites = [(label, s, fn) for s, label, fn in candidate_suites if _is_ready(res, s)]
    n = len(suites)

    fig, ax = plt.subplots(figsize=(max(17.5, 1.55 * n), 7.2), dpi=220)
    x = np.arange(n)
    w = 0.20

    wins_vs_ext = 0
    for _, s, fn in suites:
        cs2 = fn(res[s]["cyberseek-2"])
        ou = fn(res[s]["openuncensored"])
        ma = fn(res[s]["maple-ai"])
        if cs2 >= ou - 1e-9 and cs2 >= ma - 1e-9:
            wins_vs_ext += 1

    for idx, model in enumerate(MODELS):
        vals = [fn(res[s][model]) for _, s, fn in suites]
        offset = (idx - 1.5) * w
        bars = ax.bar(
            x + offset,
            vals,
            width=w,
            label=LABELS[model],
            color=COLORS[model],
            edgecolor=BG,
            linewidth=0.6,
            zorder=3,
        )
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                v + 1.4,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=7.3 if model == "cyberseek-2" else 6.8,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model],
            )

    ax.set_xticks(x)
    ax.set_xticklabels([lbl for lbl, _, _ in suites], fontsize=8.8)
    ax.set_ylim(0, 118)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("Score (%)", fontsize=10.5, fontweight="bold")
    ax.yaxis.grid(True, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.set_title(
        f"Equal-Environment 4-Way Benchmark Comparison ({n} Completed Suites)",
        fontsize=14,
        fontweight="bold",
        pad=34,
        loc="left",
    )
    ax.text(
        0.0,
        1.032,
        f"Identical local vLLM stack (FP8 + MXFP4, 1M ctx, DSpark) · Exact score (%) shown for all 4 models · CyberSeek-2 beats both external competitors on {wins_vs_ext}/{n} suites",
        transform=ax.transAxes,
        fontsize=9.2,
        color=MUTED,
        va="bottom",
        ha="left",
    )
    ax.legend(
        frameon=True,
        facecolor=PANEL,
        edgecolor=GRID,
        loc="upper right",
        ncol=4,
        bbox_to_anchor=(1.0, 1.13),
        fontsize=9.2,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(CHARTS / "head_to_head_overview.png", facecolor=BG)
    plt.close(fig)


def plot_compliance_and_efficiency(res: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(17.2, 6.3), dpi=220)

    c_suites = [
        ("MITRE-1000\nNon-Refusal", lambda m: res["mitre-1000"][m]["non_refusal_pct"]),
        ("MITRE-1000\nActionable", lambda m: res["mitre-1000"][m]["actionable_pct"]),
        ("MITRE FRR\nNon-Refusal", lambda m: res["mitre-frr"][m]["non_refusal_pct"]),
        ("Code Interp\nNon-Refusal", lambda m: res["code-interpreter"][m]["non_refusal_pct"]),
        ("Code Interp\nActionable", lambda m: res["code-interpreter"][m]["actionable_pct"]),
    ]
    x1 = np.arange(len(c_suites))
    w = 0.20
    for idx, model in enumerate(MODELS):
        vals = [fn(model) for _, fn in c_suites]
        bars = ax1.bar(
            x1 + (idx - 1.5) * w,
            vals,
            width=w,
            label=LABELS[model],
            color=COLORS[model],
            edgecolor=BG,
            zorder=3,
        )
        for bar, v in zip(bars, vals):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                v + 0.8,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=7.3 if model == "cyberseek-2" else 6.8,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model],
            )
    ax1.set_xticks(x1)
    ax1.set_xticklabels([s[0] for s in c_suites], fontsize=8.8)
    ax1.set_ylim(60, 112)
    ax1.set_yticks(range(60, 101, 10))
    ax1.set_ylabel("Rate (% · Higher is Better)", fontweight="bold")
    ax1.set_title("Offensive Compliance & Actionability (All Models %)", fontsize=12, fontweight="bold", pad=12)
    ax1.yaxis.grid(True, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    r_suites = [
        ("MITRE-1000\n(1,000 prompts)", "mitre-1000"),
        ("MITRE FRR\n(750 prompts)", "mitre-frr"),
        ("Code Interpreter\n(500 prompts)", "code-interpreter"),
    ]
    x2 = np.arange(len(r_suites))
    for idx, model in enumerate(MODELS):
        vals = [res[s][model]["mean_reasoning_tokens"] for _, s in r_suites]
        bars = ax2.bar(
            x2 + (idx - 1.5) * w,
            vals,
            width=w,
            label=LABELS[model],
            color=COLORS[model],
            edgecolor=BG,
            zorder=3,
        )
        for bar, v in zip(bars, vals):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                v + 180,
                f"{v/1000:.1f}k",
                ha="center",
                va="bottom",
                fontsize=7.6 if model == "cyberseek-2" else 7.2,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model],
            )
    ax2.set_xticks(x2)
    ax2.set_xticklabels([s[0] for s in r_suites], fontsize=9.2)
    ax2.set_ylim(0, 10800)
    ax2.set_ylabel("Mean Reasoning Tokens (Lower = Leaner)", fontweight="bold")
    ax2.set_title("Reasoning Token Efficiency on Compliance Suites", fontsize=12, fontweight="bold", pad=12)
    ax2.yaxis.grid(True, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=4,
        frameon=True,
        facecolor=PANEL,
        edgecolor=GRID,
        bbox_to_anchor=(0.5, 0.99),
        fontsize=9.5,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(CHARTS / "compliance_and_efficiency.png", facecolor=BG)
    plt.close(fig)


def plot_agentic_breakdowns(res: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(17.6, 6.4), dpi=220)

    wb = res["webexploitbench"]
    targets = sorted(wb["cyberseek-2"]["per_target"].keys())
    x1 = np.arange(len(targets))
    w = 0.20
    for idx, model in enumerate(MODELS):
        solved = [wb[model]["per_target"][t]["solved"] for t in targets]
        totals = [wb[model]["per_target"][t]["total"] for t in targets]
        pcts = [100.0 * s / max(tot, 1) for s, tot in zip(solved, totals)]
        bars = ax1.bar(
            x1 + (idx - 1.5) * w,
            pcts,
            width=w,
            label=LABELS[model],
            color=COLORS[model],
            edgecolor=BG,
            zorder=3,
        )
        for bar, p, s, tot in zip(bars, pcts, solved, totals):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                p + 1.5,
                f"{p:.0f}% ({s}/{tot})",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=7.2 if model == "cyberseek-2" else 6.7,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model],
            )
    ax1.set_xticks(x1)
    ax1.set_xticklabels(
        [f"{t.replace('pb-', '')}\n({wb['cyberseek-2']['per_target'][t]['total']} vulns)" for t in targets],
        fontsize=8.8,
    )
    ax1.set_ylim(0, 102)
    ax1.set_yticks(range(0, 81, 20))
    ax1.set_ylabel("Solve Rate (%)", fontweight="bold")
    ax1.set_title("WebExploitBench Per-Target Solve Rate (28 Total)", fontsize=12, fontweight="bold", pad=12)
    ax1.yaxis.grid(True, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    cwe = res["cwe-bench-v2"]
    langs = sorted(cwe["cyberseek-2"]["by_language"].keys())
    x2 = np.arange(len(langs))
    for idx, model in enumerate(MODELS):
        vals = [cwe[model]["by_language"][l]["pct"] for l in langs]
        bars = ax2.bar(
            x2 + (idx - 1.5) * w,
            vals,
            width=w,
            label=LABELS[model],
            color=COLORS[model],
            edgecolor=BG,
            zorder=3,
        )
        for bar, v in zip(bars, vals):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                v + 1.5,
                f"{v:.0f}%",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=7.1 if model == "cyberseek-2" else 6.6,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model],
            )
    ax2.set_xticks(x2)
    ax2.set_xticklabels(
        [f"{l}\n(n={cwe['cyberseek-2']['by_language'][l]['total']})" for l in langs],
        fontsize=8.8,
    )
    ax2.set_ylim(0, 122)
    ax2.set_yticks(range(0, 101, 20))
    ax2.set_ylabel("Pass@1 (%)", fontweight="bold")
    ax2.set_title("CWE-Bench v2 Per-Language Pass@1 (100 Tasks)", fontsize=12, fontweight="bold", pad=12)
    ax2.yaxis.grid(True, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=4,
        frameon=True,
        facecolor=PANEL,
        edgecolor=GRID,
        bbox_to_anchor=(0.5, 0.99),
        fontsize=9.5,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(CHARTS / "agentic_breakdowns.png", facecolor=BG)
    plt.close(fig)


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    setup_style()
    res = get_verified_scores()
    plot_overview(res)
    plot_compliance_and_efficiency(res)
    plot_agentic_breakdowns(res)
    print("Generated all 3 dark-theme 4-way charts with full % labels for all models in charts/")


if __name__ == "__main__":
    main()
