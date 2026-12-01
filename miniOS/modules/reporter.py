"""Reporting: text tables, CSV export and labelled matplotlib charts."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                      # works without a display (WSL)
import matplotlib.pyplot as plt

from .utils import OUT_DIR, log


def format_table(headers, rows, title=None):
    """Return a fixed-width text table."""
    cells = [[str(c) for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in cells)) for i, h in enumerate(headers)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    fmt = lambda r: "| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |"
    out = [title] if title else []
    out += [line, fmt(headers), line] + [fmt(r) for r in cells] + [line]
    return "\n".join(out)


def save_csv(name, headers, rows):
    path = OUT_DIR / name
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)
    log.info("Saved table %s", path.name)
    return path


def _finish(fig, name):
    path = OUT_DIR / name
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    log.info("Saved chart %s", path.name)
    return path


def bar_chart(name, labels, series, title, ylabel):
    """Grouped bar chart. series = {legend_name: [values per label]}."""
    fig, ax = plt.subplots(figsize=(7, 4))
    k = len(series)
    width = 0.8 / k
    for j, (sname, vals) in enumerate(series.items()):
        xs = [i + j * width - 0.4 + width / 2 for i in range(len(labels))]
        bars = ax.bar(xs, vals, width, label=sname)
        ax.bar_label(bars, fmt="%.1f", fontsize=7)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels)
    top = max(max(v) for v in series.values())
    ax.set_ylim(0, top * 1.25 if top else 1)   # headroom so legend never hides bars
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    return _finish(fig, name)


def line_chart(name, x, series, title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(7, 4))
    for sname, vals in series.items():
        ax.plot(x, vals, marker="o", label=sname)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_xticks(list(x))
    ax.legend()
    ax.grid(alpha=0.3)
    return _finish(fig, name)


def gantt_chart(name, result, title=None):
    gantt = result["gantt"]
    pids = sorted({g[0] for g in gantt})
    fig, ax = plt.subplots(figsize=(8, 0.6 * len(pids) + 1.5))
    for row, pid in enumerate(pids):
        segs = [(s, e - s) for p, s, e in gantt if p == pid]
        ax.broken_barh(segs, (row - 0.35, 0.7))
    ax.set_yticks(range(len(pids)))
    ax.set_yticklabels(pids)
    ax.set_xlabel("Time units")
    ax.set_title(title or f"Gantt chart - {result['algorithm']}")
    ax.grid(axis="x", alpha=0.3)
    return _finish(fig, name)


def disk_path_chart(name, results, title):
    fig, ax = plt.subplots(figsize=(7, 4))
    for res in results:
        ax.plot(res["path"], range(len(res["path"])), marker=".",
                label=f"{res['algorithm']} ({res['total_movement']})")
    ax.set_xlabel("Track number")
    ax.set_ylabel("Service step")
    ax.invert_yaxis()
    ax.set_title(title)
    ax.legend()
    ax.grid(alpha=0.3)
    return _finish(fig, name)
