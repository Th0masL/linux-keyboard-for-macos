"""Compile the optional Finder app and exercise its move guard without live events."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "requires macOS and Swift")
class FinderCutTests(unittest.TestCase):
    def test_move_requires_exact_clipboard(self):
        main = (ROOT / "scripts/finder-cut.swift").read_text()
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "main.swift"
            source.write_text(main + r"""
let a = URL(fileURLWithPath: "/tmp/first")
let b = URL(fileURLWithPath: "/tmp/second")
let cut = Cut(count: 12, paths: [a.path, b.path], started: 100)
precondition(cut.matches(12, [b, a], 101))
precondition(!cut.matches(13, [a, b], 101))
precondition(!cut.matches(12, [a, b], 400))
precondition(!cut.matches(12, [a], 101))
precondition(!cut.matches(12, [b, b], 101))
precondition(!cut.matches(12, [a, URL(string: "https://example.org/tmp/second")!], 101))
precondition(!Cut(count: 12, paths: [], started: 100).matches(12, [], 101))
""")
            exe = Path(folder) / "check"
            subprocess.run(["swiftc", "-D", "FINDER_CUT_TEST", source, "-o", exe], check=True)
            subprocess.run([exe], check=True, timeout=10)

    def test_clipboard_helper_builds_without_launching(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, CLIPBOARD_IDENTITY="-")
            subprocess.run([ROOT / "scripts/install-macos-helper", "spotlight-clipboard"], env=env, check=True)
            app = Path(home) / "Applications/Linux Keyboard Clipboard.app"
            subprocess.run(["codesign", "--verify", "--strict", app], check=True)

    def test_installer_preserves_existing_app(self):
        installer = ROOT / "scripts/install-finder-cut"
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, FINDER_CUT_IDENTITY="-")
            subprocess.run([installer], env=env, check=True)
            app = Path(home) / "Applications/Linux Keyboard Finder Cut.app"
            subprocess.run(["codesign", "--verify", "--strict", app], check=True)
            marker = app / "existing"
            marker.touch()
            self.assertNotEqual(subprocess.run([installer], env=env).returncode, 0)
            self.assertTrue(marker.exists())
