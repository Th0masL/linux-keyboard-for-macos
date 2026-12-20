"""Check summary and exit behavior without launching the desktop tests."""
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import patch

RUN = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/check-compatibility"))["run"]


class ReportTests(unittest.TestCase):
    def result(self, label, output, code=0):
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([], code, output)):
            return RUN(label, ["./test"])

    def test_summary(self):
        status, detail = self.result("Repository", "Ran 10 tests in 0.3s\nOK (skipped=2)\nAll repository checks passed.")
        self.assertEqual((status, detail), ("PASS", "10 unit tests, 2 skipped"))
        self.assertEqual(self.result("macOS setup", "=== 8 passed, 1 warnings, 0 failures ===")[0], "WARN")
        self.assertEqual(self.result("macOS setup", "=== 8 passed, 0 warnings, 1 failures ===")[0], "FAIL")

    def test_extra_suites(self):
        self.assertEqual(self.result("Karabiner engine", "Linux: 50/50 passed\nOptions: 2/2 passed\n" * 2),
                         ("PASS", "104/104 cases passed"))
        self.assertEqual(self.result("Karabiner engine", "Linux: 49/50 passed")[0], "FAIL")
        self.assertEqual(self.result("Terminal sessions", "PASS bash (21 lines)")[0], "FAIL")

    def test_missing_results_and_failure(self):
        for label in ("Repository", "macOS setup", "dialogs"):
            self.assertEqual(self.result(label, "")[0], "FAIL")
        self.assertEqual(self.result("dialogs", "PASS private text\nFinished\n"),
                         ("PASS", "1 checks passed"))
        for output, code in [("PASS a\n", 0), ("FAIL b\nFinished\n", 0), ("PASS a\nFinished\n", 1)]:
            self.assertEqual(self.result("dialogs", output, code)[0], "FAIL")
