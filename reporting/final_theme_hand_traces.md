# Theme 8 (Deadlock Recovery) — Hand Traces

Prepared for Final Report Section 3 (Validation) and Appendix. All 6 recovery runs were hand-traced first and then verified to match `ossim` at commit `088123f` (merged `--recover`).

## Summary of Expected Results

| Check | Workload & Flags | `DEADLOCK` line | `RECOVER` line | `finished` / `aborted` | `recoveries` / `lost_cpu` | `ticks` |
|---|---|---|---|---|---|---|
| 1a | `workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu` | `DEADLOCK t=15 pids: 1 2` | `RECOVER t=15 victim=2 policy=min-cpu lost_cpu=4` | `2/3` / `1` | `1` / `4` | `18` |
| 1b | `workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio` | `DEADLOCK t=15 pids: 1 2` | `RECOVER t=15 victim=2 policy=lowest-prio lost_cpu=4` | `2/3` / `1` | `1` / `4` | `18` |
| 2a | `workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu` | `DEADLOCK t=15 pids: 1 2` | `RECOVER t=15 victim=2 policy=min-cpu lost_cpu=4` | `2/3` / `1` | `1` / `4` | `18` |
| 2b | `workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio` | `DEADLOCK t=15 pids: 1 2` | `RECOVER t=15 victim=1 policy=lowest-prio lost_cpu=5` | `2/3` / `1` | `1` / `5` | `18` |
| 3a | `workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover min-cpu` | `DEADLOCK t=10 pids: 2 3 4 5` | `RECOVER t=10 victim=5 policy=min-cpu lost_cpu=1` | `4/5` / `1` | `1` / `1` | `21` |
| 3b | `workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover lowest-prio` | `DEADLOCK t=10 pids: 2 3 4 5` | `RECOVER t=10 victim=3 policy=lowest-prio lost_cpu=3` | `4/5` / `1` | `1` / `3` | `21` |

Victim-selection rules (from the final plan):
- `min-cpu`: smallest `cpu_time` used so far (loses least CPU work).
- `lowest-prio`: largest `priority` number (smaller number = higher priority).
- Tie-breaking: smaller `cpu_time`, then larger `pid`.
- Guard against choosing the same victim twice: termination (`kernel_abort()`) removes the victim permanently, so no process can be chosen more than once.

---

## Check 1: `workloads/deadlock.txt` (required)

Command base:
`./ossim workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging`

### Pre-deadlock timeline (ticks 0–15, RR q=2)
| Ticks | Running | Event / State change |
|---|---|---|
| 0 | P1 (A) | P1, P3 arrive at `t=0`; P1 runs `[0-1]` (`cpu 2`), acquires `R1` at end of `t=1` |
| 1 | P1 (A) | P2 (B) arrives at `t=1` |
| 2–3 | P3 (C) | P1 preempted at `t=2`; P3 runs `[2-3]` (`remaining=4`) |
| 4–5 | P2 (B) | P3 preempted at `t=4`; P2 runs `cpu 1`, acquires `R2` at end of `t=4`, runs 1 tick of `cpu 3` (`remaining=2`) |
| 6–7 | P1 (A) | P2 preempted at `t=6`; P1 runs 2 ticks of `cpu 3` (`remaining=1`) |
| 8–9 | P3 (C) | P1 preempted at `t=8`; P3 runs `[8-9]` (`remaining=2`) |
| 10–11 | P2 (B) | P3 preempted at `t=10`; P2 finishes `cpu 3` at end of `t=11`, blocks on `acquire R1` (`WAITING`) |
| 12 | P1 (A) | P1 finishes `cpu 3` at end of `t=12`, blocks on `acquire R2` (`WAITING`) |
| 13–14 | P3 (C) | P3 finishes `cpu 6` at end of `t=14` → `TERMINATED`, `finish=15` |
| 15 | idle | `deadlock_check()` runs at end of `t=15` → **`DEADLOCK t=15 pids: 1 2`** |

State at `t=15`:
- `P1 (A)`: `cpu_time=5`, `wait_time=8`, `first_run=0`, `prio=5` (default), holds `R1`, waits on `R2`
- `P2 (B)`: `cpu_time=4`, `wait_time=7`, `first_run=4`, `prio=5` (default), holds `R2`, waits on `R1`
- `P3 (C)`: `TERMINATED`, `cpu_time=6`, `wait_time=9`, `first_run=2`, `finish=15`, `turnaround=15`, `response=2`

### Recovery under both policies
- **`min-cpu`:** `B` has `cpu_time=4 < 5` → `RECOVER t=15 victim=2 policy=min-cpu lost_cpu=4`.
- **`lowest-prio`:** tied at `prio=5`; tie-breaker picks smaller `cpu_time` (`B`: `4 < 5`) → `RECOVER t=15 victim=2 policy=lowest-prio lost_cpu=4`.
- `kernel_abort(B)` releases `R2`, granting `R2` to `A` and moving `A` to `READY` (`cpu 2`).
- Re-running detection finds no remaining deadlock.
- Ticks 16–17: `A` runs `cpu 2`, releases `R2` and `R1`, terminates with `finish=18`.
- Final summary: `ticks=18 finished=2/3 aborted=1`, `recoveries=1 lost_cpu=4`.
- Averages over finished `{A, C}`:
  - `avg_turnaround = (18 + 15) / 2 = 16.50`
  - `avg_waiting    = (8 + 9) / 2   = 8.50`
  - `avg_response   = (0 + 2) / 2   = 1.00`

*(Note: because `A` and `B` share the default priority `5`, both policies choose `B`. Check 2 differentiates them.)*

---

## Check 2: `workloads/recover_prio.txt` (required)

Command base:
`./ossim workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging`

Identical to `workloads/deadlock.txt` except `A` has `prio=9` (lower priority) and `B` has `prio=1` (higher priority). Because RR ignores priority, the pre-deadlock trace through `t=15` is identical to Check 1 (`DEADLOCK t=15 pids: 1 2`; `A`: `cpu=5, prio=9`; `B`: `cpu=4, prio=1`).

- **`--recover min-cpu`:**
  - Picks `B` (`cpu_time=4 < 5`) → `RECOVER t=15 victim=2 policy=min-cpu lost_cpu=4`.
  - `A` runs ticks 16–17, finishes at `t=18`.
  - Summary: `ticks=18 finished=2/3 aborted=1`, `recoveries=1 lost_cpu=4`, `avg_turnaround=16.50`, `avg_waiting=8.50`, `avg_response=1.00`.
- **`--recover lowest-prio`:**
  - Picks `A` (`prio=9 > 1`) → `RECOVER t=15 victim=1 policy=lowest-prio lost_cpu=5`.
  - `kernel_abort(A)` releases `R1`, granting `R1` to `B` (`READY`, `cpu 2`).
  - `B` runs ticks 16–17, releases `R1` and `R2`, terminates with `finish=18` (`turnaround=18-1=17`, `wait_time=7`, `response=4-1=3`).
  - Summary: `ticks=18 finished=2/3 aborted=1`, `recoveries=1 lost_cpu=5`.
  - Averages over finished `{B, C}`:
    - `avg_turnaround = (17 + 15) / 2 = 16.00`
    - `avg_waiting    = (7 + 9) / 2   = 8.00`
    - `avg_response   = (3 + 2) / 2   = 2.50`

---

## Check 3: `workloads/recover_textbook.txt` (Silberschatz Sec. 8.6.2)

Command base:
`./ossim workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100`

### Differences from the textbook snapshot (modeling notes)
1. **Sequential single-resource acquires:** The textbook snapshot gives `P1` a simultaneous request vector `Request1 = (2, 0, 2)`. In `ossim`, each `acquire` operation requests one resource type at a time, so `P1` executes `acquire A 2` followed immediately by `acquire C 2`. At `t=10`, `P1` is blocked on `A 2` (`Request1 = (2, 0, 0)`), and issues `acquire C 2` immediately upon waking.
2. **Waiter queue ordering (`res_release()` FIFO):** `ossim` grants released instances strictly in FIFO waiter order without overtaking. The workload times `P3` to block on `A` before `P1` (`A.waiters = [P3(1), P1(2)]`) and `P2` to block on `C` before `P4` (`C.waiters = [P2(1), P4(2)]`), avoiding artificial head-of-line blocking when resources are released.

### Initial allocation at `t=0` and pre-deadlock timeline (FCFS)
Totals: `A=7, B=2, C=6`. At `t=0` arrival order `P0..P4` (PIDs `1..5`):
- `P0 (pid 1)`: holds `B 1`, starts `io 20` (done at `t=20`).
- `P1 (pid 2)`: holds `A 2`, starts `io 5` (done at `t=5`).
- `P2 (pid 3)`: holds `A 3, C 3`, `READY` (`cpu 3`).
- `P3 (pid 4)`: holds `A 2, B 1, C 1`, `READY` (`cpu 2`).
- `P4 (pid 5)`: holds `C 2`, starts `io 6` (done at `t=6`).
- Remaining `Available = (0, 0, 0)`. Ready queue: `[P2, P3]`.

| Ticks | Running | Event / State change |
|---|---|---|
| 0–2 | P2 | Runs `cpu 3`; at end of `t=2` blocks on `acquire C 1` (`C.waiters = [P2(1)]`) |
| 3–4 | P3 | Runs `cpu 2`; at end of `t=4` blocks on `acquire A 1` (`A.waiters = [P3(1)]`) |
| 5 | P1 | `EV_IO_DONE` at `t=5`; runs tick 1 of `cpu 4`. End of `t=5` check: `P0 -> P1 -> P3 -> P2 -> P4` all reduce → **no deadlock** |
| 6 | P1 | `EV_IO_DONE` for `P4` at `t=6`; `P4` queued behind `P1` |
| 6–8 | P1 | Finishes `cpu 4` at end of `t=8`; blocks on `acquire A 2` (`A.waiters = [P3(1), P1(2)]`) |
| 9 | P4 | Runs `cpu 1`; at end of `t=9` blocks on `acquire C 2` (`C.waiters = [P2(1), P4(2)]`) |
| 10 | idle | `deadlock_check()` runs at end of `t=10`: `P0` reduces (`Work=(0,1,0)`); `{P1, P2, P3, P4}` cannot fit → **`DEADLOCK t=10 pids: 2 3 4 5`** |

State at `t=10`:
| Process | PID | Allocation `(A,B,C)` | Request `(A,B,C)` | `cpu_time` | `priority` |
|---|---|---|---|---|---|
| P0 | 1 | `(0,1,0)` | `(0,0,0)` | 0 (in `io 20`) | 5 |
| P1 | 2 | `(2,0,0)` | `(2,0,0)`* | 4 | 2 |
| P2 | 3 | `(3,0,3)` | `(0,0,1)` | 3 | 8 |
| P3 | 4 | `(2,1,1)` | `(1,0,0)` | 2 | 4 |
| P4 | 5 | `(0,0,2)` | `(0,0,2)` | 1 | 1 |

`Work = (0,0,0) + Alloc(P0) = (0,1,0)`. None of `P1..P4` satisfies `Request <= Work`.

### Recovery under both policies
- **`--recover min-cpu`:**
  - Picks `P4` (`pid=5`, smallest `cpu_time=1`) → `RECOVER t=10 victim=5 policy=min-cpu lost_cpu=1`.
  - `kernel_abort(P4)` releases `C 2` → grants `C 1` to `P2` (`C.avail=1`, `P2` becomes `READY` with `cpu 1`).
  - Re-check: `Available=(0,0,1)` → `P0` `(0,1,1)` → `P2` `(3,1,4)` → `P3` `(5,2,5)` → `P1` `(7,2,5)`; no deadlock remains.
  - Tick 11: `P2` runs `cpu 1`, finishes at `t=12`, releases `C 4, A 3` (`A.avail=3, C.avail=5`). Grants `A 1` to `P3` (`READY`, `cpu 1`) and `A 2` to `P1` (immediately takes `C 2`, `READY`, `cpu 1`).
  - Tick 12: `P3` runs `cpu 1`, finishes at `t=13`, releases `C 1, B 1, A 3`.
  - Tick 13: `P1` runs `cpu 1`, finishes at `t=14`, releases `C 2, A 4`.
  - Ticks 14–19: idle. Tick 20: `P0` wakes from `io 20`, runs `cpu 1`, finishes at `t=21`.
  - Summary: `ticks=21 finished=4/5 aborted=1`, `recoveries=1 lost_cpu=1`.

- **`--recover lowest-prio`:**
  - Picks `P2` (`pid=3`, largest `prio=8`) → `RECOVER t=10 victim=3 policy=lowest-prio lost_cpu=3`.
  - `kernel_abort(P2)` releases resources in index order (`A`, then `B`, then `C`):
    1. `res_release(P2, A, 3)`: `A.avail=3`. Grants `A 1` to `P3` (`A.avail=2`, `P3` `READY` with `cpu 1`), then `A 2` to `P1` (`A.avail=0`). `P1` immediately executes `acquire C 2` while `C.avail=0`, so `P1` blocks on `C` behind `P4` (`C.waiters = [P4(2), P1(2)]`).
    2. `res_release(P2, C, 3)`: `C.avail=3`. Grants `C 2` to `P4` (`C.avail=1`, `P4` `READY` with `cpu 1`). `P1` needs `2 > 1`, so it stays waiting on `C`.
  - Re-check: `Available=(0,0,1)` → `P0` `(0,1,1)` → `P3` `(3,2,2)` → `P4` `(3,2,6)` → `P1` `(7,2,6)`; no deadlock remains.
  - Tick 11: `P3` runs `cpu 1`, finishes at `t=12`, releases `C 1, B 1, A 3` (`C.avail=2`) → grants `C 2` to `P1` (`P1` joins ready queue behind `P4`).
  - Tick 12: `P4` runs `cpu 1`, finishes at `t=13`, releases `C 4`.
  - Tick 13: `P1` runs `cpu 1`, finishes at `t=14`, releases `C 2, A 4`.
  - Ticks 14–19: idle. Tick 20: `P0` wakes from `io 20`, runs `cpu 1`, finishes at `t=21`.
  - Summary: `ticks=21 finished=4/5 aborted=1`, `recoveries=1 lost_cpu=3`.

---

## Added to `ossim/tests/run.sh` (17 checks; `76 passed, 0 skipped, 0 failed`)

```sh
# --- final theme: deadlock recovery (Theme 8) ------------------------------
check_absent "Deadlock without --recover prints no recovery summary" \
      "$BIN workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging" \
      "recoveries="

check "Recover deadlock.txt min-cpu: victim B (pid 2), lost 4" \
      "$BIN workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu" \
      "RECOVER t=15 victim=2 policy=min-cpu lost_cpu=4"
check "Recover deadlock.txt min-cpu: finished=2/3 aborted=1" \
      "$BIN workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu" \
      "finished=2/3 aborted=1"
check "Recover deadlock.txt min-cpu: summary recoveries=1 lost_cpu=4 first_deadlock=15" \
      "$BIN workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu" \
      "recoveries=1 lost_cpu=4 first_deadlock=15"

check "Recover deadlock.txt lowest-prio: tie picks B (pid 2), lost 4" \
      "$BIN workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio" \
      "RECOVER t=15 victim=2 policy=lowest-prio lost_cpu=4"
check "Recover deadlock.txt lowest-prio: finished=2/3 aborted=1" \
      "$BIN workloads/deadlock.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio" \
      "finished=2/3 aborted=1"

check "Recover recover_prio.txt min-cpu: victim B (pid 2), lost 4" \
      "$BIN workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu" \
      "RECOVER t=15 victim=2 policy=min-cpu lost_cpu=4"
check "Recover recover_prio.txt min-cpu: finished=2/3 aborted=1" \
      "$BIN workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover min-cpu" \
      "finished=2/3 aborted=1"
check "Recover recover_prio.txt lowest-prio: victim A (pid 1), lost 5" \
      "$BIN workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio" \
      "RECOVER t=15 victim=1 policy=lowest-prio lost_cpu=5"
check "Recover recover_prio.txt lowest-prio: finished=2/3 aborted=1" \
      "$BIN workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio" \
      "finished=2/3 aborted=1"
check "Recover recover_prio.txt lowest-prio: summary recoveries=1 lost_cpu=5 first_deadlock=15" \
      "$BIN workloads/recover_prio.txt --sched rr --quantum 2 --deadlock-every 5 --max-ticks 60 --no-paging --recover lowest-prio" \
      "recoveries=1 lost_cpu=5 first_deadlock=15"

check "Recover textbook Sec. 8.6.2 min-cpu: victim P4 (pid 5), lost 1" \
      "$BIN workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover min-cpu" \
      "RECOVER t=10 victim=5 policy=min-cpu lost_cpu=1"
check "Recover textbook Sec. 8.6.2 min-cpu: finished=4/5 aborted=1" \
      "$BIN workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover min-cpu" \
      "finished=4/5 aborted=1"
check "Recover textbook Sec. 8.6.2 min-cpu: summary recoveries=1 lost_cpu=1 first_deadlock=10" \
      "$BIN workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover min-cpu" \
      "recoveries=1 lost_cpu=1 first_deadlock=10"
check "Recover textbook Sec. 8.6.2 lowest-prio: victim P2 (pid 3), lost 3" \
      "$BIN workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover lowest-prio" \
      "RECOVER t=10 victim=3 policy=lowest-prio lost_cpu=3"
check "Recover textbook Sec. 8.6.2 lowest-prio: finished=4/5 aborted=1" \
      "$BIN workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover lowest-prio" \
      "finished=4/5 aborted=1"
check "Recover textbook Sec. 8.6.2 lowest-prio: summary recoveries=1 lost_cpu=3 first_deadlock=10" \
      "$BIN workloads/recover_textbook.txt --sched fcfs --no-paging --deadlock-every 5 --max-ticks 100 --recover lowest-prio" \
      "recoveries=1 lost_cpu=3 first_deadlock=10"
```
