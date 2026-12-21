"""Integration checks with a temporary home and no global keyboard events."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("clang"), "requires macOS and clang")
class MacLayoutTests(unittest.TestCase):
    def test_terminal_sequence_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / "key-layouts"
            subprocess.run(["clang", ROOT / "tests/key_layouts.c", "-framework", "Carbon", "-o", binary],
                           check=True, timeout=60)
            subprocess.run([binary], check=True, timeout=15)


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "requires macOS and Swift")
class MacEditingTests(unittest.TestCase):
    def run_view(self, name):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "home"
            binary = Path(folder) / name
            subprocess.run(["swiftc", ROOT / "tests" / f"{name}.swift", "-o", binary],
                           check=True, timeout=120)
            # AppKit resolves its home separately from Python's Path.home().
            env = dict(os.environ, HOME=str(home), CFFIXED_USER_HOME=str(home))
            subprocess.run([ROOT / "scripts/manage-appkit-keybindings", "install"],
                           env=env, check=True, timeout=15)
            subprocess.run([binary], env=env, check=True, timeout=90 if name == "webkit_editing" else 30)

    def test_native_editing(self):
        self.run_view("appkit_editing")

    def test_browser_editing(self):
        self.run_view("webkit_editing")
