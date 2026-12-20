"""Exercise the CLI without opening an app or changing the clipboard."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

RUNNER = Path(__file__).resolve().parents[1] / "scripts/check-desktop"


class DesktopLauncherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        self.args = home / "arguments"
        self.env = dict(HOME=temp.name, PATH=temp.name + os.pathsep + os.environ["PATH"])
        commands = {
            "codesign": "exit 0",
            "uuidgen": "echo token",
            "open": """printf '%s\\n' "$@" > "$HOME/arguments"
printf 'Testing %s %s\\nFinished\\n' "$6" "$7" > "$HOME/Library/Logs/LinuxKeyboardCheck.log"
""",
        }
        for name, body in commands.items():
            tool = home / name
            tool.write_text("#!/bin/sh\n" + body + "\n")
            tool.chmod(0o700)

    def launch(self, *args, expected=0):
        self.args.unlink(missing_ok=True)
        result = subprocess.run([RUNNER, *args], env=self.env, capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return self.args.read_text().splitlines() if self.args.exists() else []

    def test_click_and_focus_fixtures(self):
        for mode in ("dialogs", "code-focus", "codium-focus", "finder-views", "finder-clicks", "code-clicks", "codium-clicks",
                     "chrome-clicks", "chrome-beta-clicks", "brave-clicks"):
            self.assertEqual(self.launch(mode)[-3:], ["--args", mode, "token"])
            self.assertEqual(self.launch(mode, "--replace-clipboard", expected=2), [])

    def test_paste_is_explicit(self):
        for mode in ("chrome-editing", "chrome-beta-editing", "brave-editing",
                     "firefox-editing", "safari-editing", "textedit"):
            self.assertEqual(self.launch(mode)[-3:], ["--args", mode, "token"])
            self.assertEqual(self.launch(mode, "--replace-clipboard")[-4:],
                             ["--args", mode, "token", "--replace-clipboard"])

    def test_unsupported_modes_never_launch_with_clipboard_flag(self):
        for mode in ("brave", "firefox-tabs", "safari-tabs", "finder-editing", "code", "terminal"):
            self.assertEqual(self.launch(mode, "--replace-clipboard", expected=2), [])
        self.assertEqual(self.launch("textedit", "--clipboard", expected=2), [])
