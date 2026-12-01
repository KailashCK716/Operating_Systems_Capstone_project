"""Unit tests: valid, boundary and invalid inputs for every module."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import deadlock, memory, scheduler, storage
from modules.utils import (Process, ValidationError, load_banker, load_disk,
                           load_pages, load_processes)

TEXTBOOK_REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
DISK = [98, 183, 37, 122, 14, 124, 65, 67]


def tmp(text, suffix):
    f = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False)
    f.write(text); f.close()
    return f.name


class TestScheduler(unittest.TestCase):
    def setUp(self):
        self.p = [Process("P1", 0, 5, 2), Process("P2", 1, 3, 1),
                  Process("P3", 2, 8, 4), Process("P4", 3, 6, 3)]

    def test_fcfs_valid(self):
        r = scheduler.fcfs(self.p)
        self.assertAlmostEqual(r["avg_wt"], 5.75)   # (0+4+6+13)/4
        self.assertEqual([g[0] for g in r["gantt"]], ["P1", "P2", "P3", "P4"])

    def test_sjf_beats_fcfs_on_waiting(self):
        self.assertLessEqual(scheduler.sjf(self.p)["avg_wt"], scheduler.fcfs(self.p)["avg_wt"])

    def test_priority_order(self):
        order = [g[0] for g in scheduler.priority(self.p)["gantt"]]
        self.assertEqual(order, ["P1", "P2", "P4", "P3"])

    def test_round_robin_finishes_everyone(self):
        r = scheduler.round_robin(self.p, 2)
        self.assertEqual(len(r["rows"]), 4)
        self.assertEqual(sum(e - s for _, s, e in r["gantt"]), 22)

    def test_boundary_single_process(self):
        r = scheduler.fcfs([Process("P1", 0, 1)])
        self.assertEqual(r["avg_wt"], 0)

    def test_boundary_idle_gap(self):
        r = scheduler.fcfs([Process("A", 0, 2), Process("B", 10, 2)])
        self.assertEqual(r["gantt"][1], ("B", 10, 12))

    def test_invalid_quantum(self):
        with self.assertRaises(ValidationError):
            scheduler.round_robin(self.p, 0)

    def test_invalid_empty(self):
        with self.assertRaises(ValidationError):
            scheduler.fcfs([])


class TestMemory(unittest.TestCase):
    def test_textbook_values(self):
        self.assertEqual(memory.fifo(TEXTBOOK_REFS, 3)["faults"], 15)
        self.assertEqual(memory.lru(TEXTBOOK_REFS, 3)["faults"], 12)
        self.assertEqual(memory.optimal(TEXTBOOK_REFS, 3)["faults"], 9)

    def test_beladys_anomaly(self):
        self.assertEqual(memory.fifo(BELADY, 3)["faults"], 9)
        self.assertEqual(memory.fifo(BELADY, 4)["faults"], 10)

    def test_optimal_is_lower_bound(self):
        for f in range(1, 6):
            self.assertLessEqual(memory.optimal(TEXTBOOK_REFS, f)["faults"],
                                 memory.lru(TEXTBOOK_REFS, f)["faults"])

    def test_boundary_one_frame(self):
        self.assertEqual(memory.lru([1, 1, 1], 1)["faults"], 1)

    def test_invalid_zero_frames(self):
        with self.assertRaises(ValidationError):
            memory.fifo([1, 2], 0)

    def test_invalid_empty_refs(self):
        with self.assertRaises(ValidationError):
            memory.lru([], 3)


class TestDeadlock(unittest.TestCase):
    AV = [3, 3, 2]
    MX = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
    AL = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]

    def test_safe_state(self):
        r = deadlock.is_safe(self.AV, self.MX, self.AL)
        self.assertTrue(r["safe"])
        self.assertEqual(len(r["sequence"]), 5)

    def test_unsafe_state(self):
        r = deadlock.is_safe([0, 0, 0], [[3, 2, 2], [6, 1, 3], [3, 1, 4], [4, 2, 2]],
                             [[1, 0, 0], [5, 1, 1], [2, 1, 1], [0, 0, 2]])
        self.assertFalse(r["safe"])

    def test_request_granted(self):
        self.assertTrue(deadlock.request_resources(1, [1, 0, 2], self.AV, self.MX, self.AL)["granted"])

    # Textbook state after P1's request (1,0,2) has been granted
    AV2 = [2, 3, 0]
    AL2 = [[0, 1, 0], [3, 0, 2], [3, 0, 2], [2, 1, 1], [0, 0, 2]]

    def test_request_must_wait(self):
        r = deadlock.request_resources(4, [3, 3, 0], self.AV2, self.MX, self.AL2)
        self.assertFalse(r["granted"]); self.assertIn("wait", r["reason"])

    def test_request_unsafe_denied(self):
        r = deadlock.request_resources(0, [0, 2, 0], self.AV2, self.MX, self.AL2)
        self.assertFalse(r["granted"]); self.assertIn("UNSAFE", r["reason"])

    def test_request_exceeds_claim(self):
        r = deadlock.request_resources(1, [9, 9, 9], self.AV, self.MX, self.AL)
        self.assertFalse(r["granted"]); self.assertIn("maximum", r["reason"])

    def test_invalid_process_id(self):
        with self.assertRaises(ValidationError):
            deadlock.request_resources(99, [0, 0, 0], self.AV, self.MX, self.AL)


class TestStorage(unittest.TestCase):
    def test_classic_totals(self):
        res = {r["algorithm"]: r["total_movement"] for r in storage.run_all(53, DISK, 200)}
        self.assertEqual(res["FCFS"], 640)
        self.assertEqual(res["SSTF"], 236)
        self.assertEqual(res["SCAN"], 331)
        self.assertEqual(res["C-SCAN"], 382)

    def test_boundary_single_request(self):
        self.assertEqual(storage.sstf(10, [10], 50)["total_movement"], 0)

    def test_invalid_empty(self):
        with self.assertRaises(ValidationError):
            storage.run_all(10, [], 50)


class TestLoaders(unittest.TestCase):
    def test_valid_csv(self):
        p = load_processes(tmp("pid,arrival,burst,priority\nA,0,3,1\n", ".csv"))
        self.assertEqual(p[0].burst, 3)

    def test_missing_file(self):
        with self.assertRaises(ValidationError):
            load_processes("no_such_file.csv")

    def test_negative_burst(self):
        with self.assertRaises(ValidationError):
            load_processes(tmp("pid,arrival,burst\nA,0,-3\n", ".csv"))

    def test_non_numeric(self):
        with self.assertRaises(ValidationError):
            load_processes(tmp("pid,arrival,burst\nA,zero,3\n", ".csv"))

    def test_duplicate_pid(self):
        with self.assertRaises(ValidationError):
            load_processes(tmp("pid,arrival,burst\nA,0,3\nA,1,2\n", ".csv"))

    def test_bad_header(self):
        with self.assertRaises(ValidationError):
            load_processes(tmp("name,time\nA,1\n", ".csv"))

    def test_bad_pages(self):
        with self.assertRaises(ValidationError):
            load_pages(tmp("1 2 x 4", ".txt"))

    def test_banker_alloc_exceeds_max(self):
        bad = json.dumps({"available": [1], "max": [[1]], "allocation": [[2]]})
        with self.assertRaises(ValidationError):
            load_banker(tmp(bad, ".json"))

    def test_banker_bad_json(self):
        with self.assertRaises(ValidationError):
            load_banker(tmp("{not json", ".json"))

    def test_disk_request_outside_disk(self):
        bad = json.dumps({"head": 5, "disk_size": 10, "requests": [99]})
        with self.assertRaises(ValidationError):
            load_disk(tmp(bad, ".json"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
