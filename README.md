# ossim: COMP2040 Group 2

Group project for **COMP2040 Operating Systems** (Fall 2026, VinUniversity). `ossim` is a tick-driven kernel simulator written in C99 (`-std=c99 -Wall -Wextra -Werror`, zero external C libraries). CPU scheduling, semaphores, multi-instance deadlock detection and recovery, global demand paging, and disk scheduling run together one tick at a time.

We built on top of the course starter code to implement the missing scheduling, memory, and disk policies, added a deterministic workload generator, extended the simulator with **Theme 8: Deadlock Recovery** (`--recover`), built an offline Web UI for trace visualization, and ran three reproducible multi-seed experiments.

## Team

| Member | Student ID | Contributions |
|---|---|---|
| Hoang Anh Tu | V202401388 | CP1 schedulers & deadlock detection implementation/tests; CP2 workload generator & README; Final Theme 8 hand checks & tests (17 checks), Experiment 1 (`ossim/exp/exp_io.py`, `ossim/exp/plot_io.py`, `ossim/exp/io_sched.csv`), Experiment 2 plots (`ossim/exp/plot_paging.py`), final presentation slides (`reporting/final_slides/Group02_Final_Slides.tex`, `reporting/final_slides/Group02_Final_Slides.pdf`) |
| Vu Hoang Giang | V202401411 | CP1 scheduler & deadlock-detection design; CP2 LRU/Clock paging, SSTF/SCAN/C-LOOK disk scheduling & tests; Final Theme 8 `--recover` (`min-cpu`, `lowest-prio`), Experiment 3 (`ossim/exp/gen_deadlock.py`, `ossim/exp/theme_exp.py`, `ossim/exp/plot_theme.py`, `ossim/exp/theme.csv`), offline Web UI (`ossim/ui/`) |
| Nguyen Quang Huy | V202401400 | CP1 & CP2 code review, report assembly & submission; Final experiment runner (`ossim/exp/run_exp.py`), Experiment 2 (`ossim/exp/paging.csv`), Belady analysis, final report assembly |

## Status

| Milestone | Scope | Status |
|---|---|---|
| Checkpoint 1 (Week 8) | SJF, SRTF, PRIO, 3-level MLFQ; multi-instance deadlock detection (Sec. 8.6.2); hand-computed tests | Done (`make test`: **45 passed, 4 skipped, 0 failed**) |
| Checkpoint 2 (Week 12) | LRU and Clock paging; SSTF, SCAN, and C-LOOK disk scheduling; deterministic workload generator in `ossim/gen/`; Theme 8 selection | Done (`make test`: **59 passed, 0 skipped, 0 failed**) |
| Final (Week 15) | Theme 8 Deadlock Recovery (`--recover`), 17 Theme 8 tests, 3 multi-seed experiments & plots, offline Web UI, final presentation slides | Code, Theme 8, tests (**76 passed, 0 skipped, 0 failed**), experiments, Web UI, and slides done; final report (8–10 pages) in progress |

## Build and test

Requires `gcc` or `clang` and `make` on Linux, macOS, or WSL (no external C libraries). The build enforces `-std=c99 -Wall -Wextra -Werror`.

```sh
cd ossim
make
make test      # 76 passed, 0 skipped, 0 failed (59 core + 17 Theme 8 checks)
make clean     # run before packaging a submission
```

## Running `ossim`

```sh
cd ossim

# Core CPU scheduling
./ossim workloads/basic.txt --sched rr --quantum 4 --no-paging --gantt
./ossim workloads/cp1_hand.txt --sched mlfq --quantum 2 --no-paging --gantt

# Theme 8: Deadlock recovery (both victim policies)
./ossim workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu
./ossim workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio

# All subsystems together (MLFQ + LRU paging + SSTF disk + semaphore + deadlock recovery)
./ossim workloads/all_together.txt --sched mlfq --quantum 2 --frames 5 --replace lru --disk sstf --seek-speed 40 --head 53 --deadlock-every 8 --recover min-cpu --gantt
```

### Key options (`./ossim --help` lists all flags)

- **CPU:** `--sched fcfs|rr|sjf|srtf|prio|mlfq`, `--quantum N` (default `4`).
- **Paging:** `--frames N` (default `64`), `--replace fifo|lru|clock`, `--no-paging`.
- **Disk:** `--disk fcfs|sstf|scan|clook`, `--cylinders N` (default `200`), `--head N` (default `0`), `--direction up|down` (default `up`).
- **Deadlocks & Theme 8:** `--deadlock-every N` (default `0`, off), `--recover min-cpu|lowest-prio` (default off; requires `--deadlock-every N` with `N > 0`).
- **Output:** `--trace` (every state change), `--gantt` (compressed CPU timeline), `--csv PATH` (per-process metrics; `-` writes to stdout).
- **Workload format:** documented in `ossim/include/workload.h`.

### Theme 8: Deadlock Recovery (`--recover`)

Recovery is **opt-in**: omitting `--recover` leaves simulator behavior identical to Checkpoint 2. When enabled alongside `--deadlock-every N`, every `N` ticks `deadlock_check()` detects any deadlock cycle, picks a victim from the deadlocked set, prints `RECOVER t=<tick> victim=<pid> policy=<name> lost_cpu=<cpu_time>`, calls `kernel_abort()` to terminate it and release all its resources, and repeats detection within the same tick until no deadlock remains.

| Policy | Primary criterion | Tie-breaker |
|---|---|---|
| `min-cpu` | Smallest `cpu_time` used so far (least lost work) | Larger `pid` |
| `lowest-prio` | Largest priority number (lowest priority) | Smaller `cpu_time`, then larger `pid` |

Because termination permanently removes the victim, the same process can never be chosen twice. Runs with `--recover` append one summary line:

```text
recoveries=<count> lost_cpu=<total_cpu_ticks_lost> first_deadlock=<tick>
```

## Workload generator (`ossim/gen/`)

- `ossim/gen/gen_workload.py`: deterministic Python 3 (stdlib only) generator producing workloads in `ossim/include/workload.h` format. The same flags and `--seed` always produce byte-identical output, with knobs for hot-set page locality (`--pages`, `--hot-pages`, `--locality`) and disk access patterns (`--disk-prob`, `--disk-pattern random|local`, `--disk-spread`).
- `ossim/exp/gen_deadlock.py`: deterministic Python 3 generator used by Experiment 3 to create multi-process, multi-round deadlock contention workloads.

See `ossim/README.md` or run `python3 gen/gen_workload.py --help` from `ossim/` for all flags.

## Reproducing the three experiments (`ossim/exp/`)

Plotting scripts require Python 3 and `matplotlib` (all simulation runners use the Python 3 standard library only):

```sh
sudo apt install python3-matplotlib   # Ubuntu / Debian / WSL
# or: pip install matplotlib
```

Run `make` in `ossim/` first, then execute from `ossim/`:

| Experiment | Question | Commands | Outputs |
|---|---|---|---|
| **Exp. 1:** Schedulers vs. I/O | How do the six CPU schedulers' waiting and response times change as I/O intensity increases (`p = 0..1`, 20 seeds, 600 runs)? | `python3 exp/exp_io.py && python3 exp/plot_io.py` | `ossim/exp/io_sched.csv`, `ossim/exp/plots/io_waiting.pdf`, `ossim/exp/plots/io_response.pdf` (plus `.png`) |
| **Exp. 2:** Frames, Thrashing & Belady | Where does thrashing begin as physical frames shrink across FIFO, LRU, and Clock (10 seeds, 240 runs), and which policies show Belady's anomaly? | `python3 exp/run_exp.py && python3 exp/plot_paging.py` | `ossim/exp/paging.csv`, `ossim/exp/plots/paging_faults.pdf`, `ossim/exp/plots/paging_util.pdf` (plus `.png`) |
| **Exp. 3 (Theme 8):** Detection Interval | What does a longer deadlock detection interval cost (`k = 1..80`, 30 seeds, 360 runs), and which victim policy loses less CPU work? | `python3 exp/theme_exp.py && python3 exp/plot_theme.py` | `ossim/exp/theme.csv`, `ossim/exp/theme.pdf`, `ossim/exp/theme.png` |

## Offline Web UI (`ossim/ui/`)

Open `ossim/ui/index.html` directly in any modern browser — no server, no build step, and no simulator modifications required.

- Displays a tick-by-tick process state timeline, resource-allocation graph (highlighting deadlock cycles in red), highlighted `DEADLOCK`/`RECOVER` trace output, page frames over time, disk head path, and per-process/summary metrics.
- Includes **7 built-in recorded runs** in `ossim/ui/samples.js` (refreshable after rebuilding `ossim` with `python3 ui/make_samples.py` from `ossim/`).
- Load any custom run by generating output with:
  ```sh
  ./ossim <workload> <options> --trace --gantt --csv - > run.txt
  ```
  For priority-dependent runs, select `<workload>` alongside `run.txt` in the page's file picker because `ossim` does not print process priorities in its trace output.

## Repository layout

| Path | Contents |
|---|---|
| `ossim/` | Simulator package (`src/`, `include/`, `tests/`, `workloads/`, `Makefile`, `README.md`), submitted after `make clean` |
| `ossim/gen/` | Deterministic workload generator (`gen_workload.py`) |
| `ossim/exp/` | Experiment runner (`run_exp.py`), scripts (`exp_io.py`, `theme_exp.py`, `gen_deadlock.py`), plotters (`plot_io.py`, `plot_paging.py`, `plot_theme.py`), committed CSVs and plots |
| `ossim/ui/` | Offline browser trace viewer (`index.html`, `run.js`, `samples.js`, `make_samples.py`) |
| `reporting/cp1_report/` | Checkpoint 1 report (`Group02_CP1.pdf` and LaTeX source) |
| `reporting/cp1_evidence/` | Captured CP1 build/test logs (regenerable via `reporting/capture_cp1.sh`) |
| `reporting/cp2_report/` | Checkpoint 2 report (`Group02_CP2.pdf` and LaTeX source) |
| `reporting/final_slides/` | Final 13-slide presentation (`Group02_Final_Slides.pdf`, `.tex`, `SPEAKER_NOTES_AND_QA.md`, `README_OVERLEAF.md`, `assets/`, `plots/`) |
| `reporting/final_theme_hand_traces.md` | Hand-computed Theme 8 recovery traces (`deadlock.txt`, `recover_prio.txt`, textbook Sec. 8.6.2) |
| `reporting/final_exp1_io_summary.md` | Experiment 1 summary notes and numeric table |
| `CP1_HANDOFF.md` | Checkpoint 1 handoff notes |

## Reports and presentation deliverables

- **Checkpoint 1 report:** `reporting/cp1_report/Group02_CP1.pdf` (logs in `reporting/cp1_evidence/`, regenerated with `sh reporting/capture_cp1.sh` from repo root).
- **Checkpoint 2 report:** `reporting/cp2_report/Group02_CP2.pdf`.
- **Final presentation slides (13 pages, PDF):** `reporting/final_slides/Group02_Final_Slides.pdf` (LaTeX source in `reporting/final_slides/Group02_Final_Slides.tex`, speaker timing and Q&A bank in `reporting/final_slides/SPEAKER_NOTES_AND_QA.md`, Overleaf build notes in `reporting/final_slides/README_OVERLEAF.md`).
- **Final report (8–10 pages):** in progress.

## Working rules

- Work on a dedicated branch and merge into `main` through a reviewed pull request (or clean fast-forward once verified).
- Every member commits their own work. For pair work, the committer adds `Co-authored-by: Name <email>` to the commit message.
- Keep hand-computed values and simulator measurements clearly labelled, and derive all reported figures and tables from committed CSVs.

## License

MIT. See `LICENSE`.
