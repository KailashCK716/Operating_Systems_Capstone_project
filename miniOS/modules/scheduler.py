"""CPU scheduling: FCFS, SJF, Priority (non-preemptive) and Round Robin."""
from collections import deque

from .utils import ValidationError, log


def _metrics(name, gantt, procs, finish):
    rows, n = [], len(procs)
    for p in sorted(procs, key=lambda p: p.pid):
        tat = finish[p.pid] - p.arrival
        rows.append({"pid": p.pid, "arrival": p.arrival, "burst": p.burst,
                     "finish": finish[p.pid], "tat": tat, "wt": tat - p.burst})
    start = min(p.arrival for p in procs)
    span = max(finish.values()) - start
    busy = sum(p.burst for p in procs)
    result = {
        "algorithm": name,
        "gantt": gantt,
        "rows": rows,
        "avg_wt": sum(r["wt"] for r in rows) / n,
        "avg_tat": sum(r["tat"] for r in rows) / n,
        "throughput": n / span,
        "cpu_util": 100.0 * busy / span,
    }
    log.info("%s: avg WT=%.2f avg TAT=%.2f", name, result["avg_wt"], result["avg_tat"])
    return result


def _require(procs):
    if not procs:
        raise ValidationError("Process list is empty")


def _nonpreemptive(procs, key, name):
    _require(procs)
    pending = sorted(procs, key=lambda p: (p.arrival, p.pid))
    ready, gantt, finish = [], [], {}
    t = pending[0].arrival
    while pending or ready:
        while pending and pending[0].arrival <= t:
            ready.append(pending.pop(0))
        if not ready:                      # CPU idle until next arrival
            t = pending[0].arrival
            continue
        p = min(ready, key=key)
        ready.remove(p)
        gantt.append((p.pid, t, t + p.burst))
        t += p.burst
        finish[p.pid] = t
    return _metrics(name, gantt, procs, finish)


def fcfs(procs):
    return _nonpreemptive(procs, lambda p: (p.arrival, p.pid), "FCFS")


def sjf(procs):
    return _nonpreemptive(procs, lambda p: (p.burst, p.arrival, p.pid), "SJF")


def priority(procs):
    """Lower number = higher priority."""
    return _nonpreemptive(procs, lambda p: (p.priority, p.arrival, p.pid), "Priority")


def round_robin(procs, quantum):
    _require(procs)
    if not isinstance(quantum, int) or quantum <= 0:
        raise ValidationError("Time quantum must be a positive integer")
    ps = sorted(procs, key=lambda p: (p.arrival, p.pid))
    rem = {p.pid: p.burst for p in ps}
    queue, gantt, finish = deque(), [], {}
    i, t = 0, ps[0].arrival
    while i < len(ps) or queue:
        if not queue:
            t = max(t, ps[i].arrival)
        while i < len(ps) and ps[i].arrival <= t:
            queue.append(ps[i]); i += 1
        p = queue.popleft()
        run = min(quantum, rem[p.pid])
        gantt.append((p.pid, t, t + run))
        t += run
        rem[p.pid] -= run
        while i < len(ps) and ps[i].arrival <= t:
            queue.append(ps[i]); i += 1
        if rem[p.pid]:
            queue.append(p)
        else:
            finish[p.pid] = t
    return _metrics(f"RR(q={quantum})", gantt, procs, finish)


def run_all(procs, quantum=3):
    """Run every algorithm on the same process set."""
    return [fcfs(procs), sjf(procs), priority(procs), round_robin(procs, quantum)]
