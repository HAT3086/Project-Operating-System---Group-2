#!/usr/bin/env python3
"""Plot Experiment 2 (page replacement: faults & CPU utilization vs. frames).

Reads ossim/exp/paging.csv (10 seeds x 3 policies x 8 frame counts) and writes:
  - ossim/exp/plots/paging_faults.{pdf,png}
  - ossim/exp/plots/paging_util.{pdf,png}
Also refreshes reporting/final_slides/plots/paging_{faults,util}.pdf if that
directory exists so the Overleaf slide deck stays in sync with the CSV.
"""
import csv
import shutil
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXP = Path(__file__).resolve().parent
CSV_PATH = EXP / "paging.csv"
OUT_DIR = EXP / "plots"
SLIDE_PLOTS = EXP.parent.parent / "reporting" / "final_slides" / "plots"

POLICIES = ["fifo", "lru", "clock"]
LABELS = {"fifo": "FIFO", "lru": "LRU", "clock": "Clock"}
COLORS = {"fifo": "#D55E00", "lru": "#0072B2", "clock": "#009E73"}
MARKERS = {"fifo": "s", "lru": "o", "clock": "^"}


def load_rows():
    with open(CSV_PATH, newline="") as f:
        return list(csv.DictReader(f))


def plot_metric(rows, frames, metric, ylabel, title, ylim, stem, hot_label_y):
    fig, ax = plt.subplots(figsize=(5.3, 3.25))

    # Mark hot working-set size (4 procs x 4 hot pages = 16 frames).
    ax.axvline(16, color="#CA1F27", linestyle="--", linewidth=1.1, alpha=0.85, zorder=1)
    ax.text(
        17.3,
        hot_label_y,
        "Hot set\n(4×4 = 16)",
        color="#CA1F27",
        fontsize=8.0,
        fontweight="bold",
        va="top",
        ha="left",
    )

    for pol in POLICIES:
        means, mins, maxs = [], [], []
        for fr in frames:
            vals = [
                float(r[metric])
                for r in rows
                if r["replace"] == pol and int(r["frames"]) == fr
            ]
            means.append(statistics.mean(vals))
            mins.append(min(vals))
            maxs.append(max(vals))

        ax.fill_between(
            frames, mins, maxs,
            color=COLORS[pol], alpha=0.13, edgecolor="none", zorder=2
        )
        ax.plot(
            frames, means,
            label=LABELS[pol],
            color=COLORS[pol],
            marker=MARKERS[pol],
            markersize=4.8,
            linewidth=2.0,
            zorder=4,
        )

    ax.set_xticks(frames)
    ax.set_xticklabels([str(fr) for fr in frames], fontsize=8.5)
    ax.set_xlim(1, 67)
    ax.set_ylim(*ylim)
    ax.tick_params(axis="y", labelsize=8.5, colors="#374151")
    ax.tick_params(axis="x", colors="#374151")
    ax.set_xlabel("Physical frames (--frames)", fontsize=9.5, labelpad=4)
    ax.set_ylabel(ylabel, fontsize=9.5, labelpad=4)
    ax.set_title(title, fontsize=10.5, fontweight="bold", pad=22)
    ax.grid(axis="y", linestyle="--", linewidth=0.55, alpha=0.45, color="#9CA3AF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#6B7280")
    ax.spines["bottom"].set_color("#6B7280")

    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.00),
        ncol=3,
        frameon=False,
        fontsize=8.5,
        columnspacing=1.3,
        handletextpad=0.4,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_out = OUT_DIR / f"{stem}.pdf"
    png_out = OUT_DIR / f"{stem}.png"
    fig.savefig(pdf_out, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(png_out, dpi=240, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print(f"saved {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"saved {png_out}")

    if SLIDE_PLOTS.exists():
        dst = SLIDE_PLOTS / f"{stem}.pdf"
        shutil.copy2(pdf_out, dst)
        print(f"synced {dst}")


def main():
    rows = load_rows()
    frames = sorted({int(r["frames"]) for r in rows})
    plot_metric(
        rows,
        frames,
        metric="page_faults",
        ylabel="Page faults (mean & min–max)",
        title="Page Faults vs. Frames (10 seeds)",
        ylim=(0, 860),
        stem="paging_faults",
        hot_label_y=810,
    )
    plot_metric(
        rows,
        frames,
        metric="utilization",
        ylabel="CPU utilization (%)",
        title="CPU Utilization vs. Frames (10 seeds)",
        ylim=(0, 102),
        stem="paging_util",
        hot_label_y=28,
    )


if __name__ == "__main__":
    main()
