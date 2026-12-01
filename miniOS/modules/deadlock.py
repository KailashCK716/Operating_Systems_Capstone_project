"""Deadlock handling: Banker's algorithm (safety check + resource request)."""
from .utils import ValidationError, log


def need_matrix(maximum, allocation):
    return [[m - a for m, a in zip(mr, ar)] for mr, ar in zip(maximum, allocation)]


def is_safe(available, maximum, allocation):
    """Return dict(safe, sequence, steps, need, stuck)."""
    n = len(maximum)
    need = need_matrix(maximum, allocation)
    work, finished, sequence, steps = list(available), [False] * n, [], []
    progress = True
    while progress:
        progress = False
        for i in range(n):
            if not finished[i] and all(nd <= w for nd, w in zip(need[i], work)):
                before = list(work)
                work = [w + a for w, a in zip(work, allocation[i])]
                finished[i] = True
                sequence.append(f"P{i}")
                steps.append(f"P{i}: need {need[i]} <= work {before} -> work = {work}")
                progress = True
    safe = all(finished)
    log.info("Safety check: %s sequence=%s", "SAFE" if safe else "UNSAFE", sequence)
    return {"safe": safe, "sequence": sequence if safe else [], "steps": steps,
            "need": need, "stuck": [f"P{i}" for i in range(n) if not finished[i]]}


def request_resources(pid, request, available, maximum, allocation):
    """Resource-request algorithm. Returns dict(granted, reason, safety)."""
    n, m = len(maximum), len(available)
    if not 0 <= pid < n:
        raise ValidationError(f"Process id must be 0..{n - 1}")
    if len(request) != m or any((not isinstance(x, int)) or x < 0 for x in request):
        raise ValidationError(f"Request must be {m} non-negative integers")
    need = need_matrix(maximum, allocation)
    if any(r > nd for r, nd in zip(request, need[pid])):
        reason = "Denied: request exceeds the process's maximum claim"
        log.warning("P%d request %s: %s", pid, request, reason)
        return {"granted": False, "reason": reason, "safety": None}
    if any(r > a for r, a in zip(request, available)):
        reason = "Must wait: resources not currently available"
        log.info("P%d request %s: %s", pid, request, reason)
        return {"granted": False, "reason": reason, "safety": None}
    new_avail = [a - r for a, r in zip(available, request)]
    new_alloc = [row[:] for row in allocation]
    new_alloc[pid] = [a + r for a, r in zip(new_alloc[pid], request)]
    safety = is_safe(new_avail, maximum, new_alloc)
    reason = ("Granted: system stays in a safe state" if safety["safe"]
              else "Denied: granting would leave the system in an UNSAFE state")
    log.info("P%d request %s: %s", pid, request, reason)
    return {"granted": safety["safe"], "reason": reason, "safety": safety}
