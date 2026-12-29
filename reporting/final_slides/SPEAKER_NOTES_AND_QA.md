# Speaker Notes, Timing & Q&A Prep — Group 02 (`ossim`)

Target total talk time: **11:20** (40-second safety margin inside the **12:00** hard limit).
Speaker totals: **Giang 4:20**, **Tu 3:45**, **Huy 3:15** (plan cap: 4.5 / 4.0 / 3.5 min).
Followed by **3:00 Q&A** + **1:00 transition** = **16:00** total slot (Dec 30, 2026, 15:00–17:00).

## Slide-by-Slide Timing & Speaking Cues

| Slide | Title | Covers | Speaker | Duration | Cumulative | Key Points to Hit |
|---:|---|---|---|---:|---:|---|
| 1 | Cover | Objectives | Tu | 0:15 | 0:15 | Introduce Group 02, `ossim`, and Theme 8 (Deadlock Recovery). |
| 2 | Project Objectives & Simulator Scope | Objectives | Tu | 0:40 | 0:55 | Tick-driven C99 kernel (`-Wall -Wextra -Werror`, no external libs); 6 modules across core + Theme 8 + 3 experiments. |
| 3 | How the Kernel Works: Tick Loop & Events | Implementation | Huy | 0:55 | 1:50 | Walk 1→8 quickly; emphasize event min-heap, zero-time ops in `kernel_advance()`, and 1-tick page-fault overhead / `W_PAGE` waiter queue. |
| 4 | CPU Schedulers & Our MLFQ Choices | Implementation | Tu | 0:55 | 2:45 | Point at `q_pop_min()` FIFO tie-breaking and current-burst `SJF`/`SRTF`; highlight 3 MLFQ rules (boundary demotion, preserved quantum, 20-tick idle boost). |
| 5 | Page Replacement & Disk Scheduling | Implementation | Huy, Giang | 0:55 | 3:40 | Huy (0:25): global replacement, loading frames skipped, Clock bit set on load & hit. Giang (0:30): `nearest_in_dir()`, SCAN `via[0]` edge trip, C-LOOK jump, non-preemptive busy disk. |
| 6 | Validation & Experimental Methodology | Methodology | Tu | 0:55 | 4:35 | **76/76 checks pass** (59 core + 17 Theme 8) plus Giang's 1,152 no-change & 3,200 random recovery runs (0 errors); deterministic `--seed` generator (`100/100` complete); committed CSVs feed slides & report. |
| 7 | Theme 8: Deadlock Recovery (`--recover`) | Additional theme | Giang | 1:25 | 6:00 | Opt-in CLI flag (0 changes when off); `DEADLOCK` → pick victim → `RECOVER` → `kernel_abort()` → re-check; `kernel.c` timing fix (`executing=true`); all 6 hand runs verified (17 checks PASS); note Sec. 8.6.2 sequential acquire modeling. |
| 8 | Experiment 1: CPU Schedulers vs. I/O Intensity | Results | Tu | 1:00 | 7:00 | 600 runs (`io_sched.csv`). Point to `FCFS` panel reversing on both plots; `MLFQ` lowest response (`9.9 → 8.2`); `SJF/SRTF/PRIO` ~33% lower waiting at `p=1`. |
| 9 | Experiment 2: Frames, Thrashing & Belady's Anomaly | Results | Huy | 0:55 | 7:55 | 240 runs (`paging.csv`, long bursts `40–80`). CPU use collapses towards the **16-page hot set** (`LRU` `76.6%` at 32 frames → `41.0%` at 16 → `16.0%` at 4); at 24f `LRU` (`158.6`) & `Clock` (`170.1`) cut faults 23–28% vs. `FIFO` (`220.1`); Belady string `FIFO 9 → 10`, `LRU 10 → 8`, `Clock 9 → 10` (+1 fault anomaly). |
| 10 | Experiment 3 (Theme): Detection Interval & Victim Policy | Results | Giang | 0:55 | 8:50 | 360 runs (`theme.csv`, 12 procs / 6 resources / 30 seeds). Interval trades checks (`413 → 7.6`) for idle CPU (`99.1% → 64.1%`; `k=10` cuts checks 10× for ~3 pts); victim policy drives `lost_cpu` (`112–115` [~28%] vs. `152–164` [~36%]); explain why `avg_waiting` is omitted. |
| 11 | Live Demo: Deadlock Recovery in Action | Results | Giang | 1:25 | 10:15 | Open offline Web UI (`ossim/ui/index.html`, 0 diffs across 1,296 runs / 5.2M tick states) showing `deadlock.txt` recovered + RAG red cycle; Slide 11 already includes the real Web UI tick-15 screenshot and verified terminal policy contrast as backup. |
| 12 | Conclusions & Known Limitations | Conclusions | Huy | 0:55 | 11:10 | Summarize 4 concise takeaways (core verified 76/76, Theme 8 clean, 3 experiments, offline UI) and 4 honest limitations (global paging, multi-instance FIFO hang, named resources / no aging, termination-only recovery). |
| 13 | THANK YOU! | Q&A | All | 0:10 | 11:20 | Leave Slide 13 on screen for the 3-minute Q&A; hand off cleanly. |

## Rehearsal Tips
- Run **two timed rehearsals** (Tue 19:30–21:30); pause only at major handoffs (`Tu → Huy → Giang → Tu → Giang → Tu → Huy → Giang → Huy`).
- Each member should practice answering **one question on a part they did not write**.
- On Slide 8 (small-multiples plots), use the `p=0 → p=1` numbers printed at the top-right of each panel instead of reading legend items.

## Cross-Member Q&A Prep Bank (10 Likely Questions)

1. **Why does FCFS response time drop by 71% while waiting time rises by 55% as `p` goes from `0` to `1`?**
   At `p=0`, consecutive CPU bursts stay on the CPU, so FCFS runs each job to completion (long wait for first tick, low total queue wait). At `p=1`, every `io` op forces the running process to yield and rejoin the tail, turning FCFS into an I/O-paced round-robin rotation.
2. **Why does non-preemptive SJF beat preemptive SRTF at low I/O (`p=0`–`0.5`)?**
   In `ossim`, both use `proc_burst_remaining()`—the *current* CPU burst, not total remaining job CPU time. Under SRTF, preempting on a shorter single burst leaves half-finished processes queued across multiple bursts; under SJF at `p=0`, a process finishes its consecutive bursts and leaves sooner. At `p=1`, every burst is separated by I/O anyway, so SJF (`50.71`) and SRTF (`49.94`) converge.
3. **Why does MLFQ edge out RR on response time at every `p`?**
   Both preempt within `q=4` ticks, bounding first-run delay, but MLFQ gives newly arriving jobs level `L0` priority over demoted CPU-bound jobs in `L1`/`L2`.
4. **Why do you reset blocked processes during the MLFQ boost, and why boost when the CPU is idle?**
   If blocked jobs kept a demoted level while ready jobs jumped to `L0`, an I/O-bound job waking right after a boost would be starved below CPU-bound peers. Boosting at `t=20, 40, ...` regardless of idle state keeps the boost schedule strictly periodic and deterministic.
5. **What happens if a page fault occurs while every physical frame is currently loading a page?**
   No policy is allowed to evict a frame with `loading=true`. The faulting process spends 1 kernel tick (`-1` on Gantt), enters `frame_waiters` with state `W_PAGE`, and retries in `wake_frame_waiters()` once a page-in completes or a process terminates.
6. **Why does Clock set `referenced=1` when loading a new page, not just on a hit?**
   So every newly loaded page receives one second chance before eviction. If all bits are 1, one sweep clears them all and Clock degrades to FIFO order—evicting the frame under `clock_hand`.
7. **How does `SCAN` account for hitting the disk edge (`0` or `199`), and how does `C-LOOK` differ?**
   `SCAN` stores the edge cylinder in `via[0]`, so `disk_kick()` counts the trip to the edge before reversing direction. `C-LOOK` leaves `via[]` empty, skips empty tail cylinders, and jumps directly to the lowest (moving up) or highest (moving down) pending request—still counting the jump distance in total head movement.
8. **How does `ossim`'s Sec. 8.6.2 workload differ from Silberschatz's textbook snapshot?**
   The textbook gives `P1` a simultaneous vector `Request1 = (2, 0, 2)`. Because `ossim` requests one resource type per `acquire`, `P1` executes `acquire A 2` then `acquire C 2`. The workload also staggers arrivals so `P3` waits on `A` before `P1` and `P2` waits on `C` before `P4`, avoiding artificial FIFO head-of-line blocking in `res_release()`.
9. **How do you prevent Theme 8 recovery from aborting the same victim repeatedly, and why can't you report `avg_waiting` in Experiment 3?**
   With permanent termination (`kernel_abort()`), a victim leaves the system forever, so the anti-repeat guard holds by construction (only optional rollback would need a rollback counter). `ossim` averages `avg_waiting`, `avg_turnaround`, and `avg_response` strictly over *finished* processes—aborted victims drop out, which biases those averages, so Experiment 3 uses utilization, throughput, and `lost_cpu`.
10. **Why is LRU immune to Belady's anomaly while FIFO isn't?**
    LRU is a stack algorithm: the set of pages resident with `k` frames is always a subset of the set resident with `k+1` frames (inclusion property), so adding frames can never increase faults. FIFO lacks this property—on `1,2,3,4,1,2,5,1,2,3,4,5`, faults jump from `9` (3 frames) to `10` (4 frames).
11. **Why can a multi-instance workload hang without `deadlock_check()` reporting a deadlock?**
    `ossim` serves each resource's waiter queue in strict FIFO order, so a smaller request waiting behind a larger blocked request cannot overtake it even when free instances would satisfy it. Textbook Sec. 8.6.2 assumes any request with `Request <= Work` can run, so it sees the state as safe. This occurred in 285 of 1,600 random multi-instance runs, whereas all 1,600 single-instance runs (and Experiment 3) completed cleanly.
