/*
 * run.js: turns the text that ossim prints into data the page can draw.
 *
 * Needs a run made with --trace. The per-process table and the summary come
 * from the normal report. ossim does not print the priorities, so they are
 * only known when the workload file follows the output. Nothing here decides anything about scheduling or
 * recovery: it only reads what ossim did.
 *
 * "During tick t" means after the events at the start of the tick and before
 * what happens when the CPU has done its work (see the top of kernel.c). A
 * state that changes at the end of tick t therefore counts from tick t+1.
 */
"use strict";

/* These lines are printed once the CPU has run, so the rest of the tick
 * belongs to its end. */
const END_OF_TICK = /finished cpu burst|FAULT|exhausted quantum|^DEADLOCK|^RECOVER/;

function parseRun(text) {
  const run = {
    config: null, procs: [], summary: {}, events: [], warning: "",
    faults: [], disk: [], flags: [], resources: [], usesResources: false,
  };
  const byPid = new Map();
  let section = "", csv = null, tick = -1, atEnd = false, declared = 0;

  for (const raw of text.split("\n")) {
    const line = raw.replace(/\r$/, "");
    let m;
    if ((m = line.match(/^\[t= *(\d+)\] (.*)$/)) || (m = line.match(/^(?:DEADLOCK|RECOVER) t=(\d+)/))) {
      const t = Number(m[1]), msg = m[2] === undefined ? line : m[2];
      if (t !== tick) { tick = t; atEnd = false; }
      if (END_OF_TICK.test(msg)) atEnd = true;
      run.events.push({ t, msg, from: atEnd ? t + 1 : t });
    } else if (line.startsWith("WARNING:")) {
      run.warning = line.slice(9);
    } else if ((m = line.match(/^=== ossim report: (.*) \| sched=(\S+) q=(\d+) \| paging=(\S+) frames=(\d+) replace=(\S+) \| disk=(\S+) cyl=(\d+) head0=(\d+) ===/))) {
      run.config = { workload: m[1], sched: m[2], quantum: +m[3], paging: m[4] === "on",
                     frames: +m[5], replace: m[6], disk: m[7], cylinders: +m[8], head: +m[9] };
    } else if (/^pid +name /.test(line)) {
      section = "table";
    } else if (line === "summary") {
      section = "summary";
    } else if (line.startsWith("pid,name,")) {
      section = "csv"; csv = line.split(",");
    } else if (section === "table" && (m = line.match(/^(\d+) +(\S+) +(.*)$/))) {
      const n = m[3].trim().split(/\s+/);
      const p = { pid: +m[1], name: m[2], arrival: +n[0], first: +n[1], finish: +n[2],
                  turnaround: +n[3], waiting: +n[4], response: +n[5], cpu: +n[6],
                  faults: +n[7], disk: +n[8], note: (line.match(/\((\w+)\)$/) || [])[1] || "" };
      run.procs.push(p); byPid.set(p.pid, p);
    } else if ((m = line.match(/^\s*process\s+(\S+)([^#]*)/))) {
      // The workload file: pids count up from 1, and the default priority is 5.
      const p = byPid.get(++declared), prio = m[2].match(/\bprio=(-?\d+)/);
      if (p && p.name === m[1]) p.prio = prio ? +prio[1] : 5;
    } else if (section === "summary") {
      for (const [, k, v] of line.matchAll(/(\w+)=([\d./]+)/g)) run.summary[k] = v;
    } else if (section === "csv" && /^\d+,/.test(line)) {
      const v = line.split(","), p = byPid.get(+v[0]);
      if (p) csv.forEach((name, i) => { if (name === "block_time") p.blocked = +v[i]; });
    }
  }
  if (!run.config || !run.summary.ticks) return null;
  run.ticks = Number(run.summary.ticks);
  run.byPid = byPid;
  readEvents(run);
  return run;
}

/* Walk through the trace once and collect the states of the processes, who
 * holds and wants which resource, the page faults and the disk head. */
function readEvents(run) {
  const points = new Map(run.procs.map(p => [p.pid, [{ from: 0, state: "new", why: "" }]]));
  const last = pid => points.get(pid)[points.get(pid).length - 1];
  const put = (pid, from, state, why) => points.get(pid).push({ from, state, why });
  // ossim prints why a process waits just before or just after it blocks.
  const early = new Map();                     // pid -> the reason, when it came first
  const why = (pid, from, text) => {
    if (last(pid).state === "blocked") put(pid, from, "blocked", text); else early.set(pid, text);
  };

  const res = new Map();                       // name -> {total, held: Map, queue: [[pid, n]]}
  const resource = name => {
    if (!res.has(name)) res.set(name, { total: null, held: new Map(), queue: [] });
    return res.get(name);
  };
  const add = (r, pid, n) => {
    const now = (r.held.get(pid) || 0) + n;
    if (now) r.held.set(pid, now); else r.held.delete(pid);
  };
  const free = r => r.total - [...r.held.values()].reduce((a, b) => a + b, 0);
  const snapshot = from => {
    const state = new Map([...res].map(([name, r]) =>
      [name, { total: r.total, free: free(r), held: new Map(r.held), queue: r.queue.map(q => [...q]) }]));
    run.resources.push({ from, state, dead: deadlocked(state) });
  };

  const frames = [];                           // what each frame holds: {pid, page}
  let head = run.config.head;
  const mlfq = run.config.sched === "mlfq";
  for (const p of run.procs) p.levels = mlfq ? [{ from: 0, level: 0 }] : [];

  for (const { t, msg, from } of run.events) {
    let m;
    if ((m = msg.match(/^P(\d+) \(.*\) \w+ -> (\w+)$/))) {
      const pid = +m[1];
      const state = { READY: "ready", RUNNING: "running", WAITING: "blocked", TERMINATED: "done" }[m[2]];
      const known = last(pid).state === "kernel" ? last(pid).why : early.get(pid) || "";
      put(pid, from, state, state === "blocked" ? known : "");
      early.delete(pid);
      if (state === "done") for (const i in frames) if (frames[i] && frames[i].pid === pid) frames[i] = null;
    } else if ((m = msg.match(/^P(\d+) page (\d+) FAULT: (.*)$/))) {
      const pid = +m[1], page = +m[2];
      put(pid, t, "kernel", `loading page ${page}`);
      const f = m[3].match(/frame (\d+)$/), old = m[3].match(/^evict P(\d+) page (\d+)/);
      if (f) {
        frames[+f[1]] = { pid, page };
        run.faults.push({ t, pid, page, frame: +f[1], evicted: old ? { pid: +old[1], page: +old[2] } : null,
                          frames: Array.from({ length: run.config.frames }, (_, i) => frames[i] || null) });
      }
    } else if ((m = msg.match(/^P(\d+) starts io/))) {
      why(+m[1], from, "I/O");
    } else if ((m = msg.match(/^DISK submit file-io P(\d+) cyl (\d+)/))) {
      why(+m[1], from, `disk, cylinder ${m[2]}`);
    } else if ((m = msg.match(/^P(\d+) wait\((.*)\) blocks/))) {
      why(+m[1], from, `semaphore ${m[2]}`);
    } else if ((m = msg.match(/^P(\d+) acquire\((.*),(\d+)\) (->|blocks).*?(\d+)\)?$/))) {
      const pid = +m[1], r = resource(m[2]), n = +m[3], available = +m[5];
      if (m[4] === "->") add(r, pid, n);
      else { r.queue.push([pid, n]); why(pid, from, m[2]); }
      if (r.total === null) r.total = available + [...r.held.values()].reduce((a, b) => a + b, 0);
      snapshot(from);
    } else if ((m = msg.match(/^P(\d+) release\((.*),(\d+)\)/))) {
      add(resource(m[2]), +m[1], -m[3]); snapshot(from);
    } else if ((m = msg.match(/^P(\d+) granted (\d+) of '(.*)'/))) {
      const r = resource(m[3]);
      r.queue = r.queue.filter(q => q[0] !== +m[1]); add(r, +m[1], +m[2]); snapshot(from);
    } else if ((m = msg.match(/^P(\d+) \(.*\) aborted/))) {
      for (const r of res.values()) r.queue = r.queue.filter(q => q[0] !== +m[1]);
      snapshot(from);
    } else if ((m = msg.match(/^DISK start \S+ P(\d+) cyl (\d+) \(move (\d+), done at t=(\d+)\)/))) {
      const cyl = +m[2], move = +m[3], edge = run.config.cylinders - 1;
      // A move longer than the direct way went to an edge of the disk first.
      const via = move === Math.abs(cyl - head) ? null
                : head + cyl === move ? 0 : 2 * edge - head - cyl === move ? edge : null;
      run.disk.push({ t, pid: +m[1], from: head, cyl, move, via, done: +m[4] });
      head = cyl;
    } else if ((m = msg.match(/^MLFQ P(\d+) exhausted quantum, level (\d)/))) {
      run.byPid.get(+m[1]).levels.push({ from, level: +m[2] });
    } else if (msg.startsWith("MLFQ boost")) {
      for (const p of run.procs) p.levels.push({ from, level: 0 });
    } else if ((m = msg.match(/^DEADLOCK t=\d+ pids: (.*)$/))) {
      run.flags.push({ t, kind: "deadlock", pids: m[1].split(" ").map(Number) });
    } else if ((m = msg.match(/^RECOVER t=\d+ victim=(\d+) policy=(\S+) lost_cpu=(\d+)/))) {
      run.flags.push({ t, kind: "recover", pid: +m[1], policy: m[2], lost: +m[3] });
    }
  }
  run.usesResources = res.size > 0;

  // The points of one process become segments [from, to) with one state each.
  for (const p of run.procs) {
    const kept = [];
    for (const q of points.get(p.pid)) {
      if (kept.length && kept[kept.length - 1].from === q.from) kept.pop();
      const before = kept[kept.length - 1];
      if (!before || before.state !== q.state || before.why !== q.why) kept.push(q);
    }
    p.segments = kept.map((q, i) => ({ from: q.from, to: i + 1 < kept.length ? kept[i + 1].from : run.ticks,
                                       state: q.state, why: q.why })).filter(s => s.to > s.from);
  }

  // The last snapshot of a tick is the one that counts.
  run.resources = run.resources.filter((s, i, a) => i + 1 === a.length || a[i + 1].from !== s.from);
  run.deadlocks = [];                          // spans during which some process is deadlocked
  run.resources.forEach((s, i, a) => {
    const to = i + 1 < a.length ? a[i + 1].from : run.ticks, open = run.deadlocks[run.deadlocks.length - 1];
    if (!s.dead.size || to <= s.from) return;
    if (open && open.to === s.from) open.to = to; else run.deadlocks.push({ from: s.from, to });
  });
}

/* The detection algorithm of Sec. 8.6.2, the same as deadlock_check(). The
 * page needs it to show when a deadlock began, which ossim cannot print: it
 * only knows when it noticed. */
function deadlocked(state) {
  const work = new Map([...state].map(([name, r]) => [name, r.free]));
  const left = new Set();
  for (const r of state.values()) for (const pid of r.held.keys()) left.add(pid);
  for (let changed = true; changed;) {
    changed = false;
    for (const pid of left) {
      const wants = [...state].every(([name, r]) => r.queue.every(([q, n]) => q !== pid || n <= work.get(name)));
      if (!wants) continue;
      for (const [name, r] of state) work.set(name, work.get(name) + (r.held.get(pid) || 0));
      left.delete(pid); changed = true;
    }
  }
  return left;
}

/* The entry of a list sorted by `from` that applies during tick t. */
function during(list, t) {
  let found = null;
  for (const item of list) { if (item.from > t) break; found = item; }
  return found;
}

if (typeof module !== "undefined") module.exports = { parseRun, during };
