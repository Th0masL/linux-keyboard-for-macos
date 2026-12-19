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

        def applies(manipulator, bundle):
            for condition in manipulator.get("conditions", []):
                matches = any(re.search(pattern, bundle) for pattern in condition["bundle_identifiers"])
                if matches != (condition["type"] == "frontmost_application_if"):
                    return False
            return True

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

    def test_terminal_bundle_override_changes_only_launch_command(self) -> None:
        default = generator.build()
        generator.TERMINAL_BUNDLE_ID = "com.apple.Terminal"
        overridden = generator.build()
        for profile in default["profiles"][1:]:
            targets = [target for rule in profile["complex_modifications"]["rules"]
                       for m in rule["manipulators"] for target in m["to"]
                       if "shell_command" in target]
            self.assertEqual(len(targets), 1)
            targets[0]["shell_command"] = "open -b com.apple.Terminal"
        self.assertEqual(overridden, default)

    def test_invalid_terminal_bundle_is_rejected(self) -> None:
        generator.TERMINAL_BUNDLE_ID = "Terminal Application"
        with self.assertRaisesRegex(ValueError, "invalid TERMINAL_BUNDLE_ID"):
            generator.build()


if __name__ == "__main__":
    unittest.main()
