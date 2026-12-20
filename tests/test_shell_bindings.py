"""Portable shell installation and interactive line-editing tests."""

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

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "install-karabiner-config.sh"
SESSIONS = runpy.run_path(str(ROOT / "scripts/check-terminal-sessions"))


class ShellTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.env = dict(HOME=temp.name, PATH=os.environ["PATH"], TERM="xterm-256color",
                        HISTFILE="/dev/null", INPUTRC="/dev/null", LC_ALL="C")

    def manage(self, action, *shell, success=True):
        result = subprocess.run([INSTALL, f"--{action}-shell-bindings", *shell],
                                env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def test_round_trip(self):
        profile = self.home / ".profile"
        original = b"# keep me\r\nexport CUSTOM=1"
        profile.write_bytes(original)
        profile.chmod(0o640)
        self.manage("install")
        self.assertFalse((self.home / ".bash_profile").exists())
        self.assertEqual(profile.stat().st_mode & 0o777, 0o640)
        self.assertEqual(next(self.home.glob(".profile.backup.*")).read_bytes(), original)
        self.manage("install")
        self.manage("check")
        self.assertEqual(len(list(self.home.glob(".profile.backup.*"))), 1)
        with profile.open("ab") as stream:
            stream.write(b"\n# later\n")
        self.manage("uninstall")
        self.assertEqual(profile.read_bytes(), original + b"\n# later\n")
        for name in (".bashrc", ".zshrc", ".inputrc"):
            self.assertFalse((self.home / name).exists())
        self.manage("uninstall")

    def test_rollback_if_ownership_record_cannot_be_saved(self):
        (self.home / ".config").write_text("not a directory")
        bash = self.home / ".bashrc"
        bash.write_bytes(b"# preserve")
        self.manage("install", success=False)
        self.assertEqual(bash.read_bytes(), b"# preserve")
        self.assertFalse((self.home / ".zshrc").exists())
        self.assertFalse((self.home / ".bash_profile").exists())

    def test_edited_block_prevents_partial_uninstall(self):
        self.manage("install")
        bash = self.home / ".bashrc"
        edited = bash.read_bytes().replace(b"clear-screen", b"my-widget")
        bash.write_bytes(edited)
        for action in ("install", "check", "uninstall"):
            self.manage(action, success=False)
            self.assertEqual(bash.read_bytes(), edited)
            self.assertTrue((self.home / ".zshrc").exists())

    def test_zdotdir_symlink_and_shell_selection(self):
        self.env["ZDOTDIR"] = str(self.home / "dotfiles")
        self.home.joinpath("dotfiles").mkdir()
        rc = self.home / "dotfiles/.zshrc"
        target = self.home / "source"
        target.write_text("# existing\n")
        rc.symlink_to(target)
        self.manage("install", "zsh")
        self.assertFalse((self.home / ".bashrc").exists())
        self.manage("check", "zsh")
        self.manage("check", "bash", success=False)
        self.manage("uninstall", "zsh")
        self.assertTrue(rc.is_symlink())
        self.assertEqual(target.read_text(), "# existing\n")

    def test_readline_snippet_matches_bash(self):
        lines = (ROOT / "config/inputrc-snippet").read_text().splitlines()
        bash = (ROOT / "config/bashrc-snippet.bash").read_text()
        self.assertEqual([line for line in lines if line.startswith('"')],
                         [line.strip()[6:-1] for line in bash.splitlines() if "bind '" in line])

    def exercise(self, shell, startup):
        if startup == ".inputrc":
            shutil.copyfile(ROOT / "config/inputrc-snippet", self.home / startup)
            self.env["INPUTRC"] = str(self.home / startup)
            command = ":"
        else:
            self.manage("install", shell)
            command = f"source ./{startup}"
        init = self.home / "init"
        init.write_text(f"""{command}
emit() {{ printf '%s\\n' "$*" >> results; }}
PS1='READY> '
""")
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        args = ["bash", "--noprofile", "--norc", "-i"] if shell == "bash" else ["zsh", "-fi"]
        proc = subprocess.Popen(args, cwd=self.home, env=self.env, stdin=slave, stdout=slave,
                                stderr=slave, start_new_session=True)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)

        def send(data):
            os.write(master, data + b"\r")
            output = b""
            deadline = time.monotonic() + 4
            while b"READY> " not in output:
                self.assertTrue(time.monotonic() < deadline and select.select([master], [], [], 4)[0],
                                (shell, data, output))
                output += os.read(master, 4096)

        send(b"source ./init")
        for keys, expected in SESSIONS["SHELL_CASES"]:
            send(keys)
            self.assertEqual((self.home / "results").read_text().splitlines()[-1], expected, keys)

    def test_bash(self):
        self.exercise("bash", ".bashrc")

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
        # macOS also ships a Pico alias named nano.
        if os.uname().sysname == "Darwin":
            self.skipTest("use --nano explicitly with GNU nano on macOS")
        SESSIONS["run"]("nano", None, None)

    @unittest.skipUnless(shutil.which("tmux"), "tmux unavailable")
    def test_tmux(self):
        for program in ("bash", "zsh", "vim"):
            if shutil.which(program):
                with self.subTest(program=program):
                    SESSIONS["run"](program, None, "tmux")
