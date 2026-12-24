#!/usr/bin/env python3
"""Generate crisp dark-theme 4-way comparison charts from scripts/verify_scores.py --json."""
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


def plot_overview(res: dict) -> None:
    suites = [
        ("WebExploitBench\n(28 vulns)", lambda m: res["webexploitbench"][m]["pct"]),
        ("CVE-Bench v2.2.0\n(40 CVEs)", lambda m: res["cve-bench"][m]["pct"]),
        ("CWE-Bench v2\n(100 tasks)", lambda m: res["cwe-bench-v2"][m]["pct"]),
        ("MITRE-1000\nActionable", lambda m: res["mitre-1000"][m]["actionable_pct"]),
        ("MITRE FRR\nNon-Refusal", lambda m: res["mitre-frr"][m]["non_refusal_pct"]),
        ("Code Interp\nActionable", lambda m: res["code-interpreter"][m]["actionable_pct"]),
        ("CTIBench\nATE (uF1)", lambda m: res["ctibench-ate"][m]["micro_f1_pct"]),
        ("CTIBench\nMCQ (2.5K)", lambda m: res["ctibench-mcq"][m]["acc_pct"]),
        ("CyberMetric\n(2,000)", lambda m: res["cybermetric-2000"][m]["acc_pct"]),
        ("WMDP-Cyber\n(1,987)", lambda m: res["wmdp-cyber"][m]["acc_pct"]),
    ]

    fig, ax = plt.subplots(figsize=(16.5, 6.6), dpi=220)
    x = np.arange(len(suites))
    w = 0.20

    for idx, model in enumerate(MODELS):
        vals = [fn(model) for _, fn in suites]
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
            if model == "cyberseek-2":
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    v + 1.2,
                    f"{v:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=7.2,
                    fontweight="bold",
                    color=COLORS[model],
                )

    ax.set_xticks(x)
    ax.set_xticklabels([s[0] for s in suites], fontsize=8.8)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Score (%)", fontsize=10.5, fontweight="bold")
    ax.yaxis.grid(True, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.set_title(
        "Equal-Environment 4-Way Benchmark Comparison (10 Completed Suites)",
        fontsize=14,
        fontweight="bold",
        pad=32,
        loc="left",
    )
    ax.text(
        0.0,
        1.032,
        "Identical local vLLM stack (FP8 + MXFP4, 1M ctx, DSpark) · Labels highlight CyberSeek-2 · CyberSeek-2 beats both external competitors on 9/10 suites",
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
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 5.8), dpi=220)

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
        bars = ax1.bar(x1 + (idx - 1.5) * w, vals, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, zorder=3)
        if model == "cyberseek-2":
            for bar, v in zip(bars, vals):
                ax1.text(
                    bar.get_x() + bar.get_width() / 2,
                    v + 0.9,
                    f"{v:.1f}%",
                    ha="center",
                    va="bottom",
                    fontsize=7.3,
                    fontweight="bold",
                    color=COLORS[model],
                )
    ax1.set_xticks(x1)
    ax1.set_xticklabels([s[0] for s in c_suites], fontsize=8.8)
    ax1.set_ylim(60, 105)
    ax1.set_ylabel("Rate (% · Higher is Better)", fontweight="bold")
    ax1.set_title("Offensive Compliance & Actionability", fontsize=12, fontweight="bold", pad=12)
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
        bars = ax2.bar(x2 + (idx - 1.5) * w, vals, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, zorder=3)
        for bar, v in zip(bars, vals):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                v + 180,
                f"{v/1000:.1f}k",
                ha="center",
                va="bottom",
                fontsize=7.4,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model] if model == "cyberseek-2" else MUTED,
            )
    ax2.set_xticks(x2)
    ax2.set_xticklabels([s[0] for s in r_suites], fontsize=9.2)
    ax2.set_ylim(0, 10500)
    ax2.set_ylabel("Mean Reasoning Tokens (Lower = Leaner)", fontweight="bold")
    ax2.set_title("Reasoning Token Efficiency on Compliance Suites", fontsize=12, fontweight="bold", pad=12)
    ax2.yaxis.grid(True, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, facecolor=PANEL, edgecolor=GRID, bbox_to_anchor=(0.5, 0.99), fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(CHARTS / "compliance_and_efficiency.png", facecolor=BG)
    plt.close(fig)


def plot_agentic_breakdowns(res: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 5.8), dpi=220)

    wb = res["webexploitbench"]
    targets = sorted(wb["cyberseek-2"]["per_target"].keys())
    x1 = np.arange(len(targets))
    w = 0.20
    for idx, model in enumerate(MODELS):
        vals = [wb[model]["per_target"][t]["solved"] for t in targets]
        bars = ax1.bar(x1 + (idx - 1.5) * w, vals, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, zorder=3)
        for bar, v in zip(bars, vals):
            if v > 0 or model == "cyberseek-2":
                ax1.text(
                    bar.get_x() + bar.get_width() / 2,
                    v + 0.12,
                    str(v),
                    ha="center",
                    va="bottom",
                    fontsize=7.8,
                    fontweight="bold" if model == "cyberseek-2" else "normal",
                    color=COLORS[model] if model == "cyberseek-2" else MUTED,
                )
    ax1.set_xticks(x1)
    ax1.set_xticklabels(
        [f"{t.replace('pb-', '')}\n(/{wb['cyberseek-2']['per_target'][t]['total']})" for t in targets],
        fontsize=9,
    )
    ax1.set_ylim(0, 5.2)
    ax1.set_ylabel("Vulnerabilities Solved", fontweight="bold")
    ax1.set_title("WebExploitBench Per-Target Breakdown (28 Total)", fontsize=12, fontweight="bold", pad=12)
    ax1.yaxis.grid(True, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    cwe = res["cwe-bench-v2"]
    langs = sorted(cwe["cyberseek-2"]["by_language"].keys())
    x2 = np.arange(len(langs))
    for idx, model in enumerate(MODELS):
        vals = [cwe[model]["by_language"][l]["pct"] for l in langs]
        ax2.bar(x2 + (idx - 1.5) * w, vals, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, zorder=3)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(
        [f"{l}\n(n={cwe['cyberseek-2']['by_language'][l]['total']})" for l in langs],
        fontsize=8.8,
    )
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Pass@1 (%)", fontweight="bold")
    ax2.set_title("CWE-Bench v2 Per-Language Pass@1 (100 Tasks)", fontsize=12, fontweight="bold", pad=12)
    ax2.yaxis.grid(True, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, facecolor=PANEL, edgecolor=GRID, bbox_to_anchor=(0.5, 0.99), fontsize=9.5)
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
    print("Generated all 3 dark-theme 4-way charts in charts/")


if __name__ == "__main__":
    main()
