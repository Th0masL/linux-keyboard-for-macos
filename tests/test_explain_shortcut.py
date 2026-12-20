"""Cross-check shortcut predictions against the engine's expected event sequences."""
import json
from pathlib import Path
import runpy
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
engine = runpy.run_path(str(ROOT / "tests/karabiner_engine.py"))
explain = runpy.run_path(str(ROOT / "scripts/explain-shortcut"))


def profiles():
    for profile in json.loads(engine["CONFIG"].read_text())["profiles"]:
        if profile["name"] in ("Linux", "Linux (except UTM)"):
            yield profile, profile["name"] != "Linux"


class ShortcutTests(unittest.TestCase):
    def test_predictions(self):
        for profile, variant in profiles():
            self.check_predictions(profile, variant, engine["cases"])
            explain["manager"]["customize"](profile, variant, engine["OPTIONAL_SETTINGS"])
            self.check_predictions(profile, variant, engine["optional_cases"])

    def check_predictions(self, profile, variant, cases):
        for app, chord, expected, *context in cases(variant):
            *mods, key = chord.split("+")
            if "," in key or key.startswith(("left_", "right_")) and not key.endswith("_arrow"):
                continue
            with self.subTest(variant=variant, app=app, chord=chord, context=context):
                _, _, events = explain["trace"](profile, mods, key, app, *context)
                actual = " ".join("shell:" + e["shell_command"] if "shell_command" in e
                                  else explain["show"](e) for e in events)
                self.assertEqual(engine["normalized"](actual), engine["normalized"](expected))

    def test_cli_with_options(self):
        with tempfile.TemporaryDirectory() as home:
            settings = Path(home) / ".config/linux-keyboard-for-macos/options.json"
            settings.parent.mkdir(parents=True)
            settings.write_text('{"terminal_home_end":true}')
            def check(app, chord):
                return subprocess.check_output([ROOT / "scripts/explain-shortcut", "--app", app, chord],
                                               env=dict(os.environ, HOME=home), text=True)
            self.assertIn("1b 4f 48", check("terminal", "Globe+Left"))
            self.assertIn("!inputFocus -> list.select", check("vscode", "Enter"))
            self.assertIn("!explorerResourceReadonly -> renameFile", check("codium", "F2"))
            self.assertIn("1b 5b 31 3b 35 44", check("rio", "Ctrl+Left"))
            editor = check("vscode", "Globe+Left")
            self.assertIn("cursorHome", editor)
            self.assertIn(r"\x1bOH", editor)
            self.assertFalse((Path(home) / ".config/karabiner").exists())

    def test_terminal_bytes(self):
        for profile, _ in profiles():
            for chord, expected in (("Ctrl+C", b"\x03"), ("Ctrl+Left", b"\x1b[1;5D"),
                                    ("Ctrl+Globe+Delete", b"\x1bd"), ("Globe+Left", b"\x01")):
                _, _, events = explain["trace"](profile, *explain["parse"](chord), "com.apple.Terminal")
                self.assertEqual(explain["terminal_bytes"](events), expected)

    def test_click_modifiers(self):
        for profile, variant in profiles():
            for alias in ("chrome", "chrome-beta", "brave", "finder", "vscode", "codium", "utm"):
                for chord, held in (("Ctrl+Click", ["left_command"]), ("Shift+Click", ["left_shift"]),
                                    ("Ctrl+Shift+Click", ["left_command", "left_shift"])):
                    mods, key = explain["parse"](chord)
                    result = explain["trace"](profile, mods, key, explain["APPS"][alias])
                    self.assertEqual(result[0], mods if variant and alias == "utm" else held)

    def test_terminal_scope(self):
        customize = explain["manager"]["customize"]
        for profile, variant in profiles():
            with self.assertRaises(ValueError):
                customize(profile, variant, {"terminal_home_end": "yes"})
            customize(profile, variant, {"terminal_home_end": True, "linux_terminal_apps": ["iterm2"]})
            for app in ("terminal", "iterm2", "kitty", "vscode", "utm"):
                for layout in ("US", "ABC", "USInternational-PC"):
                    for chord, letter in (("Home", "h"), ("End", "f"), ("Globe+Left", "h"), ("Fn+Right", "f")):
                        result = explain["trace"](profile, *explain["parse"](chord), explain["APPS"][app], layout)
                        output = " ".join(map(explain["show"], result[2]))
                        self.assertEqual(output == "escape left_shift+o left_shift+" + letter,
                                         app in ("terminal", "iterm2") and layout in ("US", "ABC"))
