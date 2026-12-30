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
            key = "available_bytes" if sys.platform == "win32" else "free_bytes"
            self.assertTrue(0 <= data[key] <= data["total_bytes"])
            self.assertGreaterEqual(data["disk_free_bytes"], 0)
            self.assertTrue(0 <= data["cpu_percent"] <= 100)
            if data["swap_used_bytes"] is not None:
                self.assertGreaterEqual(data["swap_used_bytes"], 0)
        self.assertIsNone(load.now(folder)["disk_free_bytes"])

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

    def test_available_is_separate_from_free(self):
        with patch.object(load.sys, "platform", "linux"), patch.object(load, "_busy"), patch.object(load, "_linux_heat"):
            with patch.object(Path, "read_text", return_value="MemTotal: 99 kB\nMemFree: 9 kB\nMemAvailable: 45 kB"):
                data = load.now()
                self.assertEqual((data["free_bytes"], data["available_bytes"]), (9 * 1024, 45 * 1024))
            with patch.object(Path, "read_text", return_value="MemFree: 9 kB"):
                self.assertIsNone(load.now()["available_bytes"])
        with patch.object(load, "_mac_stats", return_value=[9]), patch.object(load, "_sysctl", return_value=None), \
                patch.object(os, "sysconf", return_value=4096, create=True):
            self.assertEqual(load._mac_memory(), (9 * 4096, None, None, None))

    def test_windows_available_physical_is_not_free(self):
        def sample(status):
            status[1], status[2] = 9000, 4000
            return 1

        with patch.object(load.c, "windll", create=True) as api, patch.object(load, "_win_swap", return_value=10):
            api.kernel32.GlobalMemoryStatusEx.side_effect = sample
            self.assertEqual(load._win_memory(), (None, 9000, 10, 4000))

    def test_windows_reused_parent_pid_excludes_entire_older_branch(self):
        rows = {4: (1, None, None), 5: (4, None, None), 6: (5, None, None), 7: (4, None, None)}
        usage = {4: (10, 1, 100), 5: (80, 8, 99), 7: (20, 2, 101)}
        with patch.object(load.sys, "platform", "win32"), patch.object(load, "_rows", return_value=rows), \
                patch.object(load, "_win_usage", side_effect=usage.get):
            self.assertEqual(load.of(4), dict(processes=2, resident_bytes=30, cpu_seconds=3))
            usage[7] = (None, None, None)
            self.assertIsNone(load.of(4)["resident_bytes"])
