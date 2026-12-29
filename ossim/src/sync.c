/*
 * sync.c: semaphores, resources and deadlock detection.
 */
#include <string.h>
#include "sync.h"
#include "kernel.h"

ksem_t     sems[MAX_SEMS];
int        nsems = 0;
resource_t resources[MAX_RES];
int        nres = 0;

ksem_t *sem_find(const char *name)
{
    for (int i = 0; i < nsems; i++) if (strcmp(sems[i].name, name) == 0) return &sems[i];
    return NULL;
}

ksem_t *sem_create(const char *name, int init)
{
    if (sem_find(name)) die("semaphore '%s' defined twice", name);
    if (nsems >= MAX_SEMS) die("too many semaphores");
    ksem_t *s = &sems[nsems++];
    strncpy(s->name, name, MAX_NAME - 1);
    s->value = init;
    q_init(&s->waiters);
    return s;
}

resource_t *res_find(const char *name)
{
    for (int i = 0; i < nres; i++) if (strcmp(resources[i].name, name) == 0) return &resources[i];
    return NULL;
}

resource_t *res_create(const char *name, int total)
{
    if (res_find(name)) die("resource '%s' defined twice", name);
    if (nres >= MAX_RES) die("too many resources");
    resource_t *r = &resources[nres++];
    memset(r, 0, sizeof(*r));
    strncpy(r->name, name, MAX_NAME - 1);
    r->total = r->available = total;
    q_init(&r->waiters);
    return r;
}

/* wait(S): if S > 0, take one and go on. Otherwise block in S's list. */
bool sync_wait(pcb_t *p, ksem_t *s)
{
    if (s->value > 0) {
        s->value--;
        trace("P%d wait(%s) -> %d", p->pid, s->name, s->value);
        return true;
    }
    trace("P%d wait(%s) blocks", p->pid, s->name);
    q_push(&s->waiters, p);
    proc_set_state(p, P_WAITING, W_SEM);
    return false;
}

/* signal(S): wake the first waiter, or S++ if nobody waits. */
void sync_signal(pcb_t *p, ksem_t *s)
{
    pcb_t *w = q_pop(&s->waiters);
    if (w) {
        trace("P%d signal(%s) wakes P%d", p->pid, s->name, w->pid);
        kernel_advance(w);                /* w goes past its `wait` op */
    } else {
        s->value++;
        trace("P%d signal(%s) -> %d", p->pid, s->name, s->value);
    }
}

bool res_acquire(pcb_t *p, resource_t *r, int n)
{
    if (n > r->total) die("P%d requests %d of '%s' but only %d exist", p->pid, n, r->name, r->total);
    if (r->available >= n && q_empty(&r->waiters)) {   /* no overtaking the waiters */
        r->available -= n;
        r->allocated[p->pid] += n;
        trace("P%d acquire(%s,%d) -> available %d", p->pid, r->name, n, r->available);
        return true;
    }
    r->requested[p->pid] = n;
    q_push(&r->waiters, p);
    proc_set_state(p, P_WAITING, W_RES);
    trace("P%d acquire(%s,%d) blocks (available %d)", p->pid, r->name, n, r->available);
    return false;
}

/* Give free instances to the waiters in FIFO order while they fit. */
static void grant_waiters(resource_t *r)
{
    while (!q_empty(&r->waiters)) {
        pcb_t *w = q_peek(&r->waiters);
        int need = r->requested[w->pid];
        if (need > r->available) break;
        q_pop(&r->waiters);
        r->available -= need;
        r->allocated[w->pid] += need;
        r->requested[w->pid] = 0;
        trace("P%d granted %d of '%s'", w->pid, need, r->name);
        kernel_advance(w);
    }
}

void res_release(pcb_t *p, resource_t *r, int n)
{
    if (r->allocated[p->pid] < n)
        die("P%d releases %d of '%s' but holds %d", p->pid, n, r->name, r->allocated[p->pid]);
    r->allocated[p->pid] -= n;
    r->available += n;
    trace("P%d release(%s,%d) -> available %d", p->pid, r->name, n, r->available);

    grant_waiters(r);
}

/*
 * Deadlock detection (checkpoint 1) and recovery (theme 8).
 * The kernel calls deadlock_check() every cfg.deadlock_interval ticks (never
 * if it is 0). tests/run.sh looks for exactly this line, pids from small to
 * large, printed once for each new deadlocked set:
 *     DEADLOCK t=<now> pids: 1 2
 * Without --recover that is all. With --recover one victim is aborted, which
 * frees what it holds, and the detection runs again, until no deadlock is
 * left. For each victim:
 *     RECOVER t=<now> victim=<pid> policy=<name> lost_cpu=<its cpu_time>
 */
long   recoveries = 0;
tick_t lost_cpu = 0;
tick_t first_deadlock = -1;

/* Set deadlocked[pid] for every deadlocked process. Returns true if any. */
static bool find_deadlock(bool deadlocked[MAX_PROCS + 1])
{
    /* Multi-instance detection (Sec. 8.6.2). Work starts as Available.
     * A process whose Request fits Work can hypothetically finish and
     * return its Allocation. Repeat until no further process can finish.
     * A process holding no resources is not a deadlock participant.
     * This checks named resources; semaphore dependencies are not modeled. */
    int work[MAX_RES];
    bool finish[MAX_PROCS + 1] = { false };

    for (int j = 0; j < nres; j++) work[j] = resources[j].available;
    for (int i = 0; i < nprocs; i++) {
        int pid = procs[i].pid;
        bool holds = false;
        for (int j = 0; j < nres; j++)
            if (resources[j].allocated[pid] > 0) holds = true;
        finish[pid] = !holds;
    }

    bool changed;
    do {
        changed = false;
        for (int i = 0; i < nprocs; i++) {
            int pid = procs[i].pid;
            if (finish[pid]) continue;
            bool fits = true;
            for (int j = 0; j < nres; j++)
                if (resources[j].requested[pid] > work[j]) fits = false;
            if (!fits) continue;
            for (int j = 0; j < nres; j++) work[j] += resources[j].allocated[pid];
            finish[pid] = true;
            changed = true;
        }
    } while (changed);

    bool any = false;
    memset(deadlocked, 0, (MAX_PROCS + 1) * sizeof(bool));
    for (int i = 0; i < nprocs; i++) {
        int pid = procs[i].pid;
        if (!finish[pid]) { deadlocked[pid] = true; any = true; }
    }
    return any;
}

/* Is a a better victim than b? lowest-prio looks at the priority first
 * (larger number = lower priority). min-cpu, and lowest-prio on a tie, take
 * the smaller cpu_time (less work lost), then the larger pid. */
static bool better_victim(const pcb_t *a, const pcb_t *b)
{
    if (strcmp(cfg.recover, "lowest-prio") == 0 && a->priority != b->priority)
        return a->priority > b->priority;
    if (a->cpu_time != b->cpu_time) return a->cpu_time < b->cpu_time;
    return a->pid > b->pid;
}

/* Abort one process of the deadlocked set. An aborted process never comes
 * back, so the same one cannot be chosen twice. */
static void recover_one(const bool deadlocked[MAX_PROCS + 1])
{
    pcb_t *victim = NULL;
    for (int i = 0; i < nprocs; i++)
        if (deadlocked[procs[i].pid] && (!victim || better_victim(&procs[i], victim)))
            victim = &procs[i];

    printf("RECOVER t=%ld victim=%d policy=%s lost_cpu=%ld\n",
           now, victim->pid, cfg.recover, victim->cpu_time);
    recoveries++;
    lost_cpu += victim->cpu_time;
    kernel_abort(victim);
    /* kernel_abort() wakes the waiters of what the victim held. The victim
     * may also have been first in the queue of a resource it did not hold,
     * with a request too big for the free instances. Those behind it may
     * fit now. */
    for (int j = 0; j < nres; j++) grant_waiters(&resources[j]);
}

void deadlock_check(void)
{
    static bool previous[MAX_PROCS + 1];     /* the set found last time */
    bool deadlocked[MAX_PROCS + 1];

    /* Every round aborts one process, so the loop ends. */
    for (;;) {
        bool any = find_deadlock(deadlocked);
        if (any && first_deadlock < 0) first_deadlock = now;
        if (any && memcmp(previous, deadlocked, sizeof(previous)) != 0) {
            printf("DEADLOCK t=%ld pids:", now);
            for (int pid = 1; pid <= MAX_PROCS; pid++)
                if (deadlocked[pid]) printf(" %d", pid);
            printf("\n");
        }
        memcpy(previous, deadlocked, sizeof(previous));
        if (!any || !cfg.recover) return;
        recover_one(deadlocked);
    }
}
