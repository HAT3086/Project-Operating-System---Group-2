# ossim

The starting code of the COMP2040 group project: a small simulator in which
processes, CPU scheduling, paging, a disk and semaphores run together, one
tick at a time. The tasks are in the project handout on Canvas. This file is
only about the code.

## Build and run

```
make
make test
./ossim --help
./ossim workloads/basic.txt --sched rr --quantum 4 --no-paging --gantt
```

`--trace` prints every change of state, `--gantt` the CPU timeline, and
`--csv out.csv` the numbers of each process.

## Where you work

| File | What to write |
|---|---|
| `src/sched.c` | SJF, SRTF, PRIO, MLFQ (FCFS and RR are given) |
| `src/sync.c` | `deadlock_check()` |
| `src/mem.c` | LRU and Clock (FIFO is given) |
| `src/disk.c` | SSTF, SCAN and C-LOOK (FCFS is given) |
| `tests/run.sh` | a check for every policy you write |
| `workloads/` | your own workloads |

Read `src/kernel.c` first, the tick loop is there. You normally do not change
the other files. The workload format is in `include/workload.h`.

`make test` prints SKIP for a policy that is not written yet, and PASS or
FAIL once it is.

## Workload generator (checkpoint 2)

`tools/gen_workload.py` writes a random workload in the format of
`include/workload.h`. It needs only Python 3, with no other packages. The
same arguments and `--seed` always give the same file.

```
python3 tools/gen_workload.py --procs 5 --seed 1 > /tmp/gen.txt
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

`python3 tools/gen_workload.py --help` lists them all.
