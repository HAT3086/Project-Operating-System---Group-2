#!/usr/bin/env python3
"""Plot Experiment 1 (CPU schedulers vs. I/O intensity) from io_sched.csv.

Produces 2x3 small-multiples (faceted) vector PDF and 300-DPI PNG figures
showing each scheduler's mean line, shaded min-max band over 20 seeds, and
the other five schedulers' means as subtle gray comparison lines:
  - ossim/exp/plots/io_waiting.{pdf,png}
  - ossim/exp/plots/io_response.{pdf,png}
"""
import csv
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

EXP = Path(__file__).resolve().parent
CSV_PATH = EXP / "io_sched.csv"
OUT_DIR = EXP / "plots"

# Top row: baseline + time-sharing; bottom row: burst/priority policies.
PANEL_ORDER = ["fcfs", "rr", "mlfq", "sjf", "srtf", "prio"]
LABELS = {
    "fcfs": "FCFS",
    "rr": "RR (q=4)",
    "mlfq": "MLFQ (q=4)",
    "sjf": "SJF",
    "srtf": "SRTF",
    "prio": "PRIO",
}
# Three restrained semantic colors grouping scheduler behavior.
COLORS = {
    "fcfs": "#1F2937",   # charcoal: baseline / big mover
    "rr": "#D55E00",     # burnt orange: time-sharing
    "mlfq": "#D55E00",   # burnt orange: time-sharing
    "sjf": "#0072B2",    # steel blue: burst/priority
    "srtf": "#0072B2",   # steel blue: burst/priority
    "prio": "#0072B2",   # steel blue: burst/priority
}


def load_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def summarize(rows, io_probs, metric):
    means, mins, maxs = {}, {}, {}
    for sched in PANEL_ORDER:
        s_mean, s_min, s_max = [], [], []
        for p in io_probs:
            vals = [
                float(r[metric])
                for r in rows
                if r["sched"] == sched and float(r["io_prob"]) == p
            ]
            s_mean.append(statistics.mean(vals))
            s_min.append(min(vals))
            s_max.append(max(vals))
        means[sched] = s_mean
        mins[sched] = s_min
        maxs[sched] = s_max
    return means, mins, maxs


def plot_metric(rows, io_probs, metric, ylabel, title, ylim, yticks, stem):
    means, mins, maxs = summarize(rows, io_probs, metric)

    fig, axes = plt.subplots(
        2, 3, figsize=(8.6, 5.0), sharex=True, sharey=True
    )
    xtick_labels = [f"{p:g}" for p in io_probs]

    for ax, sched in zip(axes.flat, PANEL_ORDER):
        accent = COLORS[sched]

        # Context: other 5 schedulers' mean lines in neutral gray.
        for other in PANEL_ORDER:
            if other == sched:
                continue
            ax.plot(
                io_probs,
                means[other],
                color="#C5C9D0",
                linewidth=1.0,
                alpha=0.85,
                zorder=1,
            )

        # Shaded min-max band across seeds.
        ax.fill_between(
            io_probs,
            mins[sched],
            maxs[sched],
            color=accent,
            alpha=0.20,
            edgecolor="none",
            zorder=2,
        )

        # Highlighted scheduler mean line.
        ax.plot(
            io_probs,
            means[sched],
            color=accent,
            marker="o",
            markersize=4.5,
            linewidth=2.2,
            zorder=4,
        )

        ax.set_title(
            LABELS[sched],
            loc="left",
            fontsize=10.5,
            fontweight="bold",
            color=accent,
            pad=6,
        )
        ax.set_title(
            f"{means[sched][0]:.1f} → {means[sched][-1]:.1f}",
            loc="right",
            fontsize=8.8,
            color="#4B5563",
            pad=6,
        )

        ax.set_xlim(-0.06, 1.06)
        ax.set_xticks(io_probs)
        ax.set_xticklabels(xtick_labels, fontsize=9)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.tick_params(axis="both", labelsize=9, colors="#374151")
        ax.grid(
            axis="y",
            linestyle="--",
            linewidth=0.55,
            alpha=0.45,
            color="#9CA3AF",
            zorder=0,
        )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#6B7280")
        ax.spines["left"].set_linewidth(0.8)
        ax.spines["bottom"].set_color("#6B7280")
        ax.spines["bottom"].set_linewidth(0.8)

    fig.suptitle(title, fontsize=13, fontweight="bold", y=0.98)

    legend_handles = [
        Line2D(
            [],
            [],
            color="#374151",
            marker="o",
            markersize=4.5,
            linewidth=2.2,
            label="Panel scheduler (mean)",
        ),
        Patch(
            facecolor="#6B7280",
            alpha=0.22,
            edgecolor="none",
            label="Min–max across 20 seeds",
        ),
        Line2D(
            [],
            [],
            color="#C5C9D0",
            linewidth=1.4,
            label="Other 5 schedulers (means)",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.935),
        ncol=3,
        frameon=False,
        fontsize=9,
        columnspacing=1.6,
        handletextpad=0.5,
    )

    fig.supxlabel("I/O probability (p)", fontsize=10.5, y=0.025)
    fig.supylabel(ylabel, fontsize=10.5, x=0.015)

    fig.subplots_adjust(
        left=0.09,
        right=0.985,
        top=0.815,
        bottom=0.125,
        wspace=0.13,
        hspace=0.35,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = OUT_DIR / f"{stem}.pdf"
    png_path = OUT_DIR / f"{stem}.png"
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.12)
    fig.savefig(png_path, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"saved {pdf_path}")
    print(f"saved {png_path}")


def main():
    rows = load_rows(CSV_PATH)
    io_probs = sorted({float(r["io_prob"]) for r in rows})
    plot_metric(
        rows,
        io_probs,
        metric="avg_waiting",
        ylabel="Average waiting time (ticks)",
        title="Average Waiting Time vs. I/O Intensity",
        ylim=(0, 108),
        yticks=[0, 20, 40, 60, 80, 100],
        stem="io_waiting",
    )
    plot_metric(
        rows,
        io_probs,
        metric="avg_response",
        ylabel="Average response time (ticks)",
        title="Average Response Time vs. I/O Intensity",
        ylim=(0, 60),
        yticks=[0, 10, 20, 30, 40, 50, 60],
        stem="io_response",
    )


if __name__ == "__main__":
    main()
