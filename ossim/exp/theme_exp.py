"""Theme experiment: how often to look for deadlocks, and whom to abort.

Runs every detection interval with both victim policies on the same 30 random
workloads (exp/gen_deadlock.py) and writes exp/theme.csv, one row per run.
exp/plot_theme.py draws the figure and prints the table from that file.

    make && python3 exp/theme_exp.py && python3 exp/plot_theme.py
"""
import subprocess
import sys

from run_exp import EXP, run_once, write_csv

SEEDS = list(range(1, 31))
POLICIES = ["min-cpu", "lowest-prio"]
INTERVALS = [1, 5, 10, 20, 40, 80]
GEN_ARGS = ["--procs", "12", "--resources", "6"]
FLAGS = ["--sched", "rr", "--quantum", 2, "--no-paging", "--max-ticks", 20000]


def make_workload(seed):
    path = EXP / "workloads" / f"deadlock_seed{seed}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(EXP / "gen_deadlock.py"), *GEN_ARGS, "--seed", str(seed)]
    path.write_text(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)
    return path


def main():
    rows = []
    for seed in SEEDS:
        workload = make_workload(seed)
        for policy in POLICIES:
            first_seen = None                   # with a check after every tick
            for interval in INTERVALS:
                r = run_once(workload, [*FLAGS, "--deadlock-every", interval,
                                        "--recover", policy])
                if r["finished"] + r["aborted"] != r["total"]:
                    print(f"warning: processes left over (seed={seed}, policy={policy}, "
                          f"interval={interval})", file=sys.stderr)
                if interval == 1:
                    first_seen = r.get("first_deadlock")
                # ossim checks at the ticks that are multiples of the interval,
                # from 1 to ticks-1.
                r["checks"] = (r["ticks"] - 1) // interval
                # Only the first deadlock can be compared between intervals:
                # after the first recovery the runs are no longer the same.
                if "first_deadlock" in r:
                    r["unnoticed"] = r["first_deadlock"] - first_seen
                rows.append({"seed": seed, "policy": policy, "interval": interval, **r})

    path = EXP / "theme.csv"
    write_csv(rows, path)
    print(f"wrote {len(rows)} rows to {path}")


if __name__ == "__main__":
    main()
