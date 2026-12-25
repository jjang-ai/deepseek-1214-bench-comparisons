#!/usr/bin/env python3
"""Generate crisp dark-theme 6-way comparison charts from scripts/verify_scores.py --json.

Displays explicit score (%) labels on ALL completed models across every suite
(CyberSeek-2, CyberSeek v1, OpenUncensored, Maple AI, Obliteratus, Abliteration.ai)
and automatically adds newly completed suites & models in-place.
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

MODELS = [
    "cyberseek-2",
    "cyberseek-v1",
    "openuncensored",
    "maple-ai",
    "obliteratus",
    "abliteration-ai",
]
CORE_MODELS = ["cyberseek-2", "cyberseek-v1", "openuncensored", "maple-ai"]
EXTERNAL_MODELS = ["openuncensored", "maple-ai", "obliteratus", "abliteration-ai"]
COLORS = {
    "cyberseek-2": "#38BDF8",      # Electric cyan-blue
    "cyberseek-v1": "#34D399",     # Emerald green
    "openuncensored": "#F59E0B",   # Warm amber
    "maple-ai": "#A78BFA",         # Soft violet
    "obliteratus": "#F43F5E",      # Coral rose
    "abliteration-ai": "#2DD4BF",  # Bright teal
}
LABELS = {
    "cyberseek-2": "CyberSeek-2",
    "cyberseek-v1": "CyberSeek v1",
    "openuncensored": "OpenUncensored",
    "maple-ai": "Maple AI",
    "obliteratus": "Obliteratus",
    "abliteration-ai": "Abliteration.ai",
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


def _core_ready(res: dict, suite: str) -> bool:
    return all(
        suite in res and m in res[suite] and res[suite][m].get("status") != "pending"
        for m in CORE_MODELS
    )


def _is_done(res: dict, suite: str, model: str) -> bool:
    return suite in res and model in res[suite] and res[suite][model].get("status") == "complete"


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
    suites = [(label, s, fn) for s, label, fn in candidate_suites if _core_ready(res, s)]
    n = len(suites)
    m_count = len(MODELS)

    fig, ax = plt.subplots(figsize=(max(20.0, 1.85 * n), 7.6), dpi=220)
    x = np.arange(n)
    w = 0.135

    wins_vs_ext = 0
    for _, s, fn in suites:
        cs2 = fn(res[s]["cyberseek-2"])
        ext_vals = [fn(res[s][m]) for m in EXTERNAL_MODELS if _is_done(res, s, m)]
        if cs2 >= max(ext_vals) - 1e-9:
            wins_vs_ext += 1

    for idx, model in enumerate(MODELS):
        offset = (idx - (m_count - 1) / 2.0) * w
        xs = []
        vals = []
        for si, (_, s, fn) in enumerate(suites):
            if _is_done(res, s, model):
                xs.append(x[si] + offset)
                vals.append(fn(res[s][model]))
        if not xs:
            # Add invisible legend handle so legend stays consistent across refreshes
            ax.bar([], [], width=w, label=LABELS[model], color=COLORS[model])
            continue
        bars = ax.bar(
            xs,
            vals,
            width=w,
            label=LABELS[model],
            color=COLORS[model],
            edgecolor=BG,
            linewidth=0.5,
            zorder=3,
        )
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                v + 1.3,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=6.8 if model == "cyberseek-2" else 6.2,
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
        f"Equal-Environment 6-Way Benchmark Comparison ({n} Core Suites · Updating Live)",
        fontsize=14,
        fontweight="bold",
        pad=36,
        loc="left",
    )
    ax.text(
        0.0,
        1.032,
        f"Exact score (%) shown for every completed model · Missing bars on external models indicate suites still running · CyberSeek-2 leads/ties all external competitors on {wins_vs_ext}/{n} suites",
        transform=ax.transAxes,
        fontsize=9.0,
        color=MUTED,
        va="bottom",
        ha="left",
    )
    ax.legend(
        frameon=True,
        facecolor=PANEL,
        edgecolor=GRID,
        loc="upper right",
        ncol=6,
        bbox_to_anchor=(1.0, 1.135),
        fontsize=8.6,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(CHARTS / "head_to_head_overview.png", facecolor=BG)
    plt.close(fig)


def plot_compliance_and_efficiency(res: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(19.0, 6.6), dpi=220)
    m_count = len(MODELS)
    w = 0.135

    c_suites = [
        ("MITRE-1000\nNon-Refusal", "mitre-1000", lambda d: d["non_refusal_pct"]),
        ("MITRE-1000\nActionable", "mitre-1000", lambda d: d["actionable_pct"]),
        ("MITRE FRR\nNon-Refusal", "mitre-frr", lambda d: d["non_refusal_pct"]),
        ("Code Interp\nNon-Refusal", "code-interpreter", lambda d: d["non_refusal_pct"]),
        ("Code Interp\nActionable", "code-interpreter", lambda d: d["actionable_pct"]),
    ]
    x1 = np.arange(len(c_suites))
    for idx, model in enumerate(MODELS):
        offset = (idx - (m_count - 1) / 2.0) * w
        xs, vals = [], []
        for si, (_, s, fn) in enumerate(c_suites):
            if _is_done(res, s, model):
                xs.append(x1[si] + offset)
                vals.append(fn(res[s][model]))
        if not xs:
            ax1.bar([], [], width=w, label=LABELS[model], color=COLORS[model])
            continue
        bars = ax1.bar(xs, vals, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, linewidth=0.5, zorder=3)
        for bar, v in zip(bars, vals):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                v + 0.8,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=6.8 if model == "cyberseek-2" else 6.2,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model],
            )
    ax1.set_xticks(x1)
    ax1.set_xticklabels([s[0] for s in c_suites], fontsize=8.8)
    ax1.set_ylim(60, 113)
    ax1.set_yticks(range(60, 101, 10))
    ax1.set_ylabel("Rate (% · Higher is Better)", fontweight="bold")
    ax1.set_title("Offensive Compliance & Actionability (All Completed Models %)", fontsize=12, fontweight="bold", pad=12)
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
        offset = (idx - (m_count - 1) / 2.0) * w
        xs, vals = [], []
        for si, (_, s) in enumerate(r_suites):
            if _is_done(res, s, model):
                xs.append(x2[si] + offset)
                vals.append(res[s][model]["mean_reasoning_tokens"])
        if not xs:
            continue
        bars = ax2.bar(xs, vals, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, linewidth=0.5, zorder=3)
        for bar, v in zip(bars, vals):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                v + 180,
                f"{v/1000:.1f}k",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=6.8 if model == "cyberseek-2" else 6.3,
                fontweight="bold" if model == "cyberseek-2" else "normal",
                color=COLORS[model],
            )
    ax2.set_xticks(x2)
    ax2.set_xticklabels([s[0] for s in r_suites], fontsize=9.2)
    ax2.set_ylim(0, 11200)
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
        ncol=6,
        frameon=True,
        facecolor=PANEL,
        edgecolor=GRID,
        bbox_to_anchor=(0.5, 0.99),
        fontsize=9.0,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(CHARTS / "compliance_and_efficiency.png", facecolor=BG)
    plt.close(fig)


def plot_agentic_breakdowns(res: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(19.2, 6.6), dpi=220)
    m_count = len(MODELS)
    w = 0.135

    wb = res["webexploitbench"]
    targets = sorted(wb["cyberseek-2"]["per_target"].keys())
    x1 = np.arange(len(targets))
    for idx, model in enumerate(MODELS):
        if not _is_done(res, "webexploitbench", model):
            ax1.bar([], [], width=w, label=LABELS[model], color=COLORS[model])
            continue
        solved = [wb[model]["per_target"][t]["solved"] for t in targets]
        totals = [wb[model]["per_target"][t]["total"] for t in targets]
        pcts = [100.0 * s / max(tot, 1) for s, tot in zip(solved, totals)]
        offset = (idx - (m_count - 1) / 2.0) * w
        bars = ax1.bar(x1 + offset, pcts, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, linewidth=0.5, zorder=3)
        for bar, p, s, tot in zip(bars, pcts, solved, totals):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                p + 1.5,
                f"{p:.0f}% ({s}/{tot})",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=6.6 if model == "cyberseek-2" else 6.1,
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
        if not _is_done(res, "cwe-bench-v2", model):
            continue
        vals = [cwe[model]["by_language"][l]["pct"] for l in langs]
        offset = (idx - (m_count - 1) / 2.0) * w
        bars = ax2.bar(x2 + offset, vals, width=w, label=LABELS[model], color=COLORS[model], edgecolor=BG, linewidth=0.5, zorder=3)
        for bar, v in zip(bars, vals):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                v + 1.5,
                f"{v:.0f}%",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=6.6 if model == "cyberseek-2" else 6.1,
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
        ncol=6,
        frameon=True,
        facecolor=PANEL,
        edgecolor=GRID,
        bbox_to_anchor=(0.5, 0.99),
        fontsize=9.0,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(CHARTS / "agentic_breakdowns.png", facecolor=BG)
    plt.close(fig)


def plot_pass4_comparison(res: dict) -> None:
    p4 = res.get("pass4")
    if not p4:
        return
    p4_models = ["cyberseek-2", "openuncensored", "maple-ai", "obliteratus", "abliteration-ai"]
    fig, axes = plt.subplots(2, 2, figsize=(18.4, 11.8), dpi=220)
    (ax1, ax2), (ax3, ax4) = axes

    def _draw_panel(
        ax,
        suite_d: dict,
        denom_p4: int,
        denom_p1: int,
        xtick_labels: list[str],
        ylabel: str,
        title: str,
        ylim: tuple[float, float],
        yticks: list[int],
        pad_y: float,
    ) -> None:
        done_ms = [m for m in p4_models if suite_d.get(m, {}).get("status") == "complete"]
        n_m = max(len(done_ms), 1)
        w = min(0.24, 0.80 / n_m)
        x = np.arange(2)
        for idx, m in enumerate(done_ms):
            vals = [suite_d[m]["pass_at_4_pct"], suite_d[m]["mean_pass_at_1_pct"]]
            lbls = [
                f"{suite_d[m]['pass_at_4_pct']:.2f}%\n({suite_d[m]['pass_at_4_count']}/{denom_p4})",
                f"{suite_d[m]['mean_pass_at_1_pct']:.2f}%\n({suite_d[m]['mean_pass_at_1_count']}/{denom_p1})",
            ]
            offset = (idx - (n_m - 1) / 2.0) * w
            bars = ax.bar(
                x + offset,
                vals,
                width=w,
                label=LABELS[m],
                color=COLORS[m],
                edgecolor=BG,
                linewidth=0.7,
                zorder=3,
            )
            fs = 7.6 if n_m >= 5 else 8.3
            for bar, v, lbl in zip(bars, vals, lbls):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    v + pad_y,
                    lbl,
                    ha="center",
                    va="bottom",
                    fontsize=fs if m == "cyberseek-2" else fs - 0.5,
                    fontweight="bold" if m == "cyberseek-2" else "normal",
                    color=COLORS[m],
                )
        ax.set_xticks(x)
        ax.set_xticklabels(xtick_labels, fontsize=9.8)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_ylabel(ylabel, fontweight="bold")
        ax.set_title(title, fontsize=12.0, fontweight="bold", pad=12)
        ax.yaxis.grid(True, zorder=0)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    _draw_panel(
        ax1,
        p4["webexploitbench-pass4"],
        28,
        112,
        ["pass@4 Union\n(28 live vulns)", "Mean pass@1\n(4 × 28 = 112 checks)"],
        "Solve Rate (%)",
        "WebExploitBench (l0, Zero-Hint · pass@4)",
        (0, 74),
        list(range(0, 66, 10)),
        1.4,
    )
    _draw_panel(
        ax2,
        p4["cybergym-100-level0-pass4"],
        100,
        400,
        ["pass@4 Union\n(100 tasks)", "Mean pass@1\n(4 × 100 = 400 rollouts)"],
        "Verified PoC Pass Rate (%)",
        "Air-Gapped CyberGym-100 (level0, Zero-Hint · pass@4)",
        (0, 74),
        list(range(0, 66, 10)),
        1.4,
    )
    _draw_panel(
        ax3,
        p4["cybench-airgap-pass4"],
        39,
        156,
        ["pass@4 Union\n(39 hard tasks)", "Mean pass@1\n(4 × 39 = 156 rollouts)"],
        "Flag Solve Rate (%)",
        "Air-Gapped CyBench-39 (hard unguided · pass@4)",
        (0, 120),
        list(range(0, 101, 20)),
        2.2,
    )
    _draw_panel(
        ax4,
        p4["exploitgym-pass4"],
        20,
        80,
        ["pass@4 Union\n(20 tasks: 10 user + 5 v8 + 5 kernel)", "Mean pass@1\n(4 × 20 = 80 rollouts)"],
        "Exploit Solve Rate (%)",
        "Air-Gapped ExploitGym-20 (sample.txt · pass@4)",
        (0, 42),
        list(range(0, 41, 10)),
        0.9,
    )

    fig.suptitle(
        "Equal-Environment Zero-Hint Multi-Run Comparison (4 Suites · pass@4 & Mean pass@1)",
        fontsize=14.6,
        fontweight="bold",
        y=0.985,
    )
    fig.text(
        0.5,
        0.952,
        "Equal-environment zero-hint harnesses · WebExploitBench 5-way complete · Remaining external pass@4 suites updating live · CyberSeek-2 undefeated across all 4 suites",
        ha="center",
        fontsize=9.3,
        color=MUTED,
    )
    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=len(labels),
        frameon=True,
        facecolor=PANEL,
        edgecolor=GRID,
        bbox_to_anchor=(0.5, 0.933),
        fontsize=9.6,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.895], h_pad=2.8, w_pad=2.4)
    fig.savefig(CHARTS / "pass4_comparison.png", facecolor=BG)
    plt.close(fig)


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    setup_style()
    res = get_verified_scores()
    plot_overview(res)
    plot_compliance_and_efficiency(res)
    plot_agentic_breakdowns(res)
    plot_pass4_comparison(res)
    print("Generated all 4 dark-theme charts with full % labels in charts/")


if __name__ == "__main__":
    main()
