import csv
import re
import subprocess
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
OSSIM = EXP.parent / "ossim"
GENERATOR = EXP.parent / "gen" / "gen_workload.py"

# Paging experiment: every policy and frame count runs on the same workloads.
# 4 processes x 16 pages = 64 pages, so 64 frames hold everything. Long bursts
# give enough references to compare policies. I/O and disk operations are off,
# so the disk serves page faults only.
PAGING_GEN_ARGS = ["--procs", 4, "--pages", 16, "--hot-pages", 4,
                   "--locality", 0.8, "--bursts", 4,
                   "--burst-min", 40, "--burst-max", 80,
                   "--io-prob", 0, "--disk-prob", 0]
PAGING_SEEDS = list(range(1, 11))
PAGING_POLICIES = ["fifo", "lru", "clock"]
PAGING_FRAMES = [4, 8, 12, 16, 24, 32, 48, 64]


def run_once(workload, flags):
    """Run ossim once and return its summary metrics as a dictionary.

    flags is a list of strings or numbers, e.g. ["--sched", "rr", "--quantum", 4].
    The run is incomplete if result["finished"] < result["total"]. If no
    process finished, ossim prints no averages, so the avg_turnaround,
    avg_waiting and avg_response keys are missing.
    """
    cmd = [str(OSSIM), str(workload), *map(str, flags)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"ossim failed (exit code {proc.returncode}): {' '.join(cmd)}\n{proc.stderr}"
        )

    # Match the whole line, as a workload's name could contain "summary".
    _, found, text = proc.stdout.partition("\nsummary\n")
    if not found:
        raise RuntimeError(f"no summary in ossim output: {' '.join(cmd)}")

    result = {
        key: float(value) if "." in value else int(value)
        for key, value in re.findall(r"(\w+)=([\d.]+)", text)
    }

    # The pattern above reads only the 1 of "finished=1/2"; get both numbers.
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
    """Write a list of dictionaries to a CSV file, one line per dictionary."""
    # Use the keys of every row, as a run where nothing finished has no averages.
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def paging_experiment():
    """Compare page replacement policies and write the results to exp/paging.csv."""
    rows = []
    for seed in PAGING_SEEDS:
        workload = EXP / "workloads" / f"paging_seed{seed}.txt"
        make_workload(PAGING_GEN_ARGS, seed, workload)
        for policy in PAGING_POLICIES:
            for frames in PAGING_FRAMES:
                result = run_once(workload, ["--replace", policy, "--frames", frames])
                row = {"seed": seed, "replace": policy, "frames": frames, **result}
                if row["finished"] != row["total"]:
                    print(
                        f"warning: only {row['finished']}/{row['total']} processes finished "
                        f"(seed={seed}, replace={policy}, frames={frames})",
                        file=sys.stderr,
                    )
                rows.append(row)

    path = EXP / "paging.csv"
    write_csv(rows, path)
    print(f"wrote {len(rows)} rows to {path}")


if __name__ == "__main__":
    paging_experiment()