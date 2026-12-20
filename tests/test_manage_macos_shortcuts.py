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
                        patch.dict(main.__globals__, preferences=preferences,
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
