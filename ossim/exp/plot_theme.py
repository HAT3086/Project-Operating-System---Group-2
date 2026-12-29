"""Draw exp/theme.pdf and exp/theme.png from exp/theme.csv, and print the table.

Each point is the mean over the seeds. The bar goes from the lowest to the
highest seed. Needs matplotlib: sudo apt install python3-matplotlib
"""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXP = Path(__file__).resolve().parent
STYLE = {"min-cpu": ("#257de0", "o", -0.6), "lowest-prio": ("#f47230", "s", +0.6)}
PANELS = [("utilization", "CPU utilization (%)", (0, 105)),
          ("lost_cpu", "CPU ticks lost to victims", (0, None))]
INK, MUTED = "#191919", "#666666"


def load():
    runs = defaultdict(list)                    # (policy, interval) -> rows
    with open(EXP / "theme.csv", newline="") as f:
        for row in csv.DictReader(f):
            runs[row["policy"], int(row["interval"])].append(row)
    return runs


def draw(runs):
    plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": INK,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    intervals = sorted({k for _, k in runs})
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.7))
    for ax, (column, title, limits) in zip(axes, PANELS):
        for policy, (color, marker, shift) in STYLE.items():
            values = [[float(r[column]) for r in runs[policy, k]] for k in intervals]
            means = [mean(v) for v in values]
            bars = [[m - min(v) for m, v in zip(means, values)],
                    [max(v) - m for m, v in zip(means, values)]]
            # shifted a little sideways so that the bars do not hide each other
            ax.errorbar([k + shift for k in intervals], means, yerr=bars, color=color,
                        marker=marker, markersize=5, linewidth=2, elinewidth=1,
                        capsize=2, label=policy)
        ax.set_title(title, loc="left", fontsize=9.5)
        ax.set_xlabel("Detection interval (ticks between checks)")
        ax.set_xticks(intervals)
        ax.set_ylim(*limits)
        ax.grid(axis="y", color="#e6e6e6", linewidth=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#bbbbbb")
        ax.tick_params(length=0)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=2.5)
    for ext in ("pdf", "png"):
        fig.savefig(EXP / f"theme.{ext}", dpi=220)


def table(runs):
    print("policy       interval  util%  finished/1000 ticks  finished  aborted"
          "  lost_cpu  lost%  checks  unnoticed")
    for (policy, k), rows in sorted(runs.items(), key=lambda x: (x[0][0] != "min-cpu", x[0][1])):
        avg = lambda f: mean(f(r) for r in rows)
        num = lambda c: avg(lambda r: float(r[c]))
        print(f"{policy:12} {k:8d} {num('utilization'):6.1f} "
              f"{avg(lambda r: 1000 * int(r['finished']) / int(r['ticks'])):20.1f} "
              f"{num('finished'):9.2f} {num('aborted'):8.2f} {num('lost_cpu'):9.1f} "
              f"{avg(lambda r: 100 * int(r['lost_cpu']) / int(r['cpu_busy'])):6.1f} "
              f"{num('checks'):7.1f} "
              f"{mean(float(r['unnoticed']) for r in rows if r['unnoticed']):10.1f}")


if __name__ == "__main__":
    data = load()
    draw(data)
    table(data)
