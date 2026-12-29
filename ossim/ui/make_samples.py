#!/usr/bin/env python3
"""Record the sample runs of the web page: runs ossim and writes samples.js.

Run it again after any change to ossim, so that the page shows the current
behaviour:  make && python3 ui/make_samples.py

The runs are kept as strings in a script because browsers do not let a page
that was opened from disk read other files.
"""
import json
import subprocess
import sys
from pathlib import Path

UI = Path(__file__).resolve().parent
OSSIM = UI.parent
DEADLOCK = "--sched rr --quantum 2 --no-paging --deadlock-every 5 --max-ticks 40"

# id, button text, what to look at, options
SAMPLES = [
    ("deadlock", "Deadlock, no recovery",
     "A holds R1 and wants R2, while B holds R2 and wants R1. ossim notices, but nothing "
     "breaks the cycle, so the CPU stays idle until the tick limit.",
     f"workloads/deadlock.txt {DEADLOCK}"),
    ("recovery", "Deadlock, recovered",
     "The same workload with --recover min-cpu. B has used less CPU time than A, so B is "
     "aborted, its resource goes to A, and A finishes.",
     f"workloads/deadlock.txt {DEADLOCK} --recover min-cpu"),
    ("many", "12 processes",
     "Twelve processes share six resources, and ossim checks every 20 ticks. The red stretches "
     "are the time that deadlocks go unnoticed.",
     "@--seed 9 --sched rr --quantum 2 --no-paging --deadlock-every 20 --recover min-cpu"),
    ("mlfq", "MLFQ",
     "Our hand-computed case under MLFQ. P1 and P2 use up their first quantum and drop a level, "
     "so the short P3 runs before either of them continues.",
     "workloads/cp1_hand.txt --sched mlfq --quantum 2 --no-paging"),
    ("clock", "Clock paging",
     "Our hand-computed Clock case with 3 frames: 7 page faults, where FIFO makes 9 and LRU 8.",
     "workloads/cp2_clock.txt --frames 3 --replace clock"),
    ("scan", "SCAN disk",
     "The textbook queue with the head at 53, moving down. It goes on to cylinder 0 before it "
     "turns: 53 + 183 = 236.",
     "workloads/disk_textbook.txt --no-paging --head 53 --direction down --disk scan"),
    ("together", "All together",
     "Every part in one run: MLFQ, LRU paging with 5 frames, the disk, a semaphore, and a "
     "deadlock with recovery. browser waits for the semaphore that logger keeps during its disk write.",
     "workloads/all_together.txt --sched mlfq --quantum 2 --frames 5 --replace lru --disk sstf "
     "--seek-speed 40 --head 53 --deadlock-every 8 --recover min-cpu"),
]


def run(cmd):
    return subprocess.run(cmd, cwd=OSSIM, check=True, capture_output=True, text=True).stdout


def main():
    samples = []
    for name, title, note, options in SAMPLES:
        args = options.split()
        if args[0].startswith("@"):             # a generated workload
            generated = OSSIM / "exp" / "workloads" / f"deadlock_seed{args[1]}.txt"
            generated.parent.mkdir(parents=True, exist_ok=True)
            generated.write_text(run([sys.executable, "exp/gen_deadlock.py", "--seed", args[1]]))
            args = [str(generated.relative_to(OSSIM)), *args[2:]]
        text = run(["./ossim", *args, "--trace", "--gantt", "--csv", "-"])
        samples.append({"id": name, "title": title, "note": note,
                        "command": "./ossim " + " ".join(args), "text": text})
    (UI / "samples.js").write_text(
        "/* Written by make_samples.py. Do not edit. */\n"
        "const SAMPLES = " + json.dumps(samples, indent=1) + ";\n")
    print(f"wrote {len(samples)} runs to {UI / 'samples.js'}")


if __name__ == "__main__":
    main()
