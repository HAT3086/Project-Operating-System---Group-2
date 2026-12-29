# ossim

The COMP2040 Group 2 kernel simulator: processes, CPU scheduling, semaphores,
multi-instance deadlock detection and recovery (Theme 8), global demand paging,
and disk scheduling run together, one tick at a time. The project tasks are in
the handout on Canvas; this file documents how to build, run, reproduce
experiments, and open the offline Web UI inside `ossim/`.

## Build and run

```sh
make
make test      # 76 passed, 0 skipped, 0 failed (59 core + 17 Theme 8 checks)
./ossim --help
./ossim workloads/basic.txt --sched rr --quantum 4 --no-paging --gantt
```

`--trace` prints every change of state, `--gantt` the CPU timeline, and
`--csv out.csv` (`-` for stdout) the per-process metrics. Run `make clean`
before packaging `ossim/` for submission.

## Module map

| File | Responsibility |
|---|---|
| `src/kernel.c` | Tick loop, event delivery, zero-time ops, `kernel_abort()` |
| `src/sched.c` | `FCFS`, `RR`, `SJF`, `SRTF`, `PRIO`, and 3-level `MLFQ` |
| `src/sync.c` | Semaphores, Sec. 8.6.2 `deadlock_check()`, and Theme 8 `--recover` |
| `src/mem.c` | Global `FIFO`, `LRU`, and `Clock` page replacement |
| `src/disk.c` | `FCFS`, `SSTF`, `SCAN`, and `C-LOOK` disk scheduling |
| `src/metrics.c` | Summary lines (including `--recover` totals) and CSV export |
| `tests/run.sh` | Automated checks (59 core + 17 Theme 8 checks) |
| `workloads/` | Hand-computed and regression workloads |

Read `src/kernel.c` first for the tick loop. The workload file format is
documented in `include/workload.h`.

## Workload generator (checkpoint 2)

`gen/gen_workload.py` writes a random workload in the format of
`include/workload.h`. It needs only Python 3, with no other packages. The
same arguments and `--seed` always give the same file.

```sh
python3 gen/gen_workload.py --procs 5 --seed 1 > /tmp/gen.txt
./ossim /tmp/gen.txt --frames 8 --replace lru --disk scan
```

| Option | Meaning (default) |
|---|---|
| `--procs N` | number of processes (5) |
| `--seed S` | random seed, for repeatable output |
| `--arrive-max N`, `--prio-max N` | arrivals in 0..N (10), priorities in 1..N (5) |
| `--bursts N`, `--burst-min`, `--burst-max` | CPU bursts per process (3) and their length (2..8) |
| `--io-prob P`, `--io-min`, `--io-max` | chance of `io` after a burst (0.5) and its length (2..6) |
| `--pages N`, `--hot-pages N`, `--locality P` | pages per process (8); a reference goes to the hot set (2 pages) with probability P (0.8), else to any page |
| `--disk-prob P`, `--disk-pattern random\|local`, `--disk-spread N`, `--cylinders N` | chance of `disk` after a burst (0.3); any cylinder, or within +/- N (10) of one cylinder per process; disk size (200) |

`python3 gen/gen_workload.py --help` lists them all.

## Deadlock recovery (Theme 8)

Recovery is **off by default** so baseline runs match Checkpoint 2 byte for byte.
Enable it with `--recover min-cpu|lowest-prio` and a positive
`--deadlock-every N`:

```sh
./ossim workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu
./ossim workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio
```

- At each check tick, `deadlock_check()` logs `DEADLOCK`, picks a victim from
  the deadlocked set, logs
  `RECOVER t=<tick> victim=<pid> policy=<name> lost_cpu=<cpu_time>`, calls
  `kernel_abort()`, and repeats within the same tick until no deadlock remains.
- `min-cpu` chooses the smallest `cpu_time` (tie: larger `pid`).
- `lowest-prio` chooses the largest priority number (tie: smaller `cpu_time`,
  then larger `pid`).
- Runs with `--recover` add one summary line:
  `recoveries=<n> lost_cpu=<total> first_deadlock=<tick>`.

## Experiments (`exp/`)

The runners use only the Python 3 standard library. The plotting scripts need
`matplotlib`:

```sh
sudo apt install python3-matplotlib   # Ubuntu / Debian / WSL
# or: pip install matplotlib
```

Run `make` first, then from `ossim/`:

```sh
# Experiment 1: CPU schedulers vs. I/O intensity (600 runs -> exp/io_sched.csv)
python3 exp/exp_io.py
python3 exp/plot_io.py       # exp/plots/io_waiting.{pdf,png}, io_response.{pdf,png}

# Experiment 2: frames, thrashing & Belady (240 runs -> exp/paging.csv)
python3 exp/run_exp.py
python3 exp/plot_paging.py   # exp/plots/paging_faults.{pdf,png}, paging_util.{pdf,png}

# Experiment 3 (Theme 8): detection interval & victim policy (360 runs -> exp/theme.csv)
python3 exp/theme_exp.py
python3 exp/plot_theme.py    # exp/theme.{pdf,png} + summary table
```

`exp/gen_deadlock.py` generates the multi-process deadlock workloads used by
Experiment 3.

## Offline Web UI (`ui/`)

Open `ui/index.html` directly in a browser (no server and no build step). It
includes 7 recorded runs from `ui/samples.js`, covering deadlock with and
without recovery, a 12-process deadlock run, MLFQ, Clock paging, SCAN disk, and
`workloads/all_together.txt`.

To inspect a custom run in the page:

```sh
./ossim <workload> <options> --trace --gantt --csv - > run.txt
```

For priority-dependent runs, select `<workload>` alongside `run.txt` in the
file picker (since `ossim` does not print priorities). After modifying `ossim`,
rebuild and refresh the built-in samples with:

```sh
make && python3 ui/make_samples.py
```
