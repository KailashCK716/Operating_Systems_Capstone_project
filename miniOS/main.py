#!/usr/bin/env python3
"""MiniOS Simulator - integrated OS resource-management simulator.

Interactive:  python3 main.py
Batch mode :  python3 main.py --batch [--data data] [--quantum 3] [--frames 3]
"""
import argparse
import subprocess
import sys
from pathlib import Path

from modules import deadlock, memory, reporter, scheduler, storage
from modules.utils import (BASE, DATA_DIR, OUT_DIR, ValidationError, ask_int,
                           load_banker, load_disk, load_pages, load_processes,
                           log, pick_file, setup_logging)

SEP = "=" * 64


# ================================================================ scheduling
def show_scheduling(procs, quantum, tag, save=True):
    results = scheduler.run_all(procs, quantum)
    for r in results:
        rows = [(x["pid"], x["arrival"], x["burst"], x["finish"], x["tat"], x["wt"])
                for x in r["rows"]]
        print(reporter.format_table(
            ["PID", "Arrival", "Burst", "Finish", "TAT", "WT"], rows,
            title=f"\n--- {r['algorithm']} ---"))
        print("Gantt:", " ".join(f"[{p} {s}-{e}]" for p, s, e in r["gantt"]))
    headers = ["Algorithm", "Avg WT", "Avg TAT", "Throughput", "CPU util %"]
    rows = [(r["algorithm"], f"{r['avg_wt']:.2f}", f"{r['avg_tat']:.2f}",
             f"{r['throughput']:.3f}", f"{r['cpu_util']:.1f}") for r in results]
    print(reporter.format_table(headers, rows, title="\n=== Scheduling comparison ==="))
    best = min(results, key=lambda r: r["avg_wt"])
    print(f"Lowest average waiting time: {best['algorithm']} ({best['avg_wt']:.2f})")
    if save:
        reporter.save_csv(f"scheduling_{tag}.csv", headers, rows)
        reporter.bar_chart(f"scheduling_{tag}.png", [r["algorithm"] for r in results],
                           {"Avg waiting time": [r["avg_wt"] for r in results],
                            "Avg turnaround time": [r["avg_tat"] for r in results]},
                           f"CPU scheduling comparison ({tag})", "Time units")
        reporter.gantt_chart(f"gantt_{tag}_{best['algorithm'].split('(')[0].lower()}.png",
                             best, f"Gantt - {best['algorithm']} ({tag})")
        print(f"Saved charts/tables to {OUT_DIR}")
    return results


def menu_scheduling():
    path = pick_file("processes_*.csv", "process dataset")
    quantum = ask_int("Round Robin time quantum [3]: ", 1, 3)
    procs = load_processes(path)
    show_scheduling(procs, quantum, path.stem.replace("processes_", ""))


# ================================================================== memory
def show_memory(refs, frames, tag, save=True, trace=True):
    results = memory.run_all(refs, frames)
    headers = ["Algorithm", "Frames", "Refs", "Faults", "Hits", "Hit ratio"]
    rows = [(r["algorithm"], r["frames"], r["refs"], r["faults"], r["hits"],
             f"{r['hit_ratio']:.2%}") for r in results]
    if trace:
        for r in results:
            print(f"\n--- {r['algorithm']} trace (frames={frames}) ---")
            for page, state, fault in r["trace"]:
                print(f"  ref {page:>3} -> {str(state):<20} {'FAULT' if fault else 'hit'}")
    print(reporter.format_table(headers, rows, title="\n=== Page replacement comparison ==="))
    if save:
        reporter.save_csv(f"memory_{tag}_f{frames}.csv", headers, rows)
        reporter.bar_chart(f"memory_{tag}_f{frames}.png", [r["algorithm"] for r in results],
                           {"Page faults": [r["faults"] for r in results]},
                           f"Page faults, {frames} frames ({tag})", "Faults")
        sweep = memory.sweep(refs, 7)
        reporter.line_chart(f"memory_{tag}_sweep.png", range(1, 8), sweep,
                            f"Faults vs. frame count ({tag})", "Frames", "Page faults")
        print(f"Saved charts/tables to {OUT_DIR}")
    return results


def menu_memory():
    path = pick_file("pages_*.txt", "reference string")
    frames = ask_int("Number of frames [3]: ", 1, 3)
    refs = load_pages(path)
    show_memory(refs, frames, path.stem.replace("pages_", ""))


# ================================================================ deadlock
def show_banker(data, tag):
    res = deadlock.is_safe(data["available"], data["max"], data["allocation"])
    print(reporter.format_table(
        ["Process"] + [f"Need R{j}" for j in range(len(data['available']))],
        [(f"P{i}", *row) for i, row in enumerate(res["need"])],
        title="\n--- Need matrix (Max - Allocation) ---"))
    for s in res["steps"]:
        print("  ", s)
    if res["safe"]:
        print("RESULT: SAFE state. Safe sequence:", " -> ".join(res["sequence"]))
    else:
        print("RESULT: UNSAFE state. Processes that cannot finish:", ", ".join(res["stuck"]))
    return res


def menu_deadlock():
    path = pick_file("banker_*.json", "Banker's data")
    data = load_banker(path)
    show_banker(data, path.stem)
    if input("\nTry a resource request? (y/n): ").strip().lower() == "y":
        n, m = len(data["max"]), len(data["available"])
        pid = ask_int(f"Process number (0-{n - 1}): ", 0)
        req = [ask_int(f"  Request for R{j}: ", 0) for j in range(m)]
        out = deadlock.request_resources(pid, req, data["available"], data["max"],
                                         data["allocation"])
        print("RESULT:", out["reason"])
        if out["safety"] and out["safety"]["safe"]:
            print("Safe sequence after granting:", " -> ".join(out["safety"]["sequence"]))


# ================================================================= storage
def show_disk(d, tag, save=True):
    results = storage.run_all(d["head"], d["requests"], d["disk_size"], d["direction"])
    headers = ["Algorithm", "Total head movement", "Avg seek / request"]
    rows = [(r["algorithm"], r["total_movement"], f"{r['avg_seek']:.2f}") for r in results]
    for r in results:
        print(f"{r['algorithm']:<7} path: {' -> '.join(map(str, r['path']))}")
    print(reporter.format_table(headers, rows, title="\n=== Disk scheduling comparison ==="))
    best = min(results, key=lambda r: r["total_movement"])
    print(f"Least head movement: {best['algorithm']} ({best['total_movement']} tracks)")
    if save:
        reporter.save_csv(f"disk_{tag}.csv", headers, rows)
        reporter.bar_chart(f"disk_{tag}.png", [r["algorithm"] for r in results],
                           {"Total head movement": [r["total_movement"] for r in results]},
                           f"Disk scheduling ({tag})", "Tracks")
        reporter.disk_path_chart(f"disk_{tag}_paths.png", results,
                                 f"Head movement paths ({tag})")
        print(f"Saved charts/tables to {OUT_DIR}")
    return results


def menu_disk():
    path = pick_file("disk_*.json", "disk request")
    d = load_disk(path)
    show_disk(d, path.stem.replace("disk_", ""))


# ======================================================== integrated runs
def full_comparison(data_dir=DATA_DIR, quantum=3, frames=3):
    """Run every module on every dataset and write output/summary.md."""
    data_dir = Path(data_dir)
    summary = ["# MiniOS batch summary\n"]
    errors = 0

    def section(title, glob, loader, runner, line):
        nonlocal errors
        summary.append(f"\n## {title}\n")
        for path in sorted(data_dir.glob(glob)):
            print(f"\n{SEP}\n{title}: {path.name}\n{SEP}")
            try:
                best = runner(loader(path), path)
                summary.append(f"- `{path.name}`: {line(best)}")
            except ValidationError as exc:
                errors += 1
                print(f"  ! Skipped {path.name}: {exc}")
                log.error("Skipped %s: %s", path.name, exc)
                summary.append(f"- `{path.name}`: skipped ({exc})")

    section("CPU scheduling", "processes_*.csv", load_processes,
            lambda d, p: min(show_scheduling(d, quantum, p.stem.replace("processes_", "")),
                             key=lambda r: r["avg_wt"]),
            lambda b: f"best average waiting time = **{b['algorithm']}** ({b['avg_wt']:.2f})")
    section("Memory management", "pages_*.txt", load_pages,
            lambda d, p: min(show_memory(d, frames, p.stem.replace("pages_", ""),
                                         trace=False), key=lambda r: r["faults"]),
            lambda b: f"fewest page faults = **{b['algorithm']}** ({b['faults']} with {b['frames']} frames)")
    section("Deadlock (Banker's)", "banker_*.json", load_banker,
            lambda d, p: show_banker(d, p.stem),
            lambda r: ("SAFE, sequence " + " -> ".join(r["sequence"])) if r["safe"]
            else "UNSAFE, stuck: " + ", ".join(r["stuck"]))
    section("Disk scheduling", "disk_*.json", load_disk,
            lambda d, p: min(show_disk(d, p.stem.replace("disk_", "")),
                             key=lambda r: r["total_movement"]),
            lambda b: f"least head movement = **{b['algorithm']}** ({b['total_movement']} tracks)")
    (OUT_DIR / "summary.md").write_text("\n".join(summary) + "\n")
    print(f"\nSummary written to {OUT_DIR / 'summary.md'}")
    log.info("Full comparison finished with %d skipped file(s)", errors)


def system_snapshot():
    """Bash integration: capture real host stats via shell commands."""
    print("\n--- Host system snapshot (via Bash) ---")
    for cmd in ("uptime", "free -m", "ps -eo pid,comm,%cpu,%mem --sort=-%cpu | head -6"):
        print(f"$ {cmd}")
        try:
            out = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True,
                                 timeout=10, check=True)
            print(out.stdout)
        except (subprocess.SubprocessError, FileNotFoundError) as exc:
            print(f"  ! Command failed: {exc}")
            log.error("Snapshot command %r failed: %s", cmd, exc)


def archive_results():
    script = BASE / "scripts" / "archive_results.sh"
    try:
        out = subprocess.run(["bash", str(script)], capture_output=True, text=True,
                             check=True, cwd=BASE)
        print(out.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"  ! Archive failed: {exc}")
        log.error("Archive failed: %s", exc)


def view_log(lines=15):
    path = BASE / "logs" / "activity.log"
    if not path.exists():
        print("No log yet.")
        return
    print(f"\n--- last {lines} log lines ---")
    print("".join(path.read_text().splitlines(keepends=True)[-lines:]))


# ===================================================================== menu
MENU = """
==================== MiniOS Simulator ====================
 1. CPU scheduling        (FCFS, SJF, Priority, Round Robin)
 2. Memory management     (FIFO, LRU, Optimal page replacement)
 3. Deadlock avoidance    (Banker's algorithm)
 4. Disk scheduling       (FCFS, SSTF, SCAN, C-SCAN)
 5. Run full comparison   (all modules, all datasets)
 6. Host system snapshot  (Bash commands)
 7. View activity log
 8. Archive results       (Bash script)
 0. Exit
"""


def main_menu():
    actions = {"1": menu_scheduling, "2": menu_memory, "3": menu_deadlock,
               "4": menu_disk, "5": full_comparison, "6": system_snapshot,
               "7": view_log, "8": archive_results}
    while True:
        print(MENU)
        choice = input("Select an option: ").strip()
        if choice == "0":
            log.info("Session ended by user")
            print("Goodbye!")
            return
        action = actions.get(choice)
        if action is None:
            print("  ! Invalid option, please choose 0-8.")
            log.warning("Invalid menu choice: %r", choice)
            continue
        log.info("Menu option %s selected", choice)
        try:
            action()
        except ValidationError as exc:
            print(f"  ! Input error: {exc}")
            log.error("Validation error: %s", exc)
        except (KeyboardInterrupt, EOFError):
            print("\n  (cancelled)")
        except Exception as exc:                    # last-resort safety net
            print(f"  ! Unexpected error: {exc}")
            log.exception("Unexpected error in option %s", choice)


def parse_args():
    ap = argparse.ArgumentParser(description="MiniOS Simulator")
    ap.add_argument("--batch", action="store_true", help="run every module and exit")
    ap.add_argument("--data", default=str(DATA_DIR), help="dataset folder")
    ap.add_argument("--quantum", type=int, default=3, help="Round Robin quantum")
    ap.add_argument("--frames", type=int, default=3, help="memory frames")
    return ap.parse_args()


if __name__ == "__main__":
    setup_logging()
    args = parse_args()
    log.info("MiniOS started (batch=%s)", args.batch)
    try:
        if args.batch:
            full_comparison(args.data, args.quantum, args.frames)
        else:
            main_menu()
    except ValidationError as exc:
        print(f"Error: {exc}")
        log.error("Fatal validation error: %s", exc)
        sys.exit(1)
