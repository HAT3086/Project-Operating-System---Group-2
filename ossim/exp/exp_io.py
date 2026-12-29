#!/usr/bin/env python3
"""Experiment 1: CPU schedulers vs. I/O intensity.

Generates 8-process workloads with disk I/O disabled across five I/O
probabilities (0, 0.25, 0.5, 0.75, 1) and 20 seeds (1..20), runs all six
CPU schedulers with --no-paging --quantum 4, and writes 600 summary rows
to ossim/exp/io_sched.csv.

Reuses run_once, make_workload, and write_csv from exp/run_exp.py when
available (e.g. after final-exp is merged), with identical stdlib
fallbacks so this script runs standalone on final-tests-io.
"""
import csv
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

EXP = Path(__file__).resolve().parent
OSSIM = EXP.parent / "ossim"
GENERATOR = EXP.parent / "gen" / "gen_workload.py"

IO_PROBS = [0, 0.25, 0.5, 0.75, 1]
IO_SEEDS = list(range(1, 21))
SCHEDULERS = ["fcfs", "rr", "sjf", "srtf", "prio", "mlfq"]
QUANTUM = 4
PROCS = 8

try:
    from run_exp import make_workload, run_once, write_csv
except ImportError:
    def run_once(workload, flags):
        """Run ossim once and return its summary metrics as a dictionary."""
        cmd = [str(OSSIM), str(workload), *map(str, flags)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(
                f"ossim failed (exit code {proc.returncode}): {' '.join(cmd)}\n{proc.stderr}"
            )
        _, found, text = proc.stdout.partition("\nsummary\n")
        if not found:
            raise RuntimeError(f"no summary in ossim output: {' '.join(cmd)}")
        result = {
            key: float(value) if "." in value else int(value)
            for key, value in re.findall(r"(\w+)=([\d.]+)", text)
        }
        finished, total = re.search(r"finished=(\d+)/(\d+)", text).groups()
        result["finished"] = int(finished)
        result["total"] = int(total)
        return result

    def make_workload(gen_args, seed, path):
        """Generate a workload with the given seed and save it to path."""
        cmd = [sys.executable, str(GENERATOR), *map(str, gen_args), "--seed", str(seed)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(
                f"generator failed (exit code {proc.returncode}): {' '.join(cmd)}\n{proc.stderr}"
            )
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(proc.stdout)

    def write_csv(rows, path):
        """Write a list of dictionaries to a CSV file with LF endings."""
        fields = list(dict.fromkeys(key for row in rows for key in row))
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def print_summary(rows):
    """Print mean (min-max) tables for waiting, response, and utilization."""
    for metric, label in (
        ("avg_waiting", "Mean avg_waiting (min-max) [ticks]"),
        ("avg_response", "Mean avg_response (min-max) [ticks]"),
        ("utilization", "Mean utilization (min-max) [%]"),
    ):
        print(f"\n=== {label} ===")
        header = f"{'sched':<6}" + "".join(f"{'p=' + str(p):>20}" for p in IO_PROBS)
        print(header)
        for sched in SCHEDULERS:
            cells = []
            for p in IO_PROBS:
                vals = [
                    float(r[metric])
                    for r in rows
                    if r["sched"] == sched and float(r["io_prob"]) == float(p)
                ]
                m = statistics.mean(vals)
                cells.append(f"{m:5.2f} ({min(vals):.2f}-{max(vals):.2f})")
            print(f"{sched:<6}" + "".join(f"{c:>20}" for c in cells))


def io_experiment():
    """Run the 600-run schedulers vs. I/O intensity grid."""
    rows = []
    incomplete = 0
    with tempfile.TemporaryDirectory(prefix="ossim_io_") as tmpdir:
        tmp = Path(tmpdir)
        for p in IO_PROBS:
            gen_args = ["--procs", PROCS, "--disk-prob", 0, "--io-prob", p]
            for seed in IO_SEEDS:
                workload = tmp / f"io_p{p}_seed{seed}.txt"
                make_workload(gen_args, seed, workload)
                for sched in SCHEDULERS:
                    result = run_once(
                        workload,
                        ["--sched", sched, "--quantum", QUANTUM, "--no-paging"],
                    )
                    row = {"seed": seed, "io_prob": p, "sched": sched, **result}
                    if row["finished"] != row["total"] or row["total"] != PROCS:
                        incomplete += 1
                        print(
                            f"warning: only {row['finished']}/{row['total']} finished "
                            f"(io_prob={p}, seed={seed}, sched={sched})",
                            file=sys.stderr,
                        )
                    rows.append(row)

    out_csv = EXP / "io_sched.csv"
    write_csv(rows, out_csv)
    print(f"wrote {len(rows)} rows to {out_csv} (incomplete={incomplete})")
    print_summary(rows)
    if incomplete:
        sys.exit(1)


if __name__ == "__main__":
    io_experiment()
