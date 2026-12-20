"""Install the documented options and all owned components in a disposable home."""

import json
import os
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
                return {p: p.read_bytes() for base in (home / ".config", home / "Library/Application Support")
                        for p in base.rglob("*") if p.is_file()}

            before = settings()
            run("install-karabiner-config.sh", "--preview", "Linux")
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
                    settings = json.loads(example)
                    settings["tap_super"] = True
                    settings["linux_terminal_keys"] = True
                    settings["linux_editor_terminal_keys"] = True
                    options.write_text(json.dumps(settings))
            self.assertIn("Apple_Terminal", (options.parent / "bashrc.bash").read_text())
            self.assertIn("Apple_Terminal", (options.parent / "zshrc.zsh").read_text())
            self.assertIn("Apple_Terminal:*|vscode:*", (options.parent / "zshrc.zsh").read_text())
            for profile in json.loads(live.read_text())["profiles"]:
                if profile["name"].startswith("Linux"):
                    self.assertTrue(any("terminal: Linux word deletion" in rule["description"]
                                        for rule in profile["complex_modifications"]["rules"]))
            self.assertEqual(run(manager, "active"), "Linux (except UTM)")
            run(manager, "uninstall")
            for tool in bindings:
                run(tool, "uninstall")
            run("scripts/manage-shell-bindings", "uninstall", "both")
            self.assertEqual(json.loads(live.read_text()), original)
            for path in files:
                self.assertEqual(path.read_text(), previous)
            self.assertTrue(json.loads(options.read_text())["tap_super"])
