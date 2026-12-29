#!/bin/sh
# Tests against hand-computed textbook numbers. Extend this file as you
# implement policies (e.g. SJF/SRTF/PRIO/MLFQ on arrivals.txt, your own
# paging and disk workloads).
#
# A check whose command stops with "not implemented yet" prints SKIP: the
# expected value is already here, waiting for your implementation. Every SKIP
# must have become PASS by the deadline of its checkpoint.
BIN=${BIN:-./ossim}
fail=0; pass=0; skip=0

check() {   # check <description> <command> <expected-word>
    status=0
    out=$($2 2>&1) || status=$?
    if echo "$out" | grep -q "not implemented yet"; then
        echo "SKIP  $1"; skip=$((skip + 1))
    elif [ "$status" -eq 0 ] && printf '%s\n' "$out" | grep -Fq -- "$3"; then
        echo "PASS  $1"; pass=$((pass + 1))
    else
        echo "FAIL  $1"; echo "      expected: $3"; echo "$out" | sed 's/^/      /'; fail=1
    fi
}

check_absent() {   # command must succeed and must not contain the token
    status=0
    out=$($2 2>&1) || status=$?
    if [ "$status" -eq 0 ] && ! printf '%s\n' "$out" | grep -Fq -- "$3"; then
        echo "PASS  $1"; pass=$((pass + 1))
    else
        echo "FAIL  $1"; echo "$out"; fail=1
    fi
}

check_once() {     # command must succeed and print the token on one line only
    status=0
    out=$($2 2>&1) || status=$?
    count=$(printf '%s\n' "$out" | grep -Fc -- "$3")
    if [ "$status" -eq 0 ] && [ "$count" -eq 1 ]; then
        echo "PASS  $1"; pass=$((pass + 1))
    else
        echo "FAIL  $1"; echo "      expected one line containing: $3"; echo "$out"; fail=1
    fi
}

# --- reference policies (must pass from day one) --------------------------
check "FCFS textbook example: avg waiting 17.00" \
      "$BIN workloads/basic.txt --sched fcfs --no-paging" "avg_waiting=17.00"

check "RR q=4 textbook example: avg waiting 5.67" \
      "$BIN workloads/basic.txt --sched rr --quantum 4 --no-paging" "avg_waiting=5.67"

check "RR q=4: context switches = 4 (P1,P2,P3,P1)" \
      "$BIN workloads/basic.txt --sched rr --quantum 4 --no-paging" "context_switches=4"

check "Paging: P1 alone, FIFO, 3 frames -> 15 faults (textbook Sec. 10.4.2)" \
      "$BIN workloads/paging_p1.txt --frames 3 --replace fifo" "page_faults=15"

check "Disk: FCFS, head 53 -> 640 cylinders (textbook Sec. 11.2.1)" \
      "$BIN workloads/disk_textbook.txt --no-paging --head 53 --disk fcfs" "head_movement=640"

check "Producer/consumer completes" \
      "$BIN workloads/producer_consumer.txt --sched rr --quantum 2 --no-paging" "finished=2/2"

check "Deadlock workload without detection: A and B stall, C finishes" \
      "$BIN workloads/deadlock.txt --sched rr --quantum 2 --max-ticks 60 --no-paging" "finished=1/3"

check "Mixed workload finishes" \
      "$BIN workloads/mixed.txt --sched rr --quantum 3 --frames 6" "finished=4/4"

check "Mixed workload finishes with 1 frame (faults wait for a frame)" \
      "$BIN workloads/mixed.txt --sched rr --quantum 3 --frames 1" "finished=4/4"

# --- checkpoint 1 ----------------------------------------------------------
cp1_skip_before=$skip
# Expected values are independent hand calculations. The tab-separated
# table keeps commands and expected results easy to inspect and reproduce.
while IFS="$(printf '\t')" read -r kind description arguments expected; do
    case "$kind" in
        contains) check "$description" "$BIN $arguments" "$expected" ;;
        absent)   check_absent "$description" "$BIN $arguments" "$expected" ;;
        once)     check_once "$description" "$BIN $arguments" "$expected" ;;
        ''|'#'*)  continue ;;
        *) echo "FAIL  unknown CP1 test kind: $kind"; fail=1 ;;
    esac
done < tests/cp1_cases.tsv
if [ "$skip" -ne "$cp1_skip_before" ]; then
    echo "FAIL  Checkpoint 1 policies must not be skipped"; fail=1
fi

# --- checkpoint 2 ----------------------------------------------------------
check "Paging: LRU, 3 frames -> 12 faults (textbook Sec. 10.4.4)" \
      "$BIN workloads/paging_p1.txt --frames 3 --replace lru" "page_faults=12"
# Our own case, worked out by hand (see the comment in the workload file):
# reference string 1,2,3,4,2,1,2,3,5,1 with 3 frames.
check "Paging: own case, FIFO, 3 frames -> 9 faults" \
      "$BIN workloads/cp2_clock.txt --frames 3 --replace fifo" "page_faults=9"
check "Paging: own case, LRU, 3 frames -> 8 faults" \
      "$BIN workloads/cp2_clock.txt --frames 3 --replace lru" "page_faults=8"
check "Paging: own case, Clock, 3 frames -> 7 faults" \
      "$BIN workloads/cp2_clock.txt --frames 3 --replace clock" "page_faults=7"

check "Disk: SSTF, head 53 -> 236" \
      "$BIN workloads/disk_textbook.txt --no-paging --head 53 --disk sstf" "head_movement=236"
check "Disk: SCAN moving down, head 53 -> 236" \
      "$BIN workloads/disk_textbook.txt --no-paging --head 53 --direction down --disk scan" "head_movement=236"
check "Disk: C-LOOK moving up, head 53 -> 322" \
      "$BIN workloads/disk_textbook.txt --no-paging --head 53 --direction up --disk clook" "head_movement=322"
# The other direction of each, worked out by hand:
#   SCAN up:     53 -> 199 (edge) -> 14  = 146 + 185       = 331
#   C-LOOK down: 53 -> 14, jump to 183, -> 65 = 39 + 169 + 118 = 326
check "Disk: SCAN moving up, head 53 -> 331" \
      "$BIN workloads/disk_textbook.txt --no-paging --head 53 --direction up --disk scan" "head_movement=331"
check "Disk: C-LOOK moving down, head 53 -> 326" \
      "$BIN workloads/disk_textbook.txt --no-paging --head 53 --direction down --disk clook" "head_movement=326"
# Our own case, worked out by hand (see the comment in the workload file):
# C arrives at t=1 while the disk is serving A.
check "Disk: SSTF, request arrives while busy, head 50 -> 50" \
      "$BIN workloads/cp2_disk_busy.txt --no-paging --head 50 --disk sstf" "head_movement=50"
check "Disk: FCFS, request arrives while busy, head 50 -> 75" \
      "$BIN workloads/cp2_disk_busy.txt --no-paging --head 50 --disk fcfs" "head_movement=75"

# Workload generator: a generated workload must run to completion with the
# new policies, and the same seed must give the same file. check() runs its
# command without a shell, so the files are written first.
gen_a=$(mktemp); gen_b=$(mktemp)
if ! python3 gen/gen_workload.py --procs 5 --seed 1 > "$gen_a" ||
   ! python3 gen/gen_workload.py --procs 5 --seed 1 > "$gen_b" ||
   [ ! -s "$gen_a" ]; then
    echo "FAIL  Generator: script failed or printed nothing"; fail=1
fi
check "Generator: 5 generated processes finish (LRU, SCAN)" \
      "$BIN $gen_a --frames 8 --replace lru --disk scan" "finished=5/5"
check "Generator: same seed gives the same workload" \
      "cmp $gen_a $gen_b" ""
python3 gen/gen_workload.py --procs 4 --seed 2 --disk-pattern local --disk-prob 1 > "$gen_b"
check "Generator: local disk pattern, Clock and C-LOOK, finishes" \
      "$BIN $gen_b --frames 6 --replace clock --disk clook" "finished=4/4"
rm -f "$gen_a" "$gen_b"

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

echo "---"
echo "$pass passed, $skip skipped (not implemented yet), $([ $fail = 0 ] && echo 0 || echo some) failed"
exit $fail
