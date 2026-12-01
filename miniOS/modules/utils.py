"""Shared helpers: paths, logging, data classes, input loading and validation."""
import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA_DIR = BASE / "data"
OUT_DIR = BASE / "output"
LOG_DIR = BASE / "logs"

log = logging.getLogger("miniOS")


class ValidationError(Exception):
    """Raised when user input or a data file is invalid."""


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0


def setup_logging():
    """Configure the activity log once (logs/activity.log)."""
    LOG_DIR.mkdir(exist_ok=True)
    OUT_DIR.mkdir(exist_ok=True)
    if not log.handlers:
        handler = logging.FileHandler(LOG_DIR / "activity.log")
        handler.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
    return log


def _to_int(value, field):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"'{field}' must be an integer, got {value!r}")


def _check_file(path):
    path = Path(path)
    if not path.is_file():
        raise ValidationError(f"File not found: {path}")
    return path


# ---------------------------------------------------------------- loaders
def load_processes(path):
    """CSV with header: pid,arrival,burst,priority -> list[Process]."""
    path = _check_file(path)
    procs, seen = [], set()
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        needed = {"pid", "arrival", "burst"}
        if not reader.fieldnames or not needed.issubset(reader.fieldnames):
            raise ValidationError("CSV needs columns: pid,arrival,burst[,priority]")
        for n, row in enumerate(reader, start=2):
            pid = (row["pid"] or "").strip()
            if not pid:
                raise ValidationError(f"Line {n}: empty pid")
            if pid in seen:
                raise ValidationError(f"Line {n}: duplicate pid {pid}")
            seen.add(pid)
            arrival = _to_int(row["arrival"], "arrival")
            burst = _to_int(row["burst"], "burst")
            prio = _to_int(row.get("priority") or 0, "priority")
            if arrival < 0:
                raise ValidationError(f"Line {n}: arrival must be >= 0")
            if burst <= 0:
                raise ValidationError(f"Line {n}: burst must be > 0")
            procs.append(Process(pid, arrival, burst, prio))
    if not procs:
        raise ValidationError("No processes found in file")
    log.info("Loaded %d processes from %s", len(procs), path.name)
    return procs


def load_pages(path):
    """Whitespace/comma separated page reference string -> list[int]."""
    path = _check_file(path)
    text = Path(path).read_text().replace(",", " ").split()
    if not text:
        raise ValidationError("Reference string is empty")
    pages = [_to_int(t, "page") for t in text]
    if any(p < 0 for p in pages):
        raise ValidationError("Page numbers must be >= 0")
    log.info("Loaded reference string (%d refs) from %s", len(pages), path.name)
    return pages


def load_banker(path):
    """JSON {available, max, allocation} -> validated dict."""
    path = _check_file(path)
    try:
        data = json.loads(Path(path).read_text())
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON: {exc}")
    for key in ("available", "max", "allocation"):
        if key not in data:
            raise ValidationError(f"Missing key '{key}'")
    avail, mx, alloc = data["available"], data["max"], data["allocation"]
    m = len(avail)
    if m == 0 or len(mx) == 0 or len(mx) != len(alloc):
        raise ValidationError("max and allocation must have the same, non-zero rows")
    for name, matrix in (("max", mx), ("allocation", alloc)):
        if any(len(row) != m for row in matrix):
            raise ValidationError(f"Every row of '{name}' needs {m} columns")
    for row in [avail] + mx + alloc:
        if any((not isinstance(v, int)) or v < 0 for v in row):
            raise ValidationError("All values must be non-negative integers")
    for i in range(len(mx)):
        if any(alloc[i][j] > mx[i][j] for j in range(m)):
            raise ValidationError(f"P{i}: allocation exceeds max claim")
    log.info("Loaded Banker's data (%d processes, %d resources) from %s",
             len(mx), m, path.name)
    return {"available": avail, "max": mx, "allocation": alloc}


def load_disk(path):
    """JSON {head, disk_size, direction, requests} -> validated dict."""
    path = _check_file(path)
    try:
        d = json.loads(Path(path).read_text())
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON: {exc}")
    for key in ("head", "disk_size", "requests"):
        if key not in d:
            raise ValidationError(f"Missing key '{key}'")
    d.setdefault("direction", "up")
    if d["direction"] not in ("up", "down"):
        raise ValidationError("direction must be 'up' or 'down'")
    if not isinstance(d["disk_size"], int) or d["disk_size"] <= 1:
        raise ValidationError("disk_size must be an integer > 1")
    if not isinstance(d["head"], int) or not 0 <= d["head"] < d["disk_size"]:
        raise ValidationError("head must be inside the disk")
    if not d["requests"]:
        raise ValidationError("requests list is empty")
    if any((not isinstance(r, int)) or not 0 <= r < d["disk_size"]
           for r in d["requests"]):
        raise ValidationError("every request must be an integer track inside the disk")
    log.info("Loaded disk data (%d requests) from %s", len(d["requests"]), path.name)
    return d


# ------------------------------------------------------------ menu input
def ask_int(prompt, minimum=None, default=None):
    """Keep asking until a valid integer is typed."""
    while True:
        raw = input(prompt).strip()
        if raw == "" and default is not None:
            return default
        try:
            value = int(raw)
        except ValueError:
            print("  ! Please enter a whole number.")
            log.warning("Invalid menu input: %r", raw)
            continue
        if minimum is not None and value < minimum:
            print(f"  ! Value must be >= {minimum}.")
            continue
        return value


def pick_file(pattern, label):
    """List data files matching pattern and let the user choose one."""
    files = sorted(DATA_DIR.glob(pattern))
    if not files:
        raise ValidationError(f"No {label} files in {DATA_DIR}")
    print(f"\nAvailable {label} files:")
    for i, f in enumerate(files, 1):
        print(f"  {i}. {f.name}")
    choice = ask_int("Choose file number (or press Enter for 1): ", 1, 1)
    if choice > len(files):
        raise ValidationError("File number out of range")
    return files[choice - 1]
