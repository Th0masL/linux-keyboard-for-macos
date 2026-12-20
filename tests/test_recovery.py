"""Recover only from an intact backup and preserve unrelated files."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        with patch.object(Path, "home", return_value=home):
            tool = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/manage-recovery"))
        self.tool = tool["restore"].__globals__
        self.backup = tool["LAST"]
        self.a, self.b, self.other = tool["FILES"][:3]
        for path in (self.a, self.b, self.other):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"old")
        output = io.StringIO()
        redirect = contextlib.redirect_stdout(output)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        tool["begin"]()
        self.a.write_bytes(b"new")
        self.b.unlink()
        tool["finish"](output.getvalue().strip())

    def test_backup_integrity(self):
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o600)
        record = json.loads(self.backup.read_bytes())
        self.assertEqual(len(record[1]["before"]), 2)
        record[1]["before"]["../../other"] = None
        record[0] = self.tool["digest"](record[1])
        self.backup.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            self.tool["restore"](False)
        self.assertEqual(self.a.read_bytes(), b"new")
        self.assertFalse(self.b.exists())

    def test_restore_failure_rolls_back_and_can_retry(self):
        replace = self.tool["replace"]

        def fail_second(path, data):
            if path == self.b:
                raise OSError("test failure")
            replace(path, data)

        with patch.dict(self.tool, replace=fail_second), self.assertRaises(OSError):
            self.tool["restore"](False)
        self.assertEqual(self.a.read_bytes(), b"new")
        self.assertFalse(self.b.exists())
        self.assertTrue(self.backup.exists())
        self.tool["restore"](False)
        self.assertEqual(self.a.read_bytes(), b"old")
        self.assertEqual(self.b.read_bytes(), b"old")
        self.assertFalse(self.backup.exists())

    def test_reject_symlink_before_writing(self):
        self.b.symlink_to(self.other)
        with self.assertRaises(ValueError):
            self.tool["restore"](False)
        self.assertEqual(self.a.read_bytes(), b"new")
        self.assertEqual(self.other.read_bytes(), b"old")
