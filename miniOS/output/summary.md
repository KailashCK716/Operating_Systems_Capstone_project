# MiniOS batch summary


## CPU scheduling

- `processes_convoy.csv`: best average waiting time = **RR(q=3)** (7.40)
- `processes_random.csv`: best average waiting time = **SJF** (19.50)
- `processes_small.csv`: best average waiting time = **SJF** (5.25)

## Memory management

- `pages_belady.txt`: fewest page faults = **Optimal** (7 with 3 frames)
- `pages_random.txt`: fewest page faults = **Optimal** (13 with 3 frames)
- `pages_textbook.txt`: fewest page faults = **Optimal** (9 with 3 frames)

## Deadlock (Banker's)

- `banker_safe.json`: SAFE, sequence P1 -> P3 -> P4 -> P0 -> P2
- `banker_unsafe.json`: UNSAFE, stuck: P0, P1, P2, P3

## Disk scheduling

- `disk_classic.json`: least head movement = **SSTF** (236 tracks)
- `disk_heavy.json`: least head movement = **SSTF** (344 tracks)
