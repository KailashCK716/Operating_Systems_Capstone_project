# Screenshots to capture (take these yourself in WSL)

The assignment needs real screenshots of your own run. Run `bash run.sh` and capture:

1. Main menu
2. CPU scheduling output (tables + Gantt line + comparison table)
3. Memory page-replacement trace and comparison table
4. Banker's algorithm: safe sequence, then a granted request
5. Banker's algorithm on `banker_unsafe.json` (UNSAFE result)
6. Disk scheduling paths and comparison table
7. Error handling: an invalid menu option, a non-numeric quantum, a file number out of range
8. `bash scripts/batch_run.sh` finishing with "Archive created"
9. `python3 -m unittest -v tests.test_all` ending in OK
10. The charts in `output/` (scheduling_convoy.png, memory_textbook_sweep.png, disk_classic_paths.png)
11. `logs/activity.log` contents

Save them in this folder as 01_menu.png, 02_scheduling.png, ... and reference them in the report.
