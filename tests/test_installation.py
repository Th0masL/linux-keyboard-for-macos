"""Install the documented options and all owned components in a disposable home."""

import json
import os
import plistlib
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class InstallationTests(unittest.TestCase):
    def test_preview_upgrade_and_remove(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            env = dict(HOME=folder, CFFIXED_USER_HOME=folder, PATH=os.environ["PATH"],
                       PYTHONDONTWRITEBYTECODE="1")

            def run(tool, *args):
                result = subprocess.run([ROOT / tool, *args], env=env, text=True, capture_output=True,
                                        timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result.stdout.strip()

            options = home / ".config/linux-keyboard-for-macos/options.json"
            options.parent.mkdir(parents=True)
            section = (ROOT / "README.md").read_text(encoding="utf-8").split("### Local settings", 1)[1]
            example = section.split("```json\n", 1)[1].split("```", 1)[0]
            options.write_text(example)
            live = home / ".config/karabiner/karabiner.json"
            live.parent.mkdir(parents=True)
            original = {"global": {"show_in_menu_bar": True},
                        "profiles": [{"name": "Default", "selected": True, "custom": 17}]}
            live.write_text(json.dumps(original))
            files = [home / f"Library/Application Support/{app}/User/keybindings.json"
                     for app in ("Code", "VSCodium")]
            previous = '[{"key":"alt+t","command":"unrelated"}]\n'
            for path in files:
                path.parent.mkdir(parents=True)
                path.write_text(previous)
            manager = "scripts/manage-karabiner-profile"
            bindings = ["scripts/manage-appkit-keybindings", "scripts/manage-editor-keybindings"]
            # Use the individual managers. The outer installer can also
            # select a profile through a real Karabiner service on macOS.
            def settings():
                # macOS command line tools may populate Library/Caches.
                folders = (home / ".config", home / "Library/Application Support", home / "Library/KeyBindings")
                return {p: p.read_bytes() for base in folders
                        for p in base.rglob("*") if p.is_file()}

            before = settings()
            preview = run("install-karabiner-config.sh", "--preview", "Linux")
            for component in ("AppKit", "VS Code", "VSCodium"):
                self.assertIn("Would update " + component, preview)
            self.assertEqual(before, settings())
            for index in range(2):
                run(manager, "install", "Linux")
                run(manager, "check")
                for name in ("Linux", "Linux (except UTM)"):
                    run(manager, "repository-check", name)
                for tool in bindings:
                    run(tool, "install")
                    run(tool, "check")
                run("scripts/manage-shell-bindings", "install", "both")
                if not index:
                    content = json.loads(live.read_text())
                    for profile in content["profiles"]:
                        profile["selected"] = profile["name"] == "Linux (except UTM)"
                    live.write_text(json.dumps(content))
                    new_options = json.loads(example)
                    new_options["tap_super"] = True
                    new_options["terminal_home_end"] = True
                    new_options["linux_terminal_keys"] = True
                    new_options["linux_editor_terminal_keys"] = True
                    options.write_text(json.dumps(new_options))
                    unchanged = {path: path.read_bytes() for path in options.parent.iterdir()}
                    preview = run("install-karabiner-config.sh", "--preview", "Linux")
                    self.assertIn("Would refresh", preview)
                    self.assertEqual(unchanged, {path: path.read_bytes() for path in options.parent.iterdir()})
            self.assertIn("Apple_Terminal", (options.parent / "bashrc.bash").read_text())
            self.assertIn("Apple_Terminal", (options.parent / "zshrc.zsh").read_text())
            self.assertIn("Apple_Terminal:*|vscode:*", (options.parent / "zshrc.zsh").read_text())
            for profile in json.loads(live.read_text())["profiles"]:
                if profile["name"].startswith("Linux"):
                    self.assertTrue(any("terminal: xterm Home and End" in rule["description"]
                                        for rule in profile["complex_modifications"]["rules"]))
                    self.assertTrue(any("terminal: Linux word deletion" in rule["description"]
                                        for rule in profile["complex_modifications"]["rules"]))
            self.assertEqual(run(manager, "active"), "Linux (except UTM)")
            # A user edit to an owned block must be caught before a real install.
            normal = files[0].read_text()
            files[0].write_text(normal.replace("terminalFocus", "customFocus", 1))
            before = settings()
            result = subprocess.run([ROOT / "install-karabiner-config.sh", "--preview", "Linux"],
                                    env=env, text=True, capture_output=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("was edited", result.stderr)
            self.assertEqual(before, settings())
            files[0].write_text(normal)
            run(manager, "uninstall")
            for tool in bindings:
                run(tool, "uninstall")
            run("scripts/manage-shell-bindings", "uninstall", "both")
            self.assertEqual(json.loads(live.read_text()), original)
            for path in files:
                self.assertEqual(path.read_text(), previous)
            self.assertTrue(json.loads(options.read_text())["tap_super"])

    def test_installer_round_trip(self):
        # Exercise the entry point with real file managers but no contact
        # with the current desktop, Karabiner service or system preferences.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            home = root / "home"
            home.mkdir()
            env = dict(HOME=str(home), CFFIXED_USER_HOME=str(home), PATH=os.environ["PATH"],
                       PYTHONDONTWRITEBYTECODE="1")
            for item in ("config", "scripts", "generate-karabiner"):
                (root / item).symlink_to(ROOT / item)
            installer = (ROOT / "install-karabiner-config.sh").read_text()
            start = installer.index('CLI="/Applications/')
            end = installer.index("DEFAULT_PROFILE=", start)
            installer = installer[:start] + 'CLI="$HERE/cli"\n' + installer[end:]
            installer = installer.replace('$(uname -s)', "test-platform")
            self.assertNotIn("karabiner_cli", installer.split("DEFAULT_PROFILE=")[0])
            for name, script in {
                "install": installer,
                "cli": '#!/bin/sh\necho Linux\n',
                "verify-macos-setup.sh": '#!/bin/sh\nexit 0\n',
            }.items():
                (root / name).write_text(script)
                (root / name).chmod(0o700)

            def run(*args, fail=False):
                result = subprocess.run([root / "install", *args], env=env, input="", text=True,
                                        capture_output=True, timeout=30)
                if fail:
                    self.assertNotEqual(result.returncode, 0)
                else:
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result.stdout + result.stderr

            live = home / ".config/karabiner/karabiner.json"
            native = home / "Library/KeyBindings/DefaultKeyBinding.dict"
            shell = home / ".config/linux-keyboard-for-macos"
            editor = home / "Library/Application Support/Code/User/keybindings.json"
            editor.parent.mkdir(parents=True)
            self.assertIn("--restore-last", run("--help"))
            run("--restore", fail=True)
            self.assertFalse(live.exists())
            run("--install-shell-bindings", "both")
            run("Linux")
            files = [live, native, editor, shell / "bashrc.bash", shell / "zshrc.zsh", shell / "inputrc"]
            installed = {f: f.read_bytes() for f in files}
            self.assertEqual([p["name"] for p in json.loads(live.read_bytes())["profiles"]],
                             ["Default", "Linux", "Linux (except UTM)"])
            run("Linux")
            self.assertEqual(installed, {f: f.read_bytes() for f in files})
            def snapshot():
                return {p: p.read_bytes() for base in (home / ".config", home / "Library/Application Support",
                                                       home / "Library/KeyBindings")
                        for p in base.rglob("*") if p.is_file()}

            before = snapshot()
            run("--preview-uninstall")
            self.assertEqual(before, snapshot())
            for path, modified in [(editor, editor.read_bytes().replace(b"terminalFocus", b"customFocus", 1)),
                                   (shell / "inputrc", b"# custom"),
                                   (native, b"invalid plist")]:
                path.write_bytes(modified)
                changed = snapshot()
                run("--uninstall", fail=True)
                self.assertEqual(changed, snapshot())
                path.write_bytes(installed[path])
            run("--uninstall")
            after = snapshot()
            run("--preview-restore")
            self.assertEqual(after, snapshot())
            editor.write_bytes(b"[]")
            self.assertIn("configuration changed", run("--restore-last", fail=True))
            self.assertEqual(editor.read_bytes(), b"[]")
            editor.unlink()
            run("--restore-last")
            self.assertEqual(installed, {f: f.read_bytes() for f in files})
            run("--restore-last", fail=True)
            run("--uninstall")
            self.assertEqual([p["name"] for p in json.loads(live.read_bytes())["profiles"]], ["Default"])
            for path in files[1:]:
                self.assertFalse(path.exists(), path)

            # A second installation must preserve existing profile order,
            # missing optional flags, custom shortcuts and shell startup files.
            original = {"global": {"show_in_menu_bar": True}, "profiles": [
                {"name": "Linux", "custom": True}, {"name": "Work", "selected": True},
                {"name": "Travel", "devices": []}]}
            live.write_text(json.dumps(original))
            old = '// personal shortcut\n[{"key":"alt+t","command":"unrelated"}]\n'
            editor.write_text(old)
            native.parent.mkdir(parents=True, exist_ok=True)
            original_native = {"\uf729": "scrollToBeginningOfDocument:", "~a": "custom:"}
            native.write_bytes(plistlib.dumps(original_native))
            rc = home / ".zshrc"
            rc.write_text("# existing settings\n")
            run("--install-shell-bindings", "both")
            run("Linux")
            run("Linux")
            # A no-op reinstall must keep the original undo point.
            run("--restore-last")
            self.assertEqual(json.loads(live.read_bytes()), original)
            self.assertEqual(editor.read_text(), old)
            run("Linux")
            run("--uninstall", "Linux")
            self.assertEqual(json.loads(live.read_bytes()), original)
            self.assertEqual(editor.read_text(), old)
            self.assertEqual(plistlib.loads(native.read_bytes()), original_native)
            self.assertEqual(rc.read_text(), "# existing settings\n")
