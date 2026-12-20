"""Portable shell installation and interactive line-editing tests."""

import json
import os
from pathlib import Path
import pty
import runpy
import select
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "install-karabiner-config.sh"
SESSIONS = runpy.run_path(str(ROOT / "scripts/check-terminal-sessions"))


class ShellTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        # Keep fixture prompts independent of Homebrew on the test host.
        path = "/usr/bin:/bin:/usr/sbin:/sbin" if os.uname().sysname == "Darwin" else os.environ["PATH"]
        self.env = dict(HOME=temp.name, PATH=path, TERM="xterm-256color",
                        HISTFILE="/dev/null", INPUTRC="/dev/null", LC_ALL="C")

    def manage(self, action, *shell, success=True):
        result = subprocess.run([INSTALL, f"--{action}-shell-bindings", *shell],
                                env=self.env, text=True, capture_output=True, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout

    def interactive(self, action, answers, shell="both"):
        master, slave = pty.openpty()
        try:
            proc = subprocess.Popen([INSTALL, f"--{action}-shell-bindings", shell],
                                    env=self.env, stdin=slave, stdout=slave, stderr=slave)
            self.addCleanup(proc.wait)
            self.addCleanup(proc.kill)
            replies = iter(answers.splitlines())
            sent = 0
            deadline = time.monotonic() + 10
            output = b""
            while time.monotonic() < deadline:
                if select.select([master], [], [], 0.1)[0]:
                    output += os.read(master, 4096)
                    if output.count(b"[y/N]") > sent:
                        os.write(master, next(replies).encode() + b"\n")
                        sent += 1
                elif proc.poll() is not None:
                    break
            self.assertEqual(proc.poll(), 0, output)
            return output.decode()
        finally:
            os.close(slave)
            os.close(master)

    def test_confirm_separately_and_skip_existing(self):
        zsh = self.home / ".zshrc"
        bash = self.home / ".bashrc"
        original = b"# existing without newline"
        zsh.write_bytes(original)
        zsh.chmod(0o640)
        output = self.interactive("install", "yes\n\n")
        self.assertEqual(output.count("[y/N]"), 2)
        self.assertTrue(zsh.read_bytes().startswith(original + b"\n"))
        self.assertEqual(zsh.stat().st_mode & 0o777, 0o640)
        self.assertEqual(next(self.home.glob(".zshrc.backup.*")).read_bytes(), original)
        self.assertFalse(bash.exists())
        self.assertFalse((self.home / ".bash_profile").exists())
        output = self.interactive("install", "Y\nyes\n")
        self.assertEqual(output.count("[y/N]"), 2)
        self.assertIn('then . "$HOME/.bashrc"', (self.home / ".bash_profile").read_text())
        self.assertIn("bashrc.bash", bash.read_text())
        self.assertNotIn("[y/N]", self.interactive("install", "yes\n"))
        self.assertEqual(zsh.read_text().count("&& . "), 1)
        self.manage("check")
        self.manage("uninstall")
        self.assertTrue(bash.exists())

    def suggest(self, replies, status=0, interactive=True):
        with patch.dict(os.environ, self.env, clear=True):
            manager = runpy.run_path(str(ROOT / "scripts/manage-shell-bindings"))
            with patch("sys.stdin") as stdin, patch("sys.stdout") as stdout, \
                    patch("subprocess.run") as check:
                stdin.isatty.return_value = stdout.isatty.return_value = interactive
                stdin.readline.side_effect = replies
                check.return_value.returncode = status
                manager["suggest_options"](False)
                self.assertEqual(stdin.readline.call_count, len(replies))
                return check.called

    def test_upgrade_refresh_only_updates_managed_shells(self):
        self.manage("install", "zsh")
        (self.directory / "options.json").write_text('{"linux_terminal_keys":true}')
        refresh = [ROOT / "scripts/manage-shell-bindings", "refresh"]
        subprocess.run(refresh, env=self.env, check=True, capture_output=True)
        snippet = self.directory / "zshrc.zsh"
        self.assertIn("Apple_Terminal", snippet.read_text())
        self.assertFalse((self.directory / "bashrc.bash").exists())
        self.assertFalse((self.home / ".zshrc").exists())
        snippet.write_text("# custom")
        self.assertNotEqual(subprocess.run(refresh, env=self.env, capture_output=True).returncode, 0)
        self.assertEqual(snippet.read_text(), "# custom")

    def test_suggest_preserves_options_and_refreshes_only_managed_shells(self):
        self.manage("install", "zsh")
        options = self.directory / "options.json"
        original = b'{"tap_super":true, "pinned":{"1":"com.apple.Terminal"}}'
        options.write_bytes(original)
        self.suggest(["yes\n", "\n"])
        expected = dict(json.loads(original), linux_terminal_keys=True)
        self.assertEqual(json.loads(options.read_bytes()), expected)
        self.assertEqual(next(self.directory.glob("options.json.backup.*")).read_bytes(), original)
        self.assertIn("Apple_Terminal", (self.directory / "zshrc.zsh").read_text())
        self.assertFalse((self.directory / "bashrc.bash").exists())
        self.assertFalse((self.home / ".zshrc").exists())
        self.suggest(["y\n"])
        self.assertIn("Apple_Terminal:*|vscode:*", (self.directory / "zshrc.zsh").read_text())
        self.assertFalse(self.suggest([]))

    def test_suggest_skips_disabled_and_unconfirmed_options(self):
        options = self.directory / "options.json"
        self.suggest([], status=1)
        self.suggest([], interactive=False)
        self.suggest(["no\n", "\n"])
        self.assertFalse(options.exists())
        self.directory.mkdir(exist_ok=True, parents=True)
        options.write_text('{"disable_groups":["terminal"],"linux_editor_terminal_keys":false}')
        self.assertFalse(self.suggest([]))
        options.write_text('{"linux_terminal_keys":false}')
        self.suggest(["y\n"])
        self.assertEqual(json.loads(options.read_text()),
                         {"linux_terminal_keys": False, "linux_editor_terminal_keys": True})

    def test_suggest_rolls_back_after_managed_file_edit(self):
        self.manage("install", "bash")
        bash = self.directory / "bashrc.bash"
        bash.write_text("# custom")
        with self.assertRaisesRegex(ValueError, "managed file edited"):
            self.suggest(["y\n", "y\n"])
        self.assertFalse((self.directory / "options.json").exists())
        self.assertEqual(bash.read_text(), "# custom")

    def test_existing_bashrc_offers_login_profile_separately(self):
        rc = self.home / ".bashrc"
        rc.write_text("source ~/.config/linux-keyboard-for-macos/bashrc.bash\n")
        login = self.home / ".bash_profile"
        output = self.interactive("install", "\n", "bash")
        self.assertIn(f"Create {login}", output)
        self.assertFalse(login.exists())
        self.interactive("install", "y\n", "bash")
        self.assertNotIn("login shell", self.manage("check", "bash"))
        self.assertNotIn("[y/N]", self.interactive("install", "", "bash"))
        # A noninteractive login should leave interactive startup code alone.
        rc.write_text("echo loaded\n")
        result = subprocess.run(["bash", "--noprofile", "-c", '. "$HOME/.bash_profile"'],
                                env=self.env, capture_output=True, check=True)
        self.assertEqual(result.stdout, b"")

    def test_existing_login_files_remain_manual(self):
        (self.home / ".bashrc").write_text("source ~/.config/linux-keyboard-for-macos/bashrc.bash\n")
        for name in (".profile", ".bash_login", ".bash_profile"):
            with self.subTest(name=name):
                login = self.home / name
                login.write_text("# existing\n")
                output = self.interactive("install", "", "bash")
                self.assertIn(f"add this to {login}", output)
                self.assertNotIn("[y/N]", output)
                self.assertEqual(login.read_text(), "# existing\n")
                login.unlink()
                self.assertFalse((self.home / ".bash_profile").exists())

    def test_ignore_unrelated_styles(self):
        rc = self.home / ".zshrc"
        rc.write_text("zstyle ':vcs_info:git:*' formats '%b '\n"
                      "zstyle ':completion:*' menu select\n")
        self.assertNotIn("Warning:", self.manage("install", "zsh"))
        rc.write_text("zstyle '*' word-style standard\n")
        self.assertIn(".zshrc:1  zstyle", self.manage("install", "zsh"))

    @unittest.skipUnless(os.uname().sysname == "Darwin" and Path("/usr/bin/pico").exists(),
                         "requires Apple's Pico")
    def test_pico_recommendation_uses_path_without_starting_editor(self):
        executable = self.home / "nano"
        executable.symlink_to("/usr/bin/pico")
        self.env["PATH"] = str(self.home) + os.pathsep + self.env["PATH"]
        output = self.manage("install", "zsh")
        self.assertIn("brew install nano", output)
        self.assertIn("check-terminal-sessions --linux-keys", output)
        self.assertNotIn("brew install nano", self.manage("check", "zsh", success=False))
        executable.unlink()
        executable.write_text('#!/bin/sh\ntouch "$HOME/editor-started"\n')
        executable.chmod(0o700)
        self.assertNotIn("brew install nano", self.manage("install", "zsh"))
        self.assertFalse((self.home / "editor-started").exists())

    def test_decline_and_preserve_symlink(self):
        target = self.home / "dotfile"
        target.write_text("# custom\n")
        rc = self.home / ".zshrc"
        rc.symlink_to(target)
        self.interactive("install", "n\n", "zsh")
        self.assertEqual(target.read_text(), "# custom\n")
        self.assertFalse(list(self.home.glob("*.backup.*")))
        self.interactive("install", "y\n", "zsh")
        self.assertTrue(rc.is_symlink())
        self.assertIn("zshrc.zsh", target.read_text())

    @property
    def directory(self):
        return self.home / ".config/linux-keyboard-for-macos"

    def test_round_trip(self):
        personal = [self.home / name for name in
                    (".profile", ".bashrc", ".zshrc", ".inputrc")]
        original = b"# keep me\r\nexport CUSTOM=1"
        for file in personal:
            file.write_bytes(original)
        output = self.manage("install")
        self.assertIn(f"Add this line to {self.home}/.bashrc", output)
        self.assertIn(f"Add this line to {self.home}/.zshrc", output)
        self.assertIn(str(self.home / ".profile"), output)
        self.assertFalse((self.home / ".bash_profile").exists())
        self.assertEqual(self.manage("install"), output[output.index("Add this line"):])
        self.manage("check", success=False)
        self.assertEqual((self.directory / "inputrc").read_bytes(),
                         (ROOT / "config/inputrc-snippet").read_bytes())
        self.manage("uninstall")
        self.assertFalse(list(self.directory.iterdir()))
        self.assertFalse(list(self.home.glob(".*.backup.*")))
        for file in personal:
            self.assertEqual(file.read_bytes(), original)
        self.manage("uninstall")

    def test_binding_warnings_are_advisory_and_redacted(self):
        samples = {
            ".bashrc": "bind '\"\\C-w\": unix-word-rubout' # private-value",
            ".bash_login": "export INPUTRC=~/.custom",
            ".bash_profile": "set -o readline",
            ".profile": "source ~/linux-keyboard/old",
            ".inputrc": r'"\e[1;5D": backward-word',
            ".custom": r'"\e[3~": delete-char',
        }
        self.env["INPUTRC"] = str(self.home / ".custom")
        for name, line in samples.items():
            (self.home / name).write_text("# ignored bind\n" + line + "\n")
        output = self.manage("install", "bash")
        self.assertIn("Warning: possible shell binding conflicts", output)
        self.assertNotIn("private-value", output)
        for name, line in samples.items():
            self.assertIn(f"{name}:2 ", output)
            self.assertNotIn(f"{name}:1 ", output)
            self.assertEqual((self.home / name).read_text(), "# ignored bind\n" + line + "\n")
        for term in ("bind", "INPUTRC", "readline", "linux-keyboard", "unix-word-rubout",
                     "backward-word", "delete-char", r"\e[1;5D", r"\e[3~", r"\C-w"):
            self.assertIn(term, output)
        with (self.home / ".bashrc").open("a") as stream:
            stream.write("source ~/.config/linux-keyboard-for-macos/bashrc.bash\n")
        self.assertIn("Warning:", self.manage("check", "bash"))
        self.assertNotIn("Warning:", self.manage("uninstall"))

    def test_meta_and_line_kill_warnings(self):
        bindings = [r"\eb", r"\ef", r"\C-u", r"\C-k"]
        (self.home / ".inputrc").write_text("".join(f'"{key}": custom\n' for key in bindings))
        output = self.manage("install", "bash")
        for key in bindings:
            self.assertIn(key, output)

    def test_zsh_warnings_respect_zdotdir_and_ignore_comments(self):
        folder = self.home / "dotfiles"
        folder.mkdir()
        self.env["ZDOTDIR"] = str(folder)
        (self.home / ".bashrc").write_text("bind something\n")
        rc = folder / ".zshrc"
        rc.write_text("   # bindkey ^W\nexport FLAG=1 # WORDCHARS\n"
                      "source ~/.config/linux-keyboard-for-macos/zshrc.zsh\n")
        self.assertNotIn("Warning:", self.manage("install", "zsh"))
        with rc.open("a") as stream:
            stream.write("bindkey '^[[1;5C' forward-word\nzle -N custom\n"
                         "zstyle ':zle:*' word-style shell\nWORDCHARS=''\n"
                         "bindkey '^W' backward-kill-word\nbindkey '^[d' kill-word\n"
                         "bindkey '^[[1;5A' history-search-backward\n")
        output = self.manage("check")
        self.assertNotIn(".bashrc", output)
        for term in ("bindkey", "forward-word", "zle", "zstyle", "WORDCHARS", "^W",
                     "kill-word", "^[d", "history-search", "^[[1;5C"):
            self.assertIn(term, output)
        self.assertIn(f"{rc}:4 ", output)

    def test_source_detection(self):
        bash = self.home / ".bashrc"
        login = self.home / ".bash_profile"
        login.write_text('if [ -f ~/.bashrc ]; then\n    source ~/.bashrc\nfi\n')
        bash.write_text('# source ~/.config/linux-keyboard-for-macos/bashrc.bash\n')
        output = self.manage("install", "bash")
        self.assertIn("Add this line", output)
        self.assertNotIn("login shell", output)
        for command in ('source ~/.config/linux-keyboard-for-macos/bashrc.bash',
                        '. "${HOME}/.config/linux-keyboard-for-macos/bashrc.bash"  # custom',
                        f'source "{self.directory}/bashrc.bash"'):
            bash.write_text(command + "\n")
            self.assertNotIn("Add this line", self.manage("install", "bash"))
            self.manage("check", "bash")
        self.assertIn("Remove the source line", self.manage("uninstall"))
        self.assertEqual(bash.read_text(), command + "\n")

    def test_no_startup_files_created(self):
        output = self.manage("install")
        self.assertIn("login shell", output)
        self.manage("uninstall")
        for name in (".bashrc", ".bash_profile", ".bash_login", ".profile", ".zshrc", ".inputrc"):
            self.assertFalse((self.home / name).exists(), name)

    def test_only_missing_shell_is_printed(self):
        (self.home / ".zshrc").write_text("source ~/.config/linux-keyboard-for-macos/zshrc.zsh\n")
        output = self.manage("install")
        self.assertIn(f"Add this line to {self.home}/.bashrc", output)
        self.assertNotIn(f"Add this line to {self.home}/.zshrc", output)
        self.assertIn("Found zsh source line", output)
        self.manage("check", success=False)

    def test_failed_record_write_rolls_back_managed_files(self):
        from unittest.mock import patch
        with patch.dict(os.environ, self.env, clear=True):
            manager = runpy.run_path(str(ROOT / "scripts/manage-shell-bindings"))
            write = manager["write"]

            def fail_record(path, data):
                if path.name == "shell-bindings.json":
                    raise OSError("failed to save")
                write(path, data)

            with patch.dict(manager["manage"].__globals__, write=fail_record):
                with self.assertRaisesRegex(OSError, "failed to save"):
                    manager["manage"]("install", "both")
        self.assertFalse(list(self.directory.iterdir()))

    def test_previous_inline_installation(self):
        rc = self.home / ".zshrc"
        inline = "# >>> linux-keyboard-for-macos >>>\nold\n# <<< linux-keyboard-for-macos <<<\n"
        rc.write_text(inline)
        self.directory.mkdir(parents=True)
        (self.directory / "shell-bindings.json").write_text(json.dumps({
            "zsh": {str(rc): {"block": inline, "destination": str(rc), "created": True}}}))
        output = self.manage("install", "zsh")
        self.assertIn("inline", output)
        self.assertIn("Add this line", output)
        self.manage("uninstall")
        self.assertEqual(rc.read_text(), inline)

    def test_unmanaged_file_is_preserved(self):
        self.directory.mkdir(parents=True)
        path = self.directory / "bashrc.bash"
        path.write_text("personal")
        self.manage("install", success=False)
        self.assertEqual(path.read_text(), "personal")
        self.assertFalse((self.directory / "zshrc.zsh").exists())

    def test_edited_file_prevents_partial_uninstall(self):
        self.manage("install")
        bash = self.directory / "bashrc.bash"
        edited = bash.read_bytes().replace(b"clear-screen", b"my-widget")
        bash.write_bytes(edited)
        for action in ("install", "check", "uninstall"):
            self.manage(action, success=False)
            self.assertEqual(bash.read_bytes(), edited)
            self.assertTrue((self.directory / "zshrc.zsh").exists())

    def test_zdotdir_symlink_and_shell_selection(self):
        self.env["ZDOTDIR"] = str(self.home / "dotfiles")
        self.home.joinpath("dotfiles").mkdir()
        rc = self.home / "dotfiles/.zshrc"
        target = self.home / "source"
        text = '[[ -r ~/.config/linux-keyboard-for-macos/zshrc.zsh ]] && source ~/.config/linux-keyboard-for-macos/zshrc.zsh\n'
        target.write_text(text)
        rc.symlink_to(target)
        self.assertNotIn("Add this line", self.manage("install", "zsh"))
        self.assertFalse((self.directory / "bashrc.bash").exists())
        self.manage("check", "zsh")
        self.manage("check", "bash", success=False)
        self.manage("uninstall", "zsh")
        self.assertTrue(rc.is_symlink())
        self.assertEqual(target.read_text(), text)

    def test_readline_snippet_matches_bash(self):
        lines = (ROOT / "config/inputrc-snippet").read_text().splitlines()
        bash = (ROOT / "config/bashrc-snippet.bash").read_text()
        self.assertEqual([line for line in lines if line.startswith('"')],
                         [line.strip()[6:-1] for line in bash.splitlines() if "bind '" in line])

    def exercise(self, shell, startup, linux_keys=False, settings=None, before="", after=""):
        if linux_keys:
            self.directory.mkdir(parents=True)
            program = self.env.setdefault("TERM_PROGRAM", "Apple_Terminal")
            setting = "linux_editor_terminal_keys" if program == "vscode" else "linux_terminal_keys"
            (self.directory / "options.json").write_text(json.dumps(settings or {setting: True}))
        if startup == ".inputrc":
            shutil.copyfile(ROOT / "config/inputrc-snippet", self.home / startup)
            self.env["INPUTRC"] = str(self.home / startup)
            command = ":"
        else:
            output = self.manage("install", shell)
            lines = [line.strip() for line in output.splitlines() if line.startswith(("  [", "  if ["))]
            (self.home / f".{shell}rc").write_text(before + lines[0] + "\n" + after)
            if startup == ".bash_profile":
                (self.home / startup).write_text(lines[1] + "\n")
            self.assertEqual("Warning:" in self.manage("check", shell), bool(before))
            command = f"source ./{startup}"
        init = self.home / "init"
        init.write_text(f"""{command}
emit() {{ printf '%s\\n' "$*" >> results; echo LINE_SAVED; }}
PS1='READY> '
""")
        master, slave = pty.openpty()
        args = ["bash", "--noprofile", "--norc", "-i"] if shell == "bash" else ["zsh", "-fi"]
        proc = subprocess.Popen(args, cwd=self.home, env=self.env, stdin=slave, stdout=slave,
                                stderr=slave, start_new_session=True)
        # Close the PTY before waiting. macOS can block draining a final redraw.
        self.addCleanup(proc.wait, timeout=5)
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        self.addCleanup(proc.kill)

        def send(data):
            os.write(master, data + b"\r")
            output = b""
            deadline = time.monotonic() + 4
            # History search and clear-screen redraw the prompt before Enter.
            marker = b"READY> " if data == b"source ./init" else b"LINE_SAVED"
            while marker not in output or (marker == b"LINE_SAVED" and b"READY>" not in output.split(marker, 1)[1]):
                self.assertTrue(time.monotonic() < deadline and select.select([master], [], [], 4)[0],
                                (shell, data, output))
                output += os.read(master, 4096)

        send(b"source ./init")
        if linux_keys:
            for keys, expected in [
                (b"emit one two-three\x1b\x7fX", "one X"),
                (b"emit one two\x1b[1;5D\x1b[3;5~X", "one X"),
                (b"one two\x1b[1;5Hemit \x1b[1;5FX", "one twoX"),
            ]:
                send(keys)
                self.assertEqual((self.home / "results").read_text().splitlines()[-1], expected, keys)
        for keys, expected in SESSIONS["SHELL_CASES"]:
            send(keys)
            self.assertEqual((self.home / "results").read_text().splitlines()[-1], expected, keys)

    def test_disabled_terminal_apps(self):
        self.directory.mkdir(parents=True)
        options = self.directory / "options.json"
        options.write_text(json.dumps({"disable_groups": ["terminal"], "linux_terminal_apps": ["wezterm"]}))
        self.manage("install", "bash")
        self.assertNotIn("WezTerm", (self.directory / "bashrc.bash").read_text())

    def test_reject_shell_pattern_in_terminal_apps(self):
        self.directory.mkdir(parents=True)
        (self.directory / "options.json").write_text('{"linux_terminal_apps":["*"]}')
        self.manage("install", "bash", success=False)
        self.assertFalse((self.directory / "bashrc.bash").exists())

    def test_iterm2(self):
        self.env["TERM_PROGRAM"] = "iTerm.app"
        self.exercise("bash", ".bashrc", True, {"linux_terminal_apps": ["iterm2"]})

    @unittest.skipUnless(shutil.which("zsh"), "zsh unavailable")
    def test_kitty(self):
        self.env.update(KITTY_WINDOW_ID="1", TERM_PROGRAM="")
        self.exercise("zsh", ".zshrc", True, {"linux_terminal_apps": ["kitty"]})

    def test_rio(self):
        self.env["TERM_PROGRAM"] = "rio"
        self.exercise("bash", ".bashrc", True, {"linux_terminal_apps": ["rio"]})

    def test_ssh_keys(self):
        self.env.update(SSH_TTY="/dev/ttys001", TERM_PROGRAM="")
        self.exercise("bash", ".bashrc", True, {"linux_remote_keys": True})

    @unittest.skipUnless(shutil.which("zsh"), "zsh unavailable")
    def test_tmux_keys(self):
        self.env.update(TMUX="/tmp/socket,1,2", TERM_PROGRAM="tmux")
        self.exercise("zsh", ".zshrc", True, {"linux_remote_keys": True})

    @unittest.skipUnless(shutil.which("nano") and Path(shutil.which("nano")).resolve().name != "pico",
                         "GNU nano unavailable")
    def test_full_nano(self):
        for shell in ("bash", "zsh"):
            if shutil.which(shell):
                for mux in [None] + (["tmux"] if shutil.which("tmux") else []):
                    with self.subTest(shell=shell, tmux=mux):
                        SESSIONS["run"](shell, None, mux, full=True)

    @unittest.skipUnless(shutil.which("less"), "less unavailable")
    def test_less_home_end(self):
        for mux in [None] + (["tmux"] if shutil.which("tmux") else []):
            with self.subTest(tmux=mux):
                SESSIONS["run"]("less", None, mux)

    def test_bash_after_custom_readline(self):
        self.exercise("bash", ".bashrc", before=r"""set -o emacs
bind '"\e[1;5D": beginning-of-line'
bind '"\C-w": backward-kill-word'
bind '"\C-xw": forward-word'
""", after=r"""bind -p | grep -Fq '"\C-xw": forward-word' || exit 1
""")

    @unittest.skipUnless(shutil.which("zsh"), "zsh unavailable")
    def test_zsh_after_custom_widgets(self):
        self.exercise("zsh", ".zshrc", before=r"""bindkey -e
WORDCHARS='-_/.'
bindkey '^[[1;5D' beginning-of-line
bindkey '^W' backward-kill-word
bindkey '^Xw' forward-word
""", after=r"""[[ $WORDCHARS == '-_/.' && $(bindkey '^Xw') == *forward-word ]] || exit 1
""")

    def test_bash(self):
        self.exercise("bash", ".bashrc")

    def test_linux_keys_bash(self):
        self.exercise("bash", ".bashrc", True)

    def test_editor_terminal_bash(self):
        self.env["TERM_PROGRAM"] = "vscode"
        self.exercise("bash", ".bashrc", True)

    @unittest.skipUnless(shutil.which("zsh"), "zsh unavailable")
    def test_editor_terminal_zsh(self):
        self.env["TERM_PROGRAM"] = "vscode"
        self.exercise("zsh", ".zshrc", True)

    @unittest.skipUnless(shutil.which("zsh"), "zsh unavailable")
    def test_linux_keys_zsh(self):
        self.exercise("zsh", ".zshrc", True)

    def test_inputrc(self):
        self.exercise("bash", ".inputrc")

    def test_bash_login(self):
        self.exercise("bash", ".bash_profile")

    @unittest.skipUnless(shutil.which("zsh"), "zsh unavailable")
    def test_zsh(self):
        self.exercise("zsh", ".zshrc")

    @unittest.skipUnless(shutil.which("vim"), "Vim unavailable")
    def test_vim_insert_mode(self):
        SESSIONS["run"]("vim", None, None)

    @unittest.skipUnless(shutil.which("nano"), "nano unavailable")
    def test_nano_mark_and_navigation(self):
        result = subprocess.run([ROOT / "scripts/check-terminal-sessions", "--nano-only"],
                                capture_output=True, text=True, timeout=40)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS Ctrl+Shift+6 mark and Ctrl+K cut", result.stdout)
        self.assertIn("PASS Ctrl+U paste", result.stdout)
        self.assertIn("opened search", result.stdout)
        self.assertIn("left the word intact", result.stdout)
        self.assertNotIn("PASS vim", result.stdout)

    @unittest.skipUnless(shutil.which("tmux"), "tmux unavailable")
    def test_tmux(self):
        for program in ("bash", "zsh", "vim"):
            if shutil.which(program):
                with self.subTest(program=program):
                    SESSIONS["run"](program, None, "tmux")
