#!/usr/bin/env python3
"""Tests for the dependency-free Karabiner generator."""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/generate-karabiner"
SPEC = importlib.util.spec_from_loader(
    "generate_karabiner", SourceFileLoader("generate_karabiner", str(SCRIPT))
)
assert SPEC and SPEC.loader
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


def applies(manipulator, bundle, layout="US"):
    for c in manipulator.get("conditions", []):
        if c["type"].startswith("input_source_"):
            match = any(re.search(item["input_source_id"], "com.apple.keylayout." + layout)
                        for item in c["input_sources"])
        else:
            match = any(re.search(pattern, bundle) for pattern in c["bundle_identifiers"])
        if match != c["type"].endswith("_if"):
            return False
    return True


class GeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bundle_id = generator.TERMINAL_BUNDLE_ID

    def tearDown(self) -> None:
        generator.TERMINAL_BUNDLE_ID = self.bundle_id

    def test_generated_structure_matches_committed_json(self) -> None:
        committed = json.loads(generator.OUT.read_text(encoding="utf-8"))
        self.assertEqual(generator.build(), committed)

    def test_utm_only_reverses_the_five_physical_modifiers(self) -> None:
        _, standard, profile = generator.build()["profiles"]
        self.assertEqual(standard["name"], "Linux")
        self.assertTrue(standard["selected"])
        self.assertNotIn("utmapp", json.dumps(standard))
        self.assertEqual(profile["name"], "Linux (except UTM)")
        self.assertFalse(profile["selected"])
        self.assertEqual(profile["simple_modifications"], standard["simple_modifications"])
        rules = profile["complex_modifications"]["rules"]

        active = [m for rule in rules for m in rule["manipulators"]
                  if applies(m, "com.utmapp.UTM")]
        self.assertEqual(len(active), 5)
        for m in active:
            self.assertFalse(applies(m, "com.apple.finder"))
            self.assertFalse(applies(m, "com.utmapp.UTM-Remote"))
            self.assertEqual(m["from"]["modifiers"], {"optional": ["any"]})
        reverse = {m["from"]["key_code"]: m["to"] for m in active}
        for mapping in profile["simple_modifications"]:
            self.assertEqual(reverse[mapping["to"][0]["key_code"]], [mapping["from"]])

    def test_finder_shortcuts_in_both_profiles(self) -> None:
        for profile in generator.build()["profiles"][1:]:
            rules = profile["complex_modifications"]["rules"]
            mappings = [m for rule in rules for m in rule["manipulators"]]
            rename, = [m for m in mappings if m["from"]["key_code"] == "f2"]
            self.assertEqual(rename["from"]["modifiers"], {"mandatory": ["fn"]})
            self.assertEqual(rename["conditions"], [{
                "type": "frontmost_application_if",
                "bundle_identifiers": [r"^com\.apple\.finder$"],
            }])
            self.assertEqual(rename["to"], [{"key_code": "return_or_enter"}])
            home, = [m for m in mappings if m["from"] == {
                "key_code": "e", "modifiers": {"mandatory": ["control"]},
            }]
            self.assertEqual(home["to"], [{"shell_command": '/usr/bin/open -a Finder "$HOME"'}])
            expected = [] if profile["name"] == "Linux" else [{
                "type": "frontmost_application_unless",
                "bundle_identifiers": [r"^com\.utmapp\.UTM$"],
            }]
            self.assertEqual(home.get("conditions", []), expected)

    def test_physical_shortcuts_and_scopes(self) -> None:
        for profile in generator.build()["profiles"][1:]:
            mappings = [m for rule in profile["complex_modifications"]["rules"]
                        for m in rule["manipulators"]]

            def output(bundle, key, *mods, layout="US"):
                matches = []
                for m in mappings:
                    src = m["from"]
                    required = src.get("modifiers", {}).get("mandatory", [])
                    if src["key_code"] != key or set(required) != set(mods):
                        continue
                    if applies(m, bundle, layout):
                        matches.append(m["to"])
                self.assertLessEqual(len(matches), 1, (bundle, key, mods))
                return matches[0] if matches else []

            finder = "com.apple.finder"
            terminal = "com.apple.Terminal"
            for key, target in [("left_arrow", "open_bracket"), ("right_arrow", "close_bracket"),
                                ("up_arrow", "up_arrow")]:
                self.assertEqual(output(finder, key, "option"),
                                 [{"key_code": target, "modifiers": ["left_command"]}])
                self.assertFalse(output(terminal, key, "option"))
            self.assertEqual(output(finder, "h", "command"),
                             [{"key_code": "period", "modifiers": ["left_command", "left_shift"]}])
            self.assertEqual(output(terminal, "h", "command")[0]["modifiers"], ["left_control"])
            for key, mods in [("delete_or_backspace", ("command", "fn")),
                              ("delete_forward", ("command",)),
                              ("delete_forward", ("command", "fn"))]:
                self.assertEqual(output(terminal, key, *mods),
                                 [{"key_code": "escape"}, {"key_code": "d"}])
            self.assertFalse(output(terminal, "delete_forward"))
            self.assertEqual(output(finder, "delete_forward", "command"),
                             [{"key_code": "delete_forward", "modifiers": ["left_option"]}])
            for key, suffix in zip(["up_arrow", "down_arrow", "right_arrow", "left_arrow"], "abcd"):
                for app in (terminal, "com.googlecode.iterm2", "com.mitchellh.ghostty",
                            "com.github.wez.wezterm", "io.alacritty", "net.kovidgoyal.kitty",
                            "co.zeit.hyper"):
                    self.assertEqual(output(app, key, "command"), [
                        {"key_code": "escape"}, {"key_code": "open_bracket"},
                        {"key_code": "1"}, {"key_code": "semicolon"}, {"key_code": "5"},
                        {"key_code": suffix, "modifiers": ["left_shift"], "repeat": False},
                    ])
                    self.assertFalse(output(app, key))
                    self.assertEqual(output(app, key, "command", layout="Estonian"),
                                     [{"key_code": key, "modifiers": ["left_control"]}])
                tile = output(finder, key, "control")
                if key in ("left_arrow", "right_arrow"):
                    self.assertEqual(tile, [{"key_code": key, "modifiers": [
                        "left_control", "left_option", "left_command"]}])
                else:
                    self.assertEqual(tile, [{"key_code": "f" if key == "up_arrow" else "r",
                                             "modifiers": ["left_control", "fn"]}])
            for key, arrow, letter in [("home", "left_arrow", "a"), ("end", "right_arrow", "e")]:
                self.assertEqual(output(terminal, key),
                                 [{"key_code": letter, "modifiers": ["left_control"]}])
                self.assertFalse(output("com.microsoft.VSCode", key))
                self.assertFalse(output("com.apple.TextEdit", key))
                for mods in [(), ("command",), ("shift",), ("command", "shift")]:
                    target = arrow
                    if "command" in mods:
                        target = "up_arrow" if key == "home" else "down_arrow"
                    flags = ["left_command"] + (["left_shift"] if "shift" in mods else [])
                    expected = [{"key_code": target, "modifiers": flags}]
                    for app in ("com.apple.Safari", "com.google.Chrome", "org.mozilla.firefox",
                                "com.brave.Browser", "com.sublimetext.4"):
                        self.assertEqual(output(app, key, *mods), expected)
                        self.assertEqual(output(app, arrow, "fn", *mods), expected)

            for app in (terminal, "com.googlecode.iterm2", "com.mitchellh.ghostty",
                        "com.github.wez.wezterm", "io.alacritty", "net.kovidgoyal.kitty",
                        "co.zeit.hyper"):
                for key in ("c", "v"):
                    self.assertEqual(output(app, key, "command", "shift"),
                                     [{"key_code": key, "modifiers": ["left_command"]}])
                    self.assertEqual(output(app, key, "command"),
                                     [{"key_code": key, "modifiers": ["left_control"]}])
                    self.assertFalse(output("com.microsoft.VSCode", key, "command", "shift"))

    def test_terminal_bundle_override_changes_only_launch_command(self) -> None:
        default = generator.build()
        generator.TERMINAL_BUNDLE_ID = "com.apple.Terminal"
        overridden = generator.build()
        for profile in default["profiles"][1:]:
            targets = [target for rule in profile["complex_modifications"]["rules"]
                       for m in rule["manipulators"] for target in m["to"]
                       if target.get("shell_command", "").startswith("open -b ")]
            self.assertEqual(len(targets), 1)
            targets[0]["shell_command"] = "open -b com.apple.Terminal"
        self.assertEqual(overridden, default)

    def test_invalid_terminal_bundle_is_rejected(self) -> None:
        generator.TERMINAL_BUNDLE_ID = "Terminal Application"
        with self.assertRaisesRegex(ValueError, "invalid TERMINAL_BUNDLE_ID"):
            generator.build()


if __name__ == "__main__":
    unittest.main()
