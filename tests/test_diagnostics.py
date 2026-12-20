"""Use synthetic profiles and real shells with disposable startup files."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/diagnose-bindings"


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.settings = self.home / ".config/linux-keyboard-for-macos"
        self.settings.mkdir(parents=True)
        self.env = dict(PATH=os.environ["PATH"], HOME=temp.name, ZDOTDIR=temp.name,
                        TERM="xterm-256color", TERM_PROGRAM="Apple_Terminal",
                        INPUTRC="/dev/null", CFFIXED_USER_HOME=temp.name)

    def report(self, *args):
        return subprocess.check_output([SCRIPT, *args], env=self.env, text=True, timeout=30)

    def test_setup_guidance(self):
        def inspect(data):
            return subprocess.check_output([SCRIPT, "guidance"], input=json.dumps(data),
                                           env=self.env, text=True)
        for setup, issue in (("accessibility", "Accessibility"), ("input_monitoring", "Input Monitoring"),
                             ("services", "background services"), ("driver_extension", "driver approval")):
            with self.subTest(setup=setup):
                result = inspect({"current_setup": setup})
                self.assertIn("FAIL", result)
                self.assertIn(issue, result)
        self.assertIn("unavailable", inspect({}))
        data = {"current_setup": "none", "core_service_daemon_state": {"virtual_hid_keyboard_ready": True}}
        self.assertIn("PASS", inspect(data))
        data["core_service_daemon_state"]["virtual_hid_keyboard_ready"] = False
        self.assertIn("WARN", inspect(data))
        data["current_alert"] = "driver_version_mismatched"
        self.assertIn("version mismatch", inspect(data))
        data["console_user_server_karabiner_json_permission_error"] = True
        self.assertIn("cannot read", inspect(data))

    def exercise(self, shell, override):
        (self.settings / "shell-bindings.json").write_text(json.dumps({shell: {}}))
        (self.settings / "options.json").write_text('{"linux_terminal_keys":true}')
        rc = self.home / ("." + shell + "rc")
        rc.write_text("echo private-startup-text\n" +
                      (ROOT / f"config/{shell}rc-snippet.{shell}").read_text() +
                      (ROOT / f"config/terminal-keys.{shell}").read_text())
        (self.home / ".bash_profile").write_text('. "$HOME/.bashrc"\n')
        output = self.report("shells")
        self.assertIn(f"PASS\t{shell} interactive loads all 25", output)
        self.assertNotIn("private-startup-text", output)
        self.assertIn(f"PASS\t{shell} login loads all 25", output)
        rc.write_text(rc.read_text() + "\n" + override + "\n")
        output = self.report("shells")
        self.assertIn(f"WARN\t{shell} interactive missing or overridden", output)
        self.assertIn("forward-word", output)
        self.assertNotIn("private-startup-text", output)

    def test_bash(self):
        self.exercise("bash", r"""bind '"\e[1;5C": backward-char'""")

    @unittest.skipUnless(shutil.which("zsh"), "requires zsh")
    def test_zsh(self):
        self.exercise("zsh", "bindkey '^[[1;5C' backward-char")

    def test_profile_and_app_scope(self):
        live = self.home / ".config/karabiner/karabiner.json"
        live.parent.mkdir()
        config = json.loads((ROOT / "config/karabiner.json").read_text())
        live.write_text(json.dumps(config))
        args = ["profiles", "Linux", "terminal=com.apple.Terminal", "browser=com.google.Chrome.beta",
                "browser=org.example.Browser"]
        output = self.report(*args)
        self.assertNotIn("WARN", output)
        self.assertIn("matches terminal rules", output)
        self.assertIn("matches browser rules", output)
        self.assertIn("no dedicated browser rules", output)
        profile = next(p for p in config["profiles"] if p["name"] == "Linux")
        rules = profile["complex_modifications"]["rules"]
        extra = deepcopy(rules[0]["manipulators"][0])
        extra.pop("conditions")
        extra["to"] = [{"key_code": "a"}]
        rules.insert(0, {"description": "extra", "manipulators": [extra]})
        live.write_text(json.dumps(config))
        self.assertIn("rule 1 overlaps terminal:", self.report(*args))
        extra["conditions"] = [{"type": "frontmost_application_if", "bundle_identifiers": ["^example$"]}]
        live.write_text(json.dumps(config))
        self.assertNotIn("overlaps", self.report(*args))
        profile["simple_modifications"].append(profile["simple_modifications"][0])
        rules[1]["manipulators"][0]["to"] = [{"key_code": "a"}]
        live.write_text(json.dumps(config))
        output = self.report(*args)
        self.assertIn("duplicate or changed modifier", output)
        self.assertIn("WARN\tcom.apple.Terminal has", output)

    def test_editor_focus(self):
        check = runpy.run_path(str(ROOT / "scripts/manage-editor-keybindings"))["conflict_keys"]
        ref = [{"key": "cmd+c", "when": "terminalFocus", "command": "send"}]
        for scope, match in (("terminalFocus && terminalTextSelected", True),
                             ("editorTextFocus && !terminalFocus", False),
                             ("!terminalFocus", False), ("", True)):
            custom = {"key": "cmd+c", "when": scope, "command": "custom"}
            self.assertEqual(check([custom], ref), ["cmd+c"] if match else [])
