# Experiment 1: CPU Schedulers vs. I/O Intensity

Data: `ossim/exp/io_sched.csv` (600 complete runs, `finished=8/8` for every row).  
Scripts: `ossim/exp/exp_io.py` (runner), `ossim/exp/plot_io.py` (plotting).  
Plots: `ossim/exp/plots/io_waiting.{pdf,png}`, `ossim/exp/plots/io_response.{pdf,png}`.

## Question
How do the six CPU schedulers' average waiting and response times change as processes perform more I/O?

## Method
- Generator: `python3 gen/gen_workload.py --procs 8 --disk-prob 0 --io-prob p --seed s`
- I/O probability sweep: `p ∈ {0, 0.25, 0.5, 0.75, 1}`
- Seeds: `s = 1..20` (20 workloads per `p`; all 6 schedulers share the exact same workload for each `(p, s)`)
- Simulator flags: `--sched <policy> --quantum 4 --no-paging` for `fcfs`, `rr`, `sjf`, `srtf`, `prio`, `mlfq`
- Total runs: `5 × 20 × 6 = 600` (all complete, 0 incomplete)
- Aggregation: arithmetic mean over the 20 seeds per `(sched, p)`, with shaded min–max bands in the 2×3 faceted plots

## Results Summary (mean (min–max))

### Average Waiting Time (ticks)
| Scheduler | `p=0` | `p=0.25` | `p=0.5` | `p=0.75` | `p=1` |
|---|---:|---:|---:|---:|---:|
| FCFS | 48.04 (34.00–56.38) | 58.59 (38.50–81.12) | 65.87 (51.38–82.12) | 66.78 (48.38–86.25) | 74.36 (62.25–89.00) |
| RR (`q=4`) | 83.09 (58.62–98.38) | 81.12 (58.00–93.75) | 80.85 (62.00–96.50) | 76.43 (51.88–93.75) | 75.22 (65.50–91.12) |
| SJF | **45.32** (34.50–52.12) | **48.11** (33.88–63.12) | **53.12** (38.12–71.25) | 51.47 (36.25–76.62) | 50.71 (42.62–59.50) |
| SRTF | 56.53 (41.25–69.38) | 54.86 (40.00–69.50) | 54.42 (39.62–75.75) | 52.12 (37.38–75.00) | 49.94 (41.88–59.50) |
| PRIO | 56.81 (43.12–66.62) | 54.72 (38.00–68.25) | 54.41 (41.12–64.12) | **50.56** (43.38–63.38) | **49.69** (41.38–59.50) |
| MLFQ (`q=4`) | 84.14 (59.62–99.12) | 81.29 (58.75–94.38) | 80.27 (61.62–101.88) | 75.87 (54.12–93.12) | 74.04 (62.25–89.00) |

### Average Response Time (ticks)
| Scheduler | `p=0` | `p=0.25` | `p=0.5` | `p=0.75` | `p=1` |
|---|---:|---:|---:|---:|---:|
| FCFS | 48.04 (34.00–56.38) | 36.09 (21.25–50.62) | 28.41 (16.38–42.88) | 20.71 (7.12–31.38) | 13.96 (10.62–18.00) |
| RR (`q=4`) | 12.05 (11.38–12.62) | 11.43 (8.62–12.62) | 11.18 (8.88–12.62) | 10.25 (5.38–12.38) | 9.50 (7.50–11.88) |
| SJF | 45.32 (34.50–52.12) | 38.18 (22.00–50.62) | 32.99 (18.50–45.12) | 26.31 (11.38–44.12) | 21.62 (9.50–33.62) |
| SRTF | 23.02 (10.75–39.00) | 23.43 (6.00–36.00) | 22.19 (6.88–41.62) | 21.50 (9.62–36.00) | 20.65 (9.12–33.62) |
| PRIO | 38.80 (24.50–47.75) | 34.24 (17.88–48.12) | 35.96 (20.62–48.12) | 31.36 (11.00–44.75) | 28.65 (15.75–40.62) |
| MLFQ (`q=4`) | **9.92** (7.88–11.62) | **9.22** (6.38–11.62) | **9.30** (7.38–10.75) | **8.55** (4.88–10.62) | **8.24** (5.62–10.50) |

### CPU Utilization (%)
| Scheduler | `p=0` | `p=0.25` | `p=0.5` | `p=0.75` | `p=1` |
|---|---:|---:|---:|---:|---:|
| FCFS | 98.98 (94.83–100.00) | 98.95 (95.76–100.00) | 99.02 (95.14–100.00) | 99.27 (95.69–100.00) | 99.01 (94.83–100.00) |
| RR (`q=4`) | 98.98 (94.83–100.00) | 99.12 (93.39–100.00) | 99.12 (97.00–100.00) | 99.14 (95.69–100.00) | 99.01 (94.83–100.00) |
| SJF | 98.98 (94.83–100.00) | 98.51 (93.39–100.00) | 98.62 (95.14–100.00) | 97.85 (91.74–100.00) | 97.83 (92.44–100.00) |
| SRTF | 98.98 (94.83–100.00) | 99.00 (93.39–100.00) | 98.67 (95.14–100.00) | 97.39 (91.74–100.00) | 97.27 (92.44–100.00) |
| PRIO | 98.98 (94.83–100.00) | 98.84 (93.50–100.00) | 97.29 (91.67–100.00) | 96.72 (91.89–99.26) | 95.20 (89.31–100.00) |
| MLFQ (`q=4`) | 98.98 (94.83–100.00) | 99.20 (94.17–100.00) | 99.00 (95.35–100.00) | 99.00 (94.07–100.00) | 98.74 (94.62–100.00) |

## One-Sentence Finding (Slide 7)
As I/O probability rises from `0` to `1`, **MLFQ** consistently delivers the lowest response time (`9.92 → 8.24` ticks), while **FCFS** trades response time (`48.04 → 13.96`) for higher waiting time (`48.04 → 74.36`), converging toward **RR** (`75.22`) and **MLFQ** (`74.04`), whereas **SJF**, **SRTF**, and **PRIO** keep waiting time ~32–34% lower (`49.69–50.71`).

## Discussion Points (Report Section 4.1)
1. **Why FCFS response drops while waiting rises:** At `p=0`, processes have three consecutive CPU bursts with no blocking, so `ossim`'s kernel rule keeps a running process on the CPU until termination. Running one job to completion delays later arrivals (response = waiting = `48.04`) but minimizes total turnaround-style queue delay. As `p` rises to `1`, every `io` op forces the running job to yield and rejoin the tail of the ready queue — turning FCFS into an I/O-paced round-robin rotation. Response time collapses by 71% (`48.04 → 13.96`), while mean waiting time rises by 55% (`48.04 → 74.36`) and matches RR/MLFQ (`75.22`/`74.04`).
2. **Why SJF beats SRTF at low I/O (`p=0..0.5`):** Both `sjf` and `srtf` schedule using `proc_burst_remaining()` (current CPU burst only, not total remaining process CPU time). At `p=0`, a process runs its consecutive bursts on the CPU under non-preemptive SJF, finishing sooner and freeing the queue. Under SRTF, preempting on a single shorter burst leaves partial processes waiting across multiple bursts, inflating mean waiting time (`56.53` vs. `45.32` at `p=0`). At `p=1`, where every burst is separated by I/O anyway, SRTF (`49.94`), SJF (`50.71`), and PRIO (`49.69`) converge within ~1 tick.
3. **Why MLFQ and RR dominate response time:** Both preempt after at most `q=4` ticks, bounding how long new arrivals wait for their first CPU tick (`8.24–9.92` for MLFQ, `9.50–12.05` for RR) with tight min–max ranges. MLFQ edges out RR at every `p` because newly arriving processes enter level 0 above demoted CPU-bound jobs in levels 1–2.
4. **Why utilization dips slightly for PRIO/SRTF/SJF at `p=1`:** Time-sharing policies (`fcfs`, `rr`, `mlfq`) keep utilization near `98.7–99.3%` across all `p` by interleaving jobs so I/O overlaps smoothly with CPU work. Priority and burst-length policies (`prio`: `95.20%`, `srtf`: `97.27%`, `sjf`: `97.83%` at `p=1`) hold back low-priority or long-burst processes until the tail, where fewer runnable jobs remain to mask their final `io` operations.
