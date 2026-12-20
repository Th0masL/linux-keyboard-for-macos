"""Drive the terminal checker through a pseudo-terminal, including raw control bytes."""

import os
from pathlib import Path
import pty
import re
import runpy
import select
import subprocess
import sys
import tempfile
import termios
import unittest


CHECK = Path(__file__).resolve().parents[1] / "scripts/check-terminal"


class TerminalCheckTests(unittest.TestCase):
    def exercise(self, inputs, expected_status, *args, checker=CHECK):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "results.tsv"
            master, slave = pty.openpty()
            self.addCleanup(os.close, master)
            self.addCleanup(os.close, slave)
            original = termios.tcgetattr(slave)
            with subprocess.Popen([sys.executable, checker, *args, "--report", report],
                                  stdin=slave, stdout=slave, stderr=slave) as child:
                try:
                    pending = b""
                    for marker, data in inputs:
                        while marker not in pending or (callable(data) and b"\r\n" not in pending.split(marker, 1)[1]):
                            self.assertTrue(select.select([master], [], [], 4)[0], pending)
                            pending += os.read(master, 4096)
                        if callable(data):
                            data = data(pending)
                        pending = pending.split(marker, 1)[1]
                        os.write(master, data)
                    while b"Report saved" not in pending:
                        self.assertTrue(select.select([master], [], [], 4)[0], pending)
                        pending += os.read(master, 4096)
                    self.assertEqual(child.wait(timeout=5), expected_status)
                finally:
                    if child.poll() is None:
                        child.kill()
            self.assertEqual(termios.tcgetattr(slave), original)
            return report.read_text(encoding="utf-8").splitlines()[1:]

    def test_clipboard(self):
        def paste(output):
            token = re.search(rb"Keyboard[0-9a-f]{10}", output).group()
            return b"\x1b[200~" + token + b"\x1b[201~"
        rows = self.exercise([(b"\r\n\r\nKeyboard", paste)], 0, "--clipboard")
        self.assertEqual(rows, ["PASS\tCopy then paste\ttest token\tmatch"])

    def test_clipboard_mismatch_never_logs_contents(self):
        rows = self.exercise([(b"\r\n\r\nKeyboard", b"private text")], 1, "--clipboard")
        self.assertEqual(rows, ["FAIL\tCopy then paste\ttest token\tmismatch"])

    def test_home_end(self):
        rows = self.exercise([(b"[01/2]", b"\x1bOH"), (b"[02/2]", b"\x1bOF")], 0, "--home-end")
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row.startswith("PASS") for row in rows))

    def test_linux_keys(self):
        values = [b"\x1b\x7f", b"\x1b[3;5~", b"\x1b[1;5H", b"\x1b[1;5F"]
        rows = self.exercise([(f"[{i:02}/4]".encode(), data)
                              for i, data in enumerate(values, 1)], 0, "--linux-keys")
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row.startswith("PASS") for row in rows))

    def test_all_bytes(self):
        values = [bytes([x]) for x in [3, 1, 2, *range(4, 27), 30, 23]]
        values.extend([b"\x1b[3~", b"\x1bd", b"\x01", b"\x05"])
        values.extend([b"\x1b[1;5" + bytes([i]) for i in range(65, 69)])
        values.extend([b"\x1bb", b"\x1bf"])
        inputs = [(f"[{i:02}/38]".encode(), data) for i, data in enumerate(values, 1)]
        rows = self.exercise(inputs, 0)
        self.assertEqual(len(rows), 38)
        self.assertTrue(all(row.startswith("PASS") for row in rows))

    def test_desktop_title_acknowledgement_and_stop(self):
        # The double stands in for "open -W". The PTY supplies the output
        # of each shortcut only after seeing the corresponding OSC title.
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / CHECK.name
            copy.write_text(CHECK.read_text())
            helper = copy.with_name("check-desktop")
            helper.write_text('#!/bin/sh\n[ "$1" = terminal ] && [ "${#2}" = 36 ] || exit 1\nsleep 0.3\n')
            helper.chmod(0o700)
            cases = runpy.run_path(str(CHECK))["CASES"]
            keys = [(f"-{i:02}!\x07".encode(), data) for i, (_, data) in enumerate(cases, 1)]
            rows = self.exercise(keys, 0, "--desktop", checker=copy)
            self.assertEqual(len(rows), 38)
            self.assertTrue(all(row.startswith("PASS") for row in rows))
            rows = self.exercise([(keys[0][0], b"private")], 1, "--desktop", checker=copy)
            self.assertEqual(len(rows), 1)
            self.assertIn("mismatch", rows[0])
            self.assertNotIn("private", rows[0])

            helper.write_text('#!/bin/sh\n[ "$1" = terminal-linux ] && [ "${#2}" = 36 ] || exit 1\nsleep 0.3\n')
            optional = runpy.run_path(str(CHECK))["LINUX_KEYS"]
            keys = [(f"-{i:02}!\x07".encode(), data) for i, (_, data) in enumerate(optional, 1)]
            rows = self.exercise(keys, 0, "--desktop-linux-keys", checker=copy)
            self.assertEqual(len(rows), 4)
            self.assertTrue(all(row.startswith("PASS") for row in rows))

    def test_retry_skip_mismatch_and_exit(self):
        rows = self.exercise([
            (b"[01/38]", b"x"), (b"Retry", b"\x03"),
            (b"[02/38]", b" "), (b"[03/38]", b"z"),
            (b"record the mismatch", b" "), (b"[04/38]", b"\x1b")
        ], 1)
        self.assertEqual([row.split("\t")[0] for row in rows], ["PASS", "SKIP", "FAIL"])
