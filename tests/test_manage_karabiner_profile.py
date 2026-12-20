#!/usr/bin/env python3
"""Tests for reversible ownership of the installed Karabiner profile."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import tempfile
import unittest
from unittest import mock
from importlib.machinery import SourceFileLoader
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/manage-karabiner-profile"
SPEC = importlib.util.spec_from_loader(
    "manage_karabiner_profile",
    SourceFileLoader("manage_karabiner_profile", str(SCRIPT)),
)
assert SPEC and SPEC.loader
manager = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(manager)


class KarabinerProfileManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.output = io.StringIO()
        self.redirect = contextlib.redirect_stdout(self.output)
        self.redirect.__enter__()
        self.addCleanup(self.redirect.__exit__, None, None, None)
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        manager.OPTIONS = self.root / "options.json"
        manager.REFERENCE = self.root / "karabiner.json"
        manager.LIVE = self.root / "live/karabiner.json"
        manager.STATE = self.root / "state/karabiner-profile-state.json"
        self.layout = {
            "name": "Linux",
            "selected": True,
            "simple_modifications": [
                {"from": {"key_code": "left_control"}, "to": [{"key_code": "left_command"}]}
            ],
            "complex_modifications": {"rules": [{"description": "owned", "manipulators": []}]},
        }
        manager.write_json(
            manager.REFERENCE,
            {"profiles": [{"name": "Default"}, self.layout,
                          dict(self.layout, name="Linux (except UTM)", selected=False, utm=True)]},
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write_live(self, profiles: list[dict[str, object]]) -> None:
        manager.write_json(manager.LIVE, {"global": {"keep": True}, "profiles": profiles})

    def test_default_profile_is_replaced_once_and_restored(self) -> None:
        original = {"name": "Default", "selected": True, "custom": 42}
        self.write_live([original])
        self.assertEqual(manager.install("Default"), 0)
        self.assertEqual(manager.check("Default"), 0)
        self.assertEqual(manager.uninstall(), 0)
        self.assertEqual(manager.read_json(manager.LIVE)["profiles"], [original])

    def test_new_profile_is_removed_and_other_config_is_preserved(self) -> None:
        self.write_live([{"name": "Default", "selected": True, "custom": 1}])

        self.assertEqual(manager.install("Linux"), 0)
        self.assertEqual(manager.check("Linux"), 0)
        installed = manager.read_json(manager.LIVE)
        self.assertEqual([p["name"] for p in installed["profiles"]], ["Default", "Linux", "Linux (except UTM)"])
        self.assertTrue(manager.STATE.exists())

        self.assertEqual(manager.uninstall(), 0)
        restored = manager.read_json(manager.LIVE)
        self.assertEqual(restored["global"], {"keep": True})
        self.assertEqual(restored["profiles"], [{"name": "Default", "selected": True, "custom": 1}])
        self.assertFalse(manager.STATE.exists())

    def test_existing_named_profile_and_active_profile_are_restored(self) -> None:
        original_linux = {"name": "Linux", "selected": False, "user": "original"}
        self.write_live(
            [
                {"name": "Default", "selected": False},
                {"name": "Work", "selected": True},
                original_linux,
            ]
        )

        self.assertEqual(manager.install("Linux"), 0)
        self.assertEqual(manager.uninstall(), 0)
        restored = manager.read_json(manager.LIVE)["profiles"]
        self.assertEqual(next(p for p in restored if p["name"] == "Linux"), original_linux)
        self.assertTrue(next(p for p in restored if p["name"] == "Work")["selected"])

    def test_legacy_matching_profile_is_adopted_then_removed(self) -> None:
        legacy = dict(self.layout)
        self.write_live([{"name": "Default", "selected": False}, legacy])

        self.assertEqual(manager.install("Linux"), 0)
        state = manager.read_json(manager.STATE)
        self.assertFalse(state["target_existed"])
        self.assertEqual(manager.uninstall(), 0)
        self.assertEqual(
            [p["name"] for p in manager.read_json(manager.LIVE)["profiles"]],
            ["Default"],
        )

    def test_reinstall_keeps_the_first_preinstallation_profile(self) -> None:
        original = {"name": "Linux", "selected": True, "user": "original"}
        self.write_live([original])

        self.assertEqual(manager.install("Linux"), 0)
        self.assertEqual(manager.install("Linux"), 0)
        self.assertEqual(manager.uninstall(), 0)
        restored = manager.read_json(manager.LIVE)["profiles"]
        self.assertEqual(next(p for p in restored if p["name"] == "Linux"), original)

    def test_uninstall_refuses_a_profile_edited_after_installation(self) -> None:
        self.write_live([{"name": "Default", "selected": True}])
        self.assertEqual(manager.install("Linux"), 0)
        live = manager.read_json(manager.LIVE)
        next(p for p in live["profiles"] if p["name"] == "Linux")["user_edit"] = True
        manager.write_json(manager.LIVE, live)

        with self.assertRaisesRegex(ValueError, "changed after installation"):
            manager.uninstall()
        self.assertEqual(manager.check(), 1)
        self.assertTrue(manager.STATE.exists())
        self.assertTrue(
            next(p for p in manager.read_json(manager.LIVE)["profiles"] if p["name"] == "Linux")["user_edit"]
        )

    def test_uninstall_refuses_when_an_owned_profile_was_removed_manually(self) -> None:
        self.write_live([{"name": "Default", "selected": True}])
        self.assertEqual(manager.install("Linux"), 0)
        live = manager.read_json(manager.LIVE)
        live["profiles"] = [p for p in live["profiles"] if p["name"] != "Linux"]
        manager.write_json(manager.LIVE, live)

        with self.assertRaisesRegex(ValueError, "missing"):
            manager.uninstall()
        self.assertEqual(manager.check(), 1)
        self.assertTrue(manager.STATE.exists())

    def test_upgrade_from_single_profile_retains_original_and_handles_switch(self) -> None:
        original = {"name": "Work", "selected": True, "custom": 123}
        old = dict(self.layout, name="Work")
        self.write_live([{"name": "Default", "selected": False}, old])
        manager.write_json(manager.STATE, {
            "version": 1, "profile_name": "Work", "installed_profile": old,
            "target_existed": True, "previous_profile": original,
            "previous_selected_profile": "Work",
        })
        manager.install("Work")
        live = manager.read_json(manager.LIVE)
        companion = "Work (except UTM)"
        for profile in live["profiles"]:
            profile["selected"] = profile["name"] == companion
        manager.write_json(manager.LIVE, live)
        self.assertEqual(manager.check(companion), 0)
        self.assertEqual(manager.repository_check(companion), 0)
        self.assertEqual(manager.active_profile(), 0)
        self.assertEqual(manager.uninstall(), 0)
        self.assertEqual(manager.read_json(manager.LIVE)["profiles"],
                         [{"name": "Default", "selected": False}, original])

    def test_companion_conflict_is_not_overwritten(self) -> None:
        self.write_live([{"name": "Linux (except UTM)", "selected": True}])
        before = manager.LIVE.read_bytes()
        with self.assertRaisesRegex(ValueError, "already exists"):
            manager.install("Linux")
        self.assertEqual(manager.LIVE.read_bytes(), before)
        self.assertFalse(manager.STATE.exists())

    def test_edited_companion_protects_both_profiles(self) -> None:
        manager.install("Linux")
        live = manager.read_json(manager.LIVE)
        live["profiles"][-1]["custom"] = True
        manager.write_json(manager.LIVE, live)
        self.assertEqual(manager.check(), 1)
        for action in (manager.install, manager.uninstall):
            with self.assertRaisesRegex(ValueError, "changed after installation"):
                action("Linux")
            self.assertEqual(manager.read_json(manager.LIVE), live)
            self.assertTrue(manager.STATE.exists())

    def test_upgrade_preserves_companion_selection_and_is_idempotent(self):
        manager.install("Linux")
        live = manager.read_json(manager.LIVE)
        for profile in live["profiles"]:
            profile["selected"] = profile["name"].endswith(manager.UTM_SUFFIX)
        manager.write_json(manager.LIVE, live)
        manager.install("Linux")
        self.assertEqual(live, manager.read_json(manager.LIVE))
        with mock.patch.object(manager, "write_json") as write:
            manager.install("Linux")
            write.assert_not_called()

    def test_cli_normalization_does_not_trigger_backups(self):
        ref = manager.read_json(manager.REFERENCE)
        ref["profiles"][1]["simple_modifications"].append(
            {"from": {"key_code": "a"}, "to": [{"key_code": "b"}]})
        manager.write_json(manager.REFERENCE, ref)
        manager.install("Linux")
        live = manager.read_json(manager.LIVE)
        for profile in live["profiles"]:
            profile.pop("selected", None)
            profile.get("simple_modifications", []).reverse()
        live["profiles"][-1]["selected"] = True
        manager.write_json(manager.LIVE, live)
        with mock.patch.object(manager, "write_json") as write, mock.patch.object(manager, "backup_live") as backup:
            manager.install("Linux")
            write.assert_not_called()
            backup.assert_not_called()
        ref["profiles"][1]["simple_modifications"].pop()
        manager.write_json(manager.REFERENCE, ref)
        manager.install("Linux")
        updated = manager.read_json(manager.LIVE)
        self.assertTrue(updated["profiles"][-1]["selected"])
        self.assertEqual(len(manager.find_profile(updated, "Linux")["simple_modifications"]), 1)

    def test_preview_and_reinstall_protect_edits(self):
        manager.install("Linux", preview=True)
        self.assertFalse(manager.STATE.exists())
        self.assertFalse(manager.LIVE.exists())
        manager.install("Linux")
        live = manager.read_json(manager.LIVE)
        manager.find_profile(live, "Linux")["devices"] = [{"custom": True}]
        manager.write_json(manager.LIVE, live)
        with self.assertRaisesRegex(ValueError, "changed"):
            manager.install("Linux")
        self.assertEqual(manager.read_json(manager.LIVE), live)

    def test_failed_live_write_restores_ownership(self):
        write = manager.write_json

        def fail_live(path, value):
            if path == manager.LIVE:
                raise OSError("disk full")
            return write(path, value)

        with mock.patch.object(manager, "write_json", fail_live), self.assertRaises(OSError):
            manager.install("Linux")
        self.assertFalse(manager.STATE.exists())
        manager.install("Linux")
        state = manager.read_json(manager.STATE)
        self.layout["extra"] = 1
        manager.write_json(manager.REFERENCE, {"profiles": [
            self.layout, dict(self.layout, name="Linux (except UTM)")]})
        with mock.patch.object(manager, "write_json", fail_live), self.assertRaises(OSError):
            manager.install("Linux")
        self.assertEqual(manager.read_json(manager.STATE), state)
        self.assertEqual(manager.check(), 0)

    def test_local_options_passthrough_and_snapshot(self):
        manager.REFERENCE = ROOT / "config/karabiner.json"
        blocked = ["com.vmware.fusion", "com.parallels.desktop.console",
                   "com.microsoft.rdc.macos", "com.apple.ScreenSharing", "com.google.Chrome"]
        manager.write_json(manager.OPTIONS, {"exclude": blocked, "tap_super": True, "terminal": "com.apple.Terminal",
                                           "rectangle_displays": True, "pinned": {"9": "com.apple.TextEdit"},
                                           "disable_groups": ["finder"]})
        manager.install("Linux")
        for variant in ("", manager.UTM_SUFFIX):
            name = "Linux" + variant
            self.assertEqual(manager.repository_check(name), 0)
            rules = manager.reference_profile(name)["complex_modifications"]["rules"]
            self.assertFalse(any(r["description"].startswith("finder:") for r in rules))
            left, right = rules[-3]["manipulators"]
            self.assertIn("previous-display", left["to"][0]["shell_command"])
            self.assertIn("next-display", right["to"][0]["shell_command"])
            self.assertEqual(rules[-2]["manipulators"][0]["to"],
                             [{"shell_command": "/usr/bin/open -b com.apple.TextEdit"}])
            self.assertIn("to_if_alone", rules[-1]["manipulators"][0])
            self.assertIn("/usr/bin/open -b com.apple.Terminal",
                          [t.get("shell_command") for r in rules for m in r["manipulators"] for t in m["to"]])
            if not variant:
                continue
            for app in blocked + ["com.utmapp.UTM"]:
                for i, rule in enumerate(rules):
                    for m in rule["manipulators"]:
                        kind = "frontmost_application_unless" if i else "frontmost_application_if"
                        patterns = next(c["bundle_identifiers"] for c in m["conditions"] if c["type"] == kind)
                        self.assertTrue(any(re.search(pat, app) for pat in patterns))
                        self.assertFalse(any(re.search(pat, app + ".other") for pat in patterns))
        manager.OPTIONS.unlink()
        self.assertEqual(manager.uninstall(), 0)

    def test_desktop_shortcuts_are_opt_in_and_respect_utm(self):
        manager.REFERENCE = ROOT / "config/karabiner.json"
        def local(name):
            rules = manager.reference_profile(name)["complex_modifications"]["rules"]
            return [m for rule in rules if rule["description"].startswith("local:")
                    for m in rule["manipulators"]]

        self.assertEqual(local("Linux"), [])
        for option, count in (("spotlight_clipboard", 1), ("workspace_page_keys", 4)):
            manager.write_json(manager.OPTIONS, {option: True})
            self.assertEqual(len(local("Linux")), count)
            excluded = local("Linux" + manager.UTM_SUFFIX)
            self.assertEqual(len(excluded), count)
            for m in excluded:
                self.assertTrue(any(c["type"] == "frontmost_application_unless" and
                                    any(re.search(pat, "com.utmapp.UTM") for pat in c["bundle_identifiers"])
                                    for c in m.get("conditions", [])))
        manager.write_json(manager.OPTIONS, {"spotlight_clipboard": True})
        with mock.patch.object(Path, "home", return_value=self.root):
            manager.install("Linux", preview=True)
        self.assertIn("Super+V needs", self.output.getvalue())

    def test_extra_terminal_scope(self):
        manager.customize(self.layout, False, {"linux_terminal_apps": ["ghostty", "ghostty"]})
        rules = self.layout["complex_modifications"]["rules"]
        for action in rules[0]["manipulators"]:
            self.assertEqual(action["conditions"][0]["bundle_identifiers"], [r"^com\.mitchellh\.ghostty$"])

    def test_remote_keys_do_not_change_karabiner(self):
        manager.customize(self.layout, False, {"linux_remote_keys": True})
        self.assertEqual(len(self.layout["complex_modifications"]["rules"]), 1)

    def test_reject_invalid_settings_before_writing(self):
        for options in ({"pinned": {"2": "com.Test;exit"}}, {"pinned": {"10": "a.b"}},
                        {"tap_super": 1}, {"linux_terminal_keys": "yes"},
                        {"linux_editor_terminal_keys": 1}, {"linux_remote_keys": "yes"},
                        {"linux_terminal_apps": "kitty"}, {"linux_terminal_apps": ["*"]},
                        {"exclude": [".*"]}, {"disable_groups": ["UTM"]},
                        {"workspace_page_keys": 1}, {"spotlight_clipboard": "true"},
                        {"unknown": "flag"}, {"rectangle_displays": 1}, {"terminal": "a.b; exit"}):
            manager.write_json(manager.OPTIONS, options)
            with self.assertRaises(ValueError):
                manager.install("Linux")
            self.assertFalse(manager.LIVE.exists())
            self.assertFalse(manager.STATE.exists())

    def test_check_requires_an_ownership_record(self) -> None:
        self.write_live([{"name": "Default", "selected": True}, self.layout])
        self.assertEqual(manager.check("Linux"), 1)


if __name__ == "__main__":
    unittest.main()
