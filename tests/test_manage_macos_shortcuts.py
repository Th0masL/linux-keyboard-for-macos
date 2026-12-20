"""Use disposable symbolic hotkeys, never the current user's shortcuts."""
from copy import deepcopy
from pathlib import Path
import plistlib
import runpy
import subprocess
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch

tool = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/manage-macos-shortcuts"))


def row(key, flags):
    return {"enabled": True, "value": {"type": "standard", "parameters": [65535, key, flags]}}


class ShortcutSettingsTests(unittest.TestCase):
    def test_cli_preview_apply_and_restore(self):
        main = tool["main"]
        original = {"32": row(126, 0x840000), "99": row(8, 0)}
        current = deepcopy(original)
        with tempfile.TemporaryDirectory() as home:
            backups = Path(home) / ".config/linux-keyboard-for-macos/backups"

            def preferences(payload=b""):
                if payload:
                    changes = plistlib.loads(payload)
                    self.assertEqual(changes["before"], current)
                    self.assertTrue(list(backups.glob("shortcuts-*.plist")))
                    current.clear()
                    current.update(changes["after"])
                return plistlib.dumps(current)

            def run(*args):
                with patch.object(sys, "argv", ["manage-macos-shortcuts", *args]), \
                        patch.object(sys, "platform", "darwin"), patch("os.getuid", return_value=501), \
                        patch.object(Path, "home", return_value=Path(home)), \
                        patch.dict(main.__globals__, preferences=preferences, menu_shortcuts=lambda: {},
                                   active_rows=lambda: {"32": (1, 126, 0x840000)}):
                    main()

            run()
            self.assertEqual(current, original)
            self.assertFalse(backups.exists())
            run("--apply")
            self.assertEqual(current["32"], row(126, 0x980000))
            backup, = backups.glob("shortcuts-*.plist")
            run("--restore", str(backup))
            self.assertEqual(current, original)

    def test_saved_destinations_are_reserved_before_login(self):
        for ident, flags in (("79", 0x980000), ("240", 0x9C0000)):
            live = {ident: (1, 123, 0x840000), "510": (0, 123, flags)}
            saved = {"510": row(123, flags)}
            log = []
            self.assertEqual(tool["plan"](saved, live, halves=True, emit=log.append), {})
            self.assertIn("saved for shortcut 510", log[0])
            saved["510"]["enabled"] = False
            self.assertIn(ident, tool["plan"](saved, live, halves=True))

    def test_common_chords_and_expected_owners(self):
        live = {i: (1, key, flags) for i, key, flags in tool["BUILTIN"]}
        live.update({"200": (1, 8, 0x100000), "380": (0, 8, 0x100000)})
        self.assertEqual(list(tool["conflicts"](live, {}, {})), [])
        live.update({"64": (1, 8, 0x100000), "401": (1, 49, 0x100000),
                     "402": (1, 8, 0x040000), "403": (1, 123, 0x980000)})
        saved = {"64": row(8, 0x100000), "380": row(9, 0x100000),
                 "381": {"enabled": True}, "382": dict(row(1, 0x100000), enabled=False)}
        warnings = [message for message, _ in tool["conflicts"](live, saved, {})]
        self.assertEqual(len(warnings), 5)
        self.assertIn("Active macOS shortcut 64 uses Command+C (Ctrl+C)", warnings)
        self.assertIn("Active macOS shortcut 401 uses Command+Space (Spotlight)", warnings)
        self.assertIn("Active macOS shortcut 402 uses Control+C (terminal Ctrl+C)", warnings)
        self.assertIn("Active macOS shortcut 403 uses Option+Command+Left (Move left a space)", warnings)
        self.assertIn("Saved macOS shortcut 380 uses Command+V (Ctrl+V)", warnings)

    def test_saved_conflicts_before_login(self):
        saved = {"60": row(49, 0x040000), "79": row(123, 0x840000)}
        live = {"60": (1, 49, 0x040000), "79": (1, 123, 0x840000)}
        self.assertEqual(list(tool["conflicts"](live, saved, {})), [])
        messages = [msg for msg, _ in tool["conflicts"]({}, saved, {})]
        self.assertIn("Saved macOS shortcut 79 uses Control+Left (terminal arrows)", messages)
        self.assertIn("Saved macOS shortcut 60 uses Control+Space", messages)

    def test_panel_chat_and_word_conflicts(self):
        menus = {"Global": ["@$g", "$@n", "@\r", "~\uf702", "$~\uf703", "~\uf728"]}
        messages = [message for message, _ in tool["conflicts"]({}, {}, menus)]
        for label in ("Go to Folder", "Ctrl+Shift+N", "Ctrl+Enter", "move by word",
                      "select by word", "delete next word"):
            self.assertTrue(any(label in message for message in messages), label)

    def test_menu_modifiers_scopes_and_duplicates(self):
        menus = {"Global": ["@c", "@C", "", "none", "@#1", "@?", "~@\uf702"],
                 "com.google.Chrome.beta": ["$@t", "@$t", "@~$v", "^c", "x"]}
        warnings = [message for message, _ in tool["conflicts"]({}, {}, menus)]
        self.assertEqual(len(warnings), 5)
        self.assertIn("App Shortcuts (Global) assigns Command+C (Ctrl+C)", warnings)
        self.assertIn("App Shortcuts (Global) assigns Option+Command+Left (Move left a space)", warnings)
        self.assertIn("App Shortcuts (com.google.Chrome.beta) assigns Command+Shift+T (Ctrl+Shift+T)", warnings)

    @unittest.skipUnless(sys.platform == "darwin", "macOS preferences unavailable")
    def test_read_only_menu_bridge(self):
        suite = "org.linuxkeyboard.test." + uuid.uuid4().hex
        try:
            subprocess.run(["/usr/bin/defaults", "write", suite, "NSUserKeyEquivalents",
                            "-dict", "Private Menu Title", "@c"], check=True)
            self.assertEqual(tool["menu_shortcuts"]([suite]), {suite: ["@c"]})
        finally:
            subprocess.run(["/usr/bin/defaults", "delete", suite], check=False)

    def test_inherited_space_shortcuts(self):
        saved = {"79": {"enabled": True}, "81": {"enabled": False}}
        live = {"79": (1, 123, 0x840000), "81": (1, 124, 0x840000)}
        changes = tool["plan"](saved, live)
        self.assertEqual(changes, {"79": row(123, 0x980000)})
        self.assertEqual(saved["79"], {"enabled": True})

    def test_halves_and_original_shortcuts_together(self):
        saved = {"240": {"enabled": True}, "242": row(126, 0x840000), "237": row(3, 0x840000)}
        live = {"240": (1, 123, 0x840000), "241": (1, 124, 0x840000),
                "242": (1, 126, 0x840000), "243": (1, 125, 0x840000),
                "79": (1, 123, 0x840000), "237": (1, 3, 0x840000)}
        changes = tool["plan"](saved, live, halves=True)
        self.assertEqual(changes, {"240": row(123, 0x9C0000), "241": row(124, 0x9C0000),
                                   "242": dict(row(126, 0x840000), enabled=False),
                                   "243": dict(row(125, 0x840000), enabled=False),
                                   "79": row(123, 0x980000)})
        updated = {**saved, **changes}
        self.assertEqual(tool["plan"](updated, live, halves=True), {})
        with tempfile.TemporaryDirectory() as folder:
            snapshot = plistlib.loads(tool["backup"](saved, changes, Path(folder)).read_bytes())
        self.assertEqual(tool["restored"](updated, snapshot), saved)
        updated["241"] = row(124, 0x980000)
        with self.assertRaisesRegex(ValueError, "241 changed"):
            tool["restored"](updated, snapshot)

    def test_halves_protect_occupied_disabled_and_custom_rows(self):
        live = {"240": (1, 123, 0x840000), "241": (0, 124, 0x840000),
                "242": (1, 126, 0x980000), "243": (1, 125, 0x840000),
                "500": (1, 123, 0x9C0000)}
        self.assertEqual(tool["plan"]({"243": row(125, 0x980000)}, live, halves=True), {})

    def test_scoped_reversible(self):
        saved = {"32": row(126, 0x840000), "60": row(49, 0x040000), "99": row(5, 0)}
        saved["60"]["value"]["parameters"][0] = 32
        original = deepcopy(saved)
        changes = tool["plan"](saved, {
            "32": (1, 126, 0x840000), "33": (1, 125, 0x840000),
            "60": (1, 49, 0x040000), "61": (1, 49, 0x0C0000), "240": (1, 123, 0x840000)})
        self.assertEqual(saved, original)
        self.assertEqual(set(changes), {"32", "33", "60", "61"})
        self.assertEqual(changes["32"], row(126, 0x980000))
        self.assertEqual(changes["33"], row(125, 0x980000))
        self.assertEqual(changes["60"], dict(saved["60"], enabled=False))
        self.assertFalse(changes["61"]["enabled"])
        with tempfile.TemporaryDirectory() as folder:
            path = tool["backup"](saved, changes, Path(folder))
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            snapshot = plistlib.loads(path.read_bytes())
        updated = {**saved, **changes, "99": row(7, 0)}
        expected = dict(saved, **{"99": row(7, 0)})
        self.assertEqual(tool["restored"](updated, snapshot), expected)
        self.assertEqual(tool["restored"](expected, snapshot), expected)
        updated["60"] = row(51, 0)
        with self.assertRaisesRegex(ValueError, "changed"):
            tool["restored"](updated, snapshot)

    def test_skip_custom_disabled_occupied_and_stale(self):
        self.assertEqual(tool["plan"]({"81": row(124, 0x980000)}, {
            "32": (0, 126, 0x840000), "33": (1, 125, 0x840000), "999": (1, 125, 0x980000),
            "79": (1, 123, 0x820000), "81": (1, 124, 0x840000),
            "60": (0, 49, 0x040000), "61": (1, 34, 0x040000)}), {})

    def test_reject_foreign_backup(self):
        with self.assertRaises(ValueError):
            tool["restored"]({}, {"previous": {"99": {}}, "installed": {"60": {}}})

    @unittest.skipUnless(sys.platform == "darwin", "macOS preferences unavailable")
    def test_bridge_in_temporary_suite(self):
        suite = "org.linuxkeyboard.test." + uuid.uuid4().hex
        bridge = tool["BRIDGE"].replace("com.apple.symbolichotkeys", suite)
        self.assertIn(suite, bridge)
        def run(data=b""):
            return subprocess.check_output(["/usr/bin/swift", "-e", bridge], input=data)
        try:
            self.assertEqual(plistlib.loads(run()), {})
            changes = {"32": row(126, 0x980000)}
            patch = plistlib.dumps({"before": {}, "after": changes})
            run(patch)
            self.assertEqual(plistlib.loads(run()), changes)
            with self.assertRaises(subprocess.CalledProcessError):
                run(patch)
            run(plistlib.dumps({"before": changes, "after": {}}))
            self.assertEqual(plistlib.loads(run()), {})
        finally:
            subprocess.run(["/usr/bin/defaults", "delete", suite], check=False)
