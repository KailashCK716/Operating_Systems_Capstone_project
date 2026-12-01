"""Memory management: page replacement (FIFO, LRU, Optimal)."""
from collections import deque

from .utils import ValidationError, log


def _check(refs, frames):
    if not refs:
        raise ValidationError("Reference string is empty")
    if not isinstance(frames, int) or frames <= 0:
        raise ValidationError("Number of frames must be a positive integer")


def _result(name, refs, frames, faults, trace):
    res = {"algorithm": name, "frames": frames, "refs": len(refs),
           "faults": faults, "hits": len(refs) - faults,
           "hit_ratio": (len(refs) - faults) / len(refs), "trace": trace}
    log.info("%s frames=%d: %d faults / %d refs", name, frames, faults, len(refs))
    return res


def fifo(refs, frames):
    _check(refs, frames)
    mem, faults, trace = deque(), 0, []
    for r in refs:
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) == frames:
                mem.popleft()
            mem.append(r)
        trace.append((r, list(mem), fault))
    return _result("FIFO", refs, frames, faults, trace)


def lru(refs, frames):
    _check(refs, frames)
    mem, faults, trace = [], 0, []          # most recently used at the end
    for r in refs:
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) == frames:
                mem.pop(0)
        else:
            mem.remove(r)
        mem.append(r)
        trace.append((r, list(mem), fault))
    return _result("LRU", refs, frames, faults, trace)


def optimal(refs, frames):
    _check(refs, frames)
    mem, faults, trace = [], 0, []
    for i, r in enumerate(refs):
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) == frames:
                def next_use(page, i=i):
                    try:
                        return refs.index(page, i + 1)
                    except ValueError:
                        return float("inf")
                mem.remove(max(mem, key=next_use))
            mem.append(r)
        trace.append((r, list(mem), fault))
    return _result("Optimal", refs, frames, faults, trace)


def run_all(refs, frames):
    return [fifo(refs, frames), lru(refs, frames), optimal(refs, frames)]


def sweep(refs, max_frames):
    """Faults for each algorithm with 1..max_frames frames."""
    out = {"FIFO": [], "LRU": [], "Optimal": []}
    for f in range(1, max_frames + 1):
        for res in run_all(refs, f):
            out[res["algorithm"]].append(res["faults"])
    return out
