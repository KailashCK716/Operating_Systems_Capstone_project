# MiniOS Simulator

An integrated **Python + Bash** application that simulates four operating-system
resource-management functions on shared datasets and compares the algorithms with
tables and charts.

| Module | Algorithms | Metrics |
|---|---|---|
| CPU scheduling | FCFS, SJF, Priority (non-preemptive), Round Robin | avg waiting time, avg turnaround time, throughput, CPU utilisation |
| Memory management | FIFO, LRU, Optimal page replacement | page faults, hits, hit ratio, faults vs. frame count |
| Deadlock avoidance | Banker's algorithm (safety check + resource request) | safe/unsafe, safe sequence, grant/deny reason |
| Storage | FCFS, SSTF, SCAN, C-SCAN disk scheduling | total head movement, average seek per request |

Cross-cutting: input validation, exception handling, activity logging
(`logs/activity.log`), CSV tables and PNG charts (`output/`).

## Requirements
- Ubuntu (tested in WSL) or any Linux/macOS shell with Bash
- Python 3.8+
- matplotlib (`sudo apt install python3-matplotlib` or `pip install matplotlib`)

## How to run
```bash
cd miniOS
bash run.sh                 # interactive menu
bash run.sh --batch         # run every module on every dataset (no prompts)
bash scripts/batch_run.sh   # batch run + saves output/batch_trace.txt + archives results
python3 -m unittest -v tests.test_all    # 34 unit tests
bash scripts/gen_data.sh 10 7            # new random dataset: 10 processes, seed 7
```
Optional flags: `--data <folder> --quantum <n> --frames <n>`.

## Menu
```
1. CPU scheduling        5. Run full comparison (all modules, all datasets)
2. Memory management     6. Host system snapshot (Bash: uptime, free, ps)
3. Deadlock (Banker's)   7. View activity log
4. Disk scheduling       8. Archive results (Bash script)
0. Exit
```

## How Python and Bash work together
- `run.sh` checks the environment, creates folders and launches `main.py`.
- `scripts/gen_data.sh` generates reproducible random datasets (fixed seed) that the Python modules consume.
- `scripts/batch_run.sh` drives `main.py --batch`, captures the trace with `tee`, then calls the archiver.
- `scripts/archive_results.sh` packs `logs/` and `output/` into a time-stamped `.tar.gz`.
- `main.py` calls Bash through `subprocess` for the host snapshot and the archive option.

## Project structure
```
miniOS/
├── run.sh  main.py  README.md  report.md
├── modules/        scheduler.py memory.py deadlock.py storage.py reporter.py utils.py
├── scripts/        gen_data.sh batch_run.sh archive_results.sh
├── data/           sample inputs (see formats below)
├── tests/          test_all.py
├── output/         generated tables, charts, traces, summary.md
├── logs/           activity.log
└── screenshots/    add your own (see screenshots/README.md)
```

## Input formats
- **Processes** `data/processes_*.csv`: header `pid,arrival,burst,priority` (lower priority number = higher priority)
- **Page references** `data/pages_*.txt`: whitespace- or comma-separated integers
- **Banker's** `data/banker_*.json`: `{"available": [...], "max": [[...]], "allocation": [[...]]}`
- **Disk** `data/disk_*.json`: `{"head": 53, "disk_size": 200, "direction": "up", "requests": [...]}`

Drop any new file following the `processes_*`, `pages_*`, `banker_*` or `disk_*` naming and it appears in the menu automatically.

## Evidence included in `output/`
`batch_trace.txt` (full batch run), `interactive_session_trace.txt` (menu session including invalid input),
`test_results.txt` (34 passing tests), `error_handling_demo.txt`, `summary.md`, plus CSV tables and PNG charts per dataset.

## Known limitations
Scheduling is non-preemptive except Round Robin (no SRTF); memory simulation covers page replacement only
(no segmentation or contiguous-fit allocation); disk SCAN/C-SCAN travel to the physical disk edge.
