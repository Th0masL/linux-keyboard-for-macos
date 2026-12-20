#!/usr/bin/env python3
"""Tests for the dependency-free Karabiner generator."""

from __future__ import annotations

import importlib.util
import json
import re
import runpy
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


def applies(manipulator, bundle, layout="US", standard=False, role=None):
    for c in manipulator.get("conditions", []):
        if c["type"].startswith("variable_"):
            values = {generator.FKEY_SETTING: standard, generator.ROLE: role}
            match = c["value"] == values[c["name"]]
        elif c["type"].startswith("input_source_"):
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

    def test_utm_reverses_all_six_physical_modifiers(self) -> None:
        _, standard, profile = generator.build()["profiles"]
        self.assertEqual(standard["name"], "Linux")
        self.assertTrue(standard["selected"])
        self.assertNotIn("utmapp", json.dumps(standard))
        self.assertEqual(profile["name"], "Linux (except UTM)")
        self.assertFalse(profile["selected"])
        extra = {"from": {"key_code": "right_control"}, "to": [{"key_code": "right_command"}]}
        self.assertEqual(profile["simple_modifications"], standard["simple_modifications"] + [extra])
        rules = profile["complex_modifications"]["rules"]

        active = [m for rule in rules for m in rule["manipulators"]
                  if applies(m, "com.utmapp.UTM")]
        self.assertEqual(len(active), 6)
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
            for standard in (False, True):
                for role in ("AXList", "AXOutline", "AXTextField", "AXSheet", "AXButton", None):
                    matches = [m for m in mappings if m["from"]["key_code"] == "f2"
                               and applies(m, "com.apple.finder", standard=standard, role=role)]
                    if role not in ("AXList", "AXOutline"):
                        self.assertEqual(matches, [])
                        continue
                    rename, = matches
                    self.assertEqual(rename["from"]["modifiers"].get("mandatory", []),
                                     [] if standard else ["fn"])
                    self.assertFalse(applies(rename, "com.apple.TextEdit", standard=standard, role=role))
                    self.assertEqual(rename["to"], [{"key_code": "return_or_enter", "repeat": False}])
            home, = [m for m in mappings if m["from"] == {
                "key_code": "e", "modifiers": {"mandatory": ["control"], "optional": ["caps_lock"]},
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

            def output(bundle, key, *mods, layout="US", standard=False):
                matches = []
                for m in mappings:
                    src = m["from"]
                    required = src.get("modifiers", {}).get("mandatory", [])
                    if src["key_code"] != key or set(required) != set(mods):
                        continue
                    if applies(m, bundle, layout, standard):
                        matches.append(m["to"])
                self.assertLessEqual(len(matches), 1, (bundle, key, mods))
                return matches[0] if matches else []

            finder = "com.apple.finder"
            terminal = "com.apple.Terminal"
            for key in "bf":
                for layout in ("US", "ABC", "USInternational-PC"):
                    self.assertEqual(output(terminal, key, "option", layout=layout),
                                     [{"key_code": "escape"}, {"key_code": key, "repeat": False}])
                self.assertFalse(output(terminal, key, "option", layout="German"))
                self.assertFalse(output("com.microsoft.VSCode", key, "option"))
            for key, target in [("left_arrow", "open_bracket"), ("right_arrow", "close_bracket"),
                                ("up_arrow", "up_arrow")]:
                self.assertEqual(output(finder, key, "option"),
                                 [{"key_code": target, "modifiers": ["left_command"]}])
                self.assertFalse(output(terminal, key, "option"))
            self.assertEqual(output(finder, "h", "command"),
                             [{"key_code": "period", "modifiers": ["left_command", "left_shift"]}])
            self.assertEqual(output(terminal, "h", "command")[0]["modifiers"], ["left_control"])
            for bundle, key, mods, target, flags in [
                ("com.sublimetext.4", "g", (), "g", ["left_control"]),
                ("com.sublimetext.4", "h", (), "f", ["left_command", "left_option"]),
                ("com.sublimetext.4", "k", ("shift",), "k", ["left_control", "left_shift"]),
                ("com.sublimetext.4", "slash", ("shift",), "slash", ["left_command", "left_option"]),
                ("com.jetbrains.intellij", "g", (), "l", ["left_command"]),
                ("com.jetbrains.intellij", "n", (), "o", ["left_command"]),
                ("com.jetbrains.intellij", "n", ("shift",), "o", ["left_command", "left_shift"]),
            ]:
                self.assertEqual(output(bundle, key, "command", *mods),
                                 [{"key_code": target, "modifiers": flags}])
                for other in ("com.microsoft.VSCode", "com.jetbrains.pycharm.preview", "com.utmapp.UTM"):
                    self.assertFalse(output(other, key, "command", *mods))
            self.assertFalse(output("com.jetbrains.intellij", "y", "command"))
            backtick = "grave_accent_and_tilde"
            for shift in ([], ["shift"]):
                modifiers = ["left_control"] + (["left_shift"] if shift else [])
                for app in ("com.microsoft.VSCode", "com.microsoft.VSCodeInsiders", "com.vscodium"):
                    self.assertEqual(output(app, backtick, "command", *shift),
                                     [{"key_code": backtick, "modifiers": modifiers}])
                for app in (finder, terminal, "com.google.Chrome", "com.utmapp.UTM"):
                    self.assertFalse(output(app, backtick, "command", *shift))
            chrome = "com.google.Chrome"
            for app, console in [(chrome, "j"), ("com.brave.Browser", "j"),
                                 ("org.mozilla.firefox", "k"), ("org.mozilla.nightly", "k")]:
                for key in ("i", "c", console):
                    self.assertEqual(output(app, key, "command", "shift"),
                                     [{"key_code": key, "modifiers": ["left_command", "left_option"]}])
                self.assertFalse(output(app, "k" if console == "j" else "j", "command", "shift"))
                self.assertEqual(output(app, "f12", "fn"), output(app, "i", "command", "shift"))
                self.assertFalse(output(app, "f12"))
            for app in ("com.apple.Safari", "com.microsoft.VSCode", "com.utmapp.UTM", finder):
                for key in "icjk":
                    self.assertFalse(output(app, key, "command", "shift"))
                self.assertFalse(output(app, "f12", "fn"))
            for app in (chrome, "org.mozilla.firefox", "com.apple.Safari"):
                self.assertEqual(output(app, "f6", "fn"),
                                 [{"key_code": "l", "modifiers": ["left_command"]}])
                self.assertEqual(output(app, "f6", standard=True), output(app, "f6", "fn"))
            for app in ("com.apple.Safari", finder, terminal, "com.utmapp.UTM"):
                self.assertFalse(output(app, "delete_or_backspace", "command", "shift", "fn"))
            shifted = ["left_command", "left_shift"]
            for key, mods, target in [("home", ("option",), "h"),
                                      ("left_arrow", ("option", "fn"), "h"),
                                      ("l", ("command",), "g")]:
                self.assertEqual(output(finder, key, *mods),
                                 [{"key_code": target, "modifiers": shifted}])
                self.assertFalse(output("com.apple.TextEdit", key, *mods))
            for key in ("return_or_enter", "keypad_enter"):
                self.assertEqual(output(finder, key, "option"),
                                 [{"key_code": "i", "modifiers": ["left_command"]}])
                self.assertFalse(output(chrome, key, "option"))
            for page, arrow, bracket in [("page_up", "up_arrow", "open_bracket"),
                                         ("page_down", "down_arrow", "close_bracket")]:
                for key, mods in [(page, ("command",)), (arrow, ("command", "fn"))]:
                    for app in (chrome, "com.apple.Safari", "com.brave.Browser"):
                        self.assertEqual(output(app, key, *mods),
                                         [{"key_code": bracket, "modifiers": shifted}])
                    for app in ("org.mozilla.firefox", "org.mozilla.nightly"):
                        self.assertEqual(output(app, key, *mods),
                                         [{"key_code": page, "modifiers": ["left_control"]}])
                    self.assertFalse(output(finder, key, *mods))
                    self.assertFalse(output("com.microsoft.VSCode", key, *mods))
            self.assertEqual(output(finder, "d", "control"), [{"key_code": "f11", "modifiers": ["fn"]}])
            self.assertEqual(output(finder, "d", "control", standard=True), [{"key_code": "f11"}])
            for layout in ("US", "ABC"):
                self.assertEqual(output(terminal, "delete_or_backspace", "fn", layout=layout)[-1],
                                 {"key_code": "grave_accent_and_tilde", "modifiers": ["left_shift"],
                                  "repeat": False})
            for layout in ("USInternational-PC", "French", "Dvorak", "German", "Estonian"):
                self.assertEqual(output(terminal, "delete_or_backspace", "fn", layout=layout),
                                 [{"key_code": "delete_forward"}])
            self.assertEqual(output(finder, "spacebar", "control"),
                             [{"key_code": "spacebar", "modifiers": ["left_command"]}])
            self.assertEqual(output(finder, "escape", "command", "shift"),
                             [{"shell_command": "/usr/bin/open -b com.apple.ActivityMonitor"}])
            for key, mods in [("delete_or_backspace", ("command", "fn")),
                              ("delete_forward", ("command",)),
                              ("delete_forward", ("command", "fn"))]:
                self.assertEqual(output(terminal, key, *mods),
                                 [{"key_code": "escape"}, {"key_code": "d", "repeat": False}])
            self.assertFalse(output(terminal, "delete_forward"))
            self.assertEqual(output(finder, "delete_forward", "command"),
                             [{"key_code": "delete_forward", "modifiers": ["left_option"]}])
            for key, suffix in zip(["up_arrow", "down_arrow", "right_arrow", "left_arrow"], "abcd"):
                for app in (terminal, "com.googlecode.iterm2", "com.mitchellh.ghostty",
                            "com.github.wez.wezterm", "org.alacritty", "io.alacritty", "net.kovidgoyal.kitty",
                            "co.zeit.hyper", "com.raphaelamorim.rio"):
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
                        "com.github.wez.wezterm", "org.alacritty", "io.alacritty", "net.kovidgoyal.kitty",
                        "co.zeit.hyper", "com.raphaelamorim.rio"):
                for key in ("c", "v"):
                    self.assertEqual(output(app, key, "command", "shift"),
                                     [{"key_code": key, "modifiers": ["left_command"]}])
                    self.assertEqual(output(app, key, "command"),
                                     [{"key_code": key, "modifiers": ["left_control"]}])
                    self.assertFalse(output("com.microsoft.VSCode", key, "command", "shift"))

    def test_caps_lock_and_repeat_guard(self):
        for profile in generator.build()["profiles"][1:]:
            for rule in profile["complex_modifications"]["rules"]:
                for m in rule["manipulators"]:
                    expected = ["any"] if rule["description"].startswith("UTM:") else ["caps_lock"]
                    self.assertEqual(m["from"]["modifiers"]["optional"], expected)
                    if len(m["to"]) > 1 or rule["description"].startswith("finder: AX"):
                        self.assertFalse(m["to"][-1]["repeat"])

    def test_chord_targets_against_engine_fixtures(self):
        # A portable check for errors in the generated table. The C++ replay
        # separately validates event order, modifier lifetimes and releases.
        fixture = runpy.run_path(str(Path(__file__).with_name("karabiner_engine.py")))
        for profile in generator.build()["profiles"][1:]:
            variant = profile["name"].endswith("(except UTM)")
            rotate = {m["from"]["key_code"]: m["to"][0]["key_code"]
                      for m in profile["simple_modifications"]}
            rules = profile["complex_modifications"]["rules"]
            # Apply the companion's external keyboard correction before
            # comparing the effective held modifiers outside guest apps.
            if variant:
                restore, = rules[1]["manipulators"]
                self.assertEqual(restore["from"]["key_code"], rotate["right_control"])
                self.assertTrue(applies(restore, "com.apple.TextEdit"))
                rotate["right_control"] = restore["to"][0]["key_code"]
            by_key = {}
            for rule in rules:
                for m in rule["manipulators"]:
                    by_key.setdefault(m["from"]["key_code"], []).append(m)
            for app, chord, expected, *context in fixture["cases"](variant):
                if "," in chord:
                    continue
                layout, standard, role = (context + [None] * 3)[:3]
                *modifiers, key = chord.split("+")
                if not (variant and app == "com.utmapp.UTM"):
                    modifiers = [rotate.get(k, k) for k in modifiers]
                generic = sorted(k.split("_", 1)[-1] for k in modifiers)
                actual = ["+".join(sorted(modifiers) + [key])]
                for m in by_key.get(key, []):
                    mandatory = m["from"].get("modifiers", {}).get("mandatory", [])
                    if generic != sorted(mandatory) or not applies(m, app, layout or "US", bool(standard), role):
                        continue
                    actual = ["shell:" + t["shell_command"] if "shell_command" in t else
                              "+".join(sorted(t.get("modifiers", [])) + [t["key_code"]]) for t in m["to"]]
                    break
                self.assertEqual(actual, fixture["normalized"](expected), (profile["name"], app, chord, context))

    def test_no_overlapping_shortcuts(self):
        # Check identical triggers in the application, layout, function-key
        # and focus contexts that distinguish the generated rules.
        apps = ["com.apple.Notes", "com.apple.finder", "com.apple.Terminal", "com.microsoft.VSCode", "com.apple.TextEdit",
                "com.jetbrains.WebStorm", "com.sublimetext.4", "com.utmapp.UTM", "com.google.Chrome",
                "org.mozilla.firefox", "com.apple.Safari", "com.brave.Browser", "example.App"]
        for profile in generator.build()["profiles"][1:]:
            mappings = [m for r in profile["complex_modifications"]["rules"] for m in r["manipulators"]]
            for app in apps:
                roles = ["AXList", "AXOutline", "AXTextField", None] if app == "com.apple.finder" else [None]
                if app in ("com.google.Chrome", "com.brave.Browser", "com.apple.Safari", "org.mozilla.firefox", "com.apple.Notes"):
                    roles += ["AXWebArea", "AXTextField", "AXTextArea"]
                layouts = ["US", "USInternational-PC", "German"] if app == "com.apple.Terminal" else ["US"]
                for role in roles:
                    for layout in layouts:
                        for standard in (True, False):
                            active = {}
                            for m in mappings:
                                if not applies(m, app, layout, standard, role):
                                    continue
                                source = m["from"]
                                trigger = (source["key_code"], tuple(sorted(
                                    source.get("modifiers", {}).get("mandatory", []))))
                                self.assertNotIn(trigger, active, (app, role, layout, standard, trigger))
                                active[trigger] = m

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
