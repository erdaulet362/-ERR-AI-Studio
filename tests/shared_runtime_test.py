import tempfile
import unittest
from pathlib import Path
from shared_core.runtime import heavy_job, ResourceBlocked, tool_inventory

class RuntimeTest(unittest.TestCase):
    def test_exclusion_and_release(self):
        with tempfile.TemporaryDirectory() as d:
            lock = Path(d) / "heavy.lock"
            with heavy_job(lock, d, 0):
                with self.assertRaises(ResourceBlocked):
                    with heavy_job(lock, d, 0):
                        pass
            self.assertFalse(lock.exists())
            with heavy_job(lock, d, 0):
                pass

    def test_exception_release(self):
        with tempfile.TemporaryDirectory() as d:
            lock = Path(d) / "heavy.lock"
            with self.assertRaises(ValueError):
                with heavy_job(lock, d, 0):
                    raise ValueError("test")
            self.assertFalse(lock.exists())

    def test_disk_gate(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ResourceBlocked):
                with heavy_job(Path(d) / "lock", d, 10**30):
                    pass

    def test_inventory(self):
        self.assertIn("ffmpeg", tool_inventory())
