"""Storage: disk scheduling (FCFS, SSTF, SCAN, C-SCAN)."""
from .utils import ValidationError, log


def _result(name, path, requests):
    total = sum(abs(a - b) for a, b in zip(path, path[1:]))
    res = {"algorithm": name, "path": path, "total_movement": total,
           "avg_seek": total / len(requests), "requests": len(requests)}
    log.info("%s: total head movement = %d", name, total)
    return res


def fcfs(head, requests, disk_size=None, direction="up"):
    return _result("FCFS", [head] + list(requests), requests)


def sstf(head, requests, disk_size=None, direction="up"):
    pending, pos, path = list(requests), head, [head]
    while pending:
        nxt = min(pending, key=lambda r: (abs(r - pos), r))
        pending.remove(nxt)
        path.append(nxt)
        pos = nxt
    return _result("SSTF", path, requests)


def scan(head, requests, disk_size, direction="up"):
    end = disk_size - 1
    up = sorted(r for r in requests if r >= head)
    down = sorted((r for r in requests if r < head), reverse=True)
    path = [head]
    if direction == "up":
        path += up
        if down:
            if not up or up[-1] != end:
                path.append(end)
            path += down
    else:
        down = sorted((r for r in requests if r <= head), reverse=True)
        up = sorted(r for r in requests if r > head)
        path += down
        if up:
            if not down or down[-1] != 0:
                path.append(0)
            path += up
    return _result("SCAN", path, requests)


def cscan(head, requests, disk_size, direction="up"):
    end = disk_size - 1
    path = [head]
    if direction == "up":
        up = sorted(r for r in requests if r >= head)
        low = sorted(r for r in requests if r < head)
        path += up
        if low:
            if not up or up[-1] != end:
                path.append(end)
            path.append(0)
            path += low
    else:
        down = sorted((r for r in requests if r <= head), reverse=True)
        high = sorted((r for r in requests if r > head), reverse=True)
        path += down
        if high:
            if not down or down[-1] != 0:
                path.append(0)
            path.append(end)
            path += high
    return _result("C-SCAN", path, requests)


def run_all(head, requests, disk_size, direction="up"):
    if not requests:
        raise ValidationError("No disk requests supplied")
    return [f(head, requests, disk_size, direction) for f in (fcfs, sstf, scan, cscan)]
