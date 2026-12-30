import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from broots import load


CHILD = """
import sys
print("ready", flush=True)
sys.stdin.readline()
block = bytearray(32 * 1024 * 1024)
for i in range(0, len(block), 4096):
    block[i] = 1
print("allocated", flush=True)
sys.stdin.readline()
"""


class LoadTest(unittest.TestCase):
    def test_system_observations(self):
        with tempfile.TemporaryDirectory() as folder:
            data = load.now(folder)
            self.assertGreater(data["total_bytes"], 0)
            self.assertTrue(0 <= data["free_bytes"] <= data["total_bytes"])
            self.assertGreaterEqual(data["disk_free_bytes"], 0)
            if data["cpu_percent"] is not None:
                self.assertTrue(0 <= data["cpu_percent"] <= 100)
            if data["swap_used_bytes"] is not None:
                self.assertGreaterEqual(data["swap_used_bytes"], 0)
        self.assertIsNone(load.now(folder)["disk_free_bytes"])

    @patch.object(load.time, "sleep")
    def test_cached_cpu_sample_eventually_moves(self, sleep):
        readings = iter([(100, 20)] * 20 + [(120, 25)])
        self.assertEqual(load._busy(lambda: next(readings)), 75)
        self.assertEqual(sleep.call_count, 20)

    @patch.object(load.time, "sleep")
    def test_frozen_cpu_sample_stays_unknown_and_wait_is_bounded(self, sleep):
        self.assertIsNone(load._busy(lambda: (100, 20)))
        self.assertAlmostEqual(sum(call.args[0] for call in sleep.call_args_list), 1.5)

    @patch.object(load.time, "sleep")
    def test_moving_cpu_needs_no_extra_wait(self, sleep):
        readings = iter([(100, 20), (110, 30)])
        self.assertEqual(load._busy(lambda: next(readings)), 0)
        sleep.assert_called_once_with(0.1)

    def test_resident_memory_includes_a_live_child(self):
        with subprocess.Popen([sys.executable, "-I", "-c", CHILD], text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            try:
                self.assertEqual("ready", child.stdout.readline().strip())
                before = load.of(child.pid)
                child.stdin.write("allocate\n")
                child.stdin.flush()
                self.assertEqual("allocated", child.stdout.readline().strip())
                after = load.of(child.pid)
                # Allow 8 MiB for allocator reuse, paging and working-set changes.
                self.assertAlmostEqual(after["resident_bytes"] - before["resident_bytes"], 32 << 20, delta=8 << 20)
                self.assertGreaterEqual(after["cpu_seconds"], before["cpu_seconds"])
                family = load.of(os.getpid())
                self.assertGreaterEqual(family["processes"], 2)
                self.assertGreaterEqual(family["resident_bytes"], after["resident_bytes"])
                self.assertGreaterEqual(family["cpu_seconds"], after["cpu_seconds"])
            finally:
                child.stdin.close()
        self.assertIsNone(load.of(child.pid))

    def test_unavailable_readings_are_not_zeroes(self):
        with patch.object(load, "_rows", side_effect=PermissionError):
            self.assertIsNone(load.of(os.getpid()))
        with patch.object(load.sys, "platform", "unknown"):
            data = load.now(Path.cwd())
            self.assertIsNone(data["free_bytes"])
            self.assertIsNone(data["cpu_percent"])
            self.assertIsNone(data["temperature_c"])

    def test_grandchildren_and_inaccessible_children(self):
        rows = {4: (1, 10, 0.5), 5: (4, 20, 1.0), 6: (5, None, 0.25), 7: (1, 1000, 10)}
        with patch.object(load, "_rows", return_value=rows), patch.object(load.sys, "platform", "linux"):
            self.assertEqual({"processes": 3, "resident_bytes": None, "cpu_seconds": 1.75}, load.of(4))
