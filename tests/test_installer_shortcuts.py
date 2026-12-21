"""Run the installer with disposable Karabiner and macOS preference stand-ins."""
import errno
import os
from pathlib import Path
import plistlib
import pty
import select
import time
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallerShortcutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.settings = self.home / "saved.plist"
        self.settings.write_bytes(plistlib.dumps({"60": {"enabled": True, "value": {
            "type": "standard", "parameters": [32, 49, 0x040000]}}}))
        self.original = self.settings.read_bytes()
        (self.home / "scripts").mkdir()
        self.backups = self.home / ".config/linux-keyboard-for-macos/backups"

        def tool(name, body):
            path = self.home / name
            path.write_text(body)
            path.chmod(0o700)

        installer = (ROOT / "install-karabiner-config.sh").read_text()
        tool("install", installer.replace('CLI="/Applications/Karabiner-Elements.app/Contents/Helpers/karabiner_cli"',
                                          'CLI="$HERE/cli"'))
        (self.home / "config").mkdir()
        (self.home / "config/karabiner.json").write_text("{}")
        for name in ("scripts/manage-recovery", "generate-karabiner", "scripts/manage-shell-bindings", "scripts/manage-appkit-keybindings",
                     "scripts/manage-editor-keybindings"):
            tool(name, "#!/bin/sh\nexit 0\n")
        tool("uname", "#!/bin/sh\necho Darwin\n")
        tool("cli", "#!/bin/sh\necho Linux\n")
        tool("scripts/manage-karabiner-profile", '#!/bin/sh\nif [ "$1" = active ]; then echo Linux; fi\n')
        tool("verify-macos-setup.sh", '''#!/bin/sh
[ "$2" = --after-install ] || exit 1
echo "Verification ran"
''')
        # Substitute the I/O functions only. Keep real CLI parsing, prompts,
        # backups, readback and rollback. Never access the system domain.
        tool("scripts/manage-macos-shortcuts", f'''#!/usr/bin/env python3
import runpy, os, sys, plistlib
from pathlib import Path
main = runpy.run_path({str(ROOT / "scripts/manage-macos-shortcuts")!r})["main"]
path = Path.home() / "saved.plist"
def read():
    return plistlib.loads(path.read_bytes())
def write(before, after):
    assert before == read()
    path.write_bytes(plistlib.dumps(after))
def active_rows():
    return {{"32": (1, 126, 0x840000), "240": (1, 123, 0x840000), "60": (1, 49, 0x040000)}}
main.__globals__.update(read=read, write=write, active_rows=active_rows, menu_shortcuts=lambda: {{"Global": ["@c"]}})
sys.platform = "darwin"
os.getuid = lambda: 501
main()
''')

    def install(self, answers, *args, tty=True):
        env = dict(HOME=str(self.home), PATH=str(self.home) + os.pathsep + os.environ["PATH"])
        cmd = [self.home / "install", *args, "Linux"]
        if not tty:
            return subprocess.check_output(cmd, env=env, input=answers, text=True, timeout=15)
        # Drain the PTY while the installer runs. Waiting for exit first
        # can block the writer on a full terminal buffer on macOS.
        master, slave = pty.openpty()
        try:
            proc = subprocess.Popen(cmd, env=env, stdin=slave, stdout=slave, stderr=slave)
        except OSError:
            os.close(master)
            raise
        finally:
            os.close(slave)
        output = bytearray()
        replies = iter(answers.splitlines())
        answered = 0
        deadline = time.monotonic() + 30
        try:
            while True:
                left = deadline - time.monotonic()
                if left <= 0 or not select.select([master], [], [], left)[0]:
                    self.fail(f"Installer stalled after {answered} replies: {output[-1500:]!r}")
                try:
                    chunk = os.read(master, 8192)
                except OSError as exc:
                    if exc.errno == errno.EIO:  # Linux PTY closed
                        break
                    raise
                if not chunk:  # macOS PTY closed
                    break
                output.extend(chunk)
                if output.count(b"[y/N]") > answered:
                    answer = next(replies, None)
                    self.assertIsNotNone(answer, f"Unexpected prompt: {output[-1000:]!r}")
                    os.write(master, (answer + "\n").encode())
                    answered += 1
            self.assertEqual(proc.wait(timeout=5), 0, output.decode(errors="replace"))
            return output.decode()
        finally:
            os.close(master)
            if proc.poll() is None:
                proc.kill()
                proc.wait()

    def test_selective_confirmation_and_rerun(self):
        result = self.install("y\nYES\nn\n")
        self.assertIn("Verification ran", result)
        self.assertIn("--restore", result)
        self.assertIn("Sign out", result)
        saved = plistlib.loads(self.settings.read_bytes())
        self.assertEqual(saved["32"]["value"]["parameters"][2], 0x980000)
        self.assertEqual(saved["240"]["value"]["parameters"][2], 0x9C0000)
        self.assertTrue(saved["60"]["enabled"])
        backup, = self.backups.glob("*.plist")
        self.assertEqual(set(plistlib.loads(backup.read_bytes())["installed"]), {"32", "240"})
        again = self.install("yes\n")
        self.assertEqual(again.count("[y/N]"), 1)
        self.assertFalse(plistlib.loads(self.settings.read_bytes())["60"]["enabled"])
        final = self.install("\n")
        self.assertNotIn("[y/N]", final)
        self.assertIn("Sign out", final)

    def test_decline_and_preview_never_write(self):
        for result in (self.install("\nn\nno\n"), self.install("y\ny\ny\n", "--preview"),
                       self.install("y\ny\ny\n", tty=False)):
            self.assertIn("Windows > Halves", result)
        self.assertIn("App Shortcuts (Global) assigns Command+C", self.install("", "--preview", tty=False))
        self.assertEqual(self.settings.read_bytes(), self.original)
        self.assertFalse(self.backups.exists())
