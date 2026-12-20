"""Run the verifier's first section with simulated macOS query results."""

import os
import plistlib
from pathlib import Path
import subprocess
import tempfile
import unittest


VERIFY = Path(__file__).resolve().parents[1] / "verify-macos-setup.sh"


class VerifierTests(unittest.TestCase):
    def report(self, active, saved, shortcuts, apps=None, pending=None):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            for name, bundle in (apps or {}).items():
                contents = home / "Applications" / (name + ".app") / "Contents"
                contents.mkdir(parents=True)
                (contents / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle}))
            # Stop before inspecting unrelated devices, user files and running apps.
            section, marker, _ = VERIFY.read_text().partition('echo "[2/6]')
            self.assertTrue(marker)
            commands = {
                "defaults": 'echo "$SAVED"',
                "clang": """cat > "$3" <<'HELPER'
#!/bin/sh
if [ "$1" = --input-source ]; then
    echo "$ACTIVE"
else
    echo "$SHORTCUTS"
fi
HELPER
chmod +x "$3"
""",
            }
            args = []
            script = home / VERIFY.name
            if pending is not None:
                args.append("--after-install")
                (home / "scripts").mkdir()
                commands["uname"] = "echo Darwin"
                commands["scripts/manage-macos-shortcuts"] = (
                    'cat >/dev/null; if [ "$1" = --audit-stdin ]; then printf "Overlap\\tReview keyboard settings\\n"; '
                    'else echo "' + pending + '"; fi')
            for name, body in commands.items():
                path = home / name
                path.write_text("#!/bin/sh\n" + body + "\n")
                path.chmod(0o700)
            env = dict(HOME=folder, TMPDIR=folder, PATH=folder + os.pathsep + os.environ["PATH"],
                       ACTIVE=active, SAVED=saved, SHORTCUTS=shortcuts)
            result = subprocess.run(["bash", "-c", section, str(script), "Linux", *args],
                                    env=env, text=True, capture_output=True, check=True, timeout=15)
            return result.stdout

    @unittest.skipUnless(Path("/usr/libexec/PlistBuddy").is_file(), "requires macOS PlistBuddy")
    def test_chrome_variants(self):
        apps = {"Google Chrome": "com.google.Chrome", "Google Chrome Beta": "com.google.Chrome.beta",
                "Google Chrome Dev": "com.google.Chrome.dev", "Google Chrome Canary": "com.google.Chrome.canary",
                "Chromium": "org.chromium.Chromium"}
        report = self.report("com.apple.keylayout.US", "", "", apps)
        for name, bundle in apps.items():
            self.assertIn(f"{name} ({bundle})", report)

    def test_live_source_and_optional_tiling(self):
        report = self.report("com.apple.keylayout.US", "com.apple.keylayout.German",
                             "240\t0\t123\t0x840000\n241\t0\t124\t0x840000")
        self.assertIn("Active input source com.apple.keylayout.US", report)
        self.assertNotIn("German", report)
        for side in ("Left", "Right"):
            self.assertIn(f"INFO  Windows > Halves > {side} is disabled", report)
            self.assertIn(f"Option+{side} will not tile", report)
        self.assertNotIn("macOS shortcuts own", report)

    def test_fallback_and_conflicting_arrows(self):
        report = self.report("", "com.apple.keylayout.ABC",
                             "240\t1\t123\t0x840000\n241\t1\t124\t0x9c0000")
        self.assertIn("Last saved keyboard layout com.apple.keylayout.ABC", report)
        self.assertIn("macOS shortcuts own Control+Left (IDs 240)", report)
        self.assertIn("uses Control+Left (conflicts with terminal arrows)", report)
        self.assertIn("Windows > Halves > Right is bound to Control+Option+Command+Right", report)

    def test_duplicate_arrow_owners(self):
        rows = "32\t1\t126\t0x840000\n242\t1\t126\t0x840000\n79\t1\t123\t0x840000"
        report = self.report("com.apple.keylayout.US", "", rows)
        self.assertIn("macOS shortcuts own Control+Up, Control+Left (IDs 32 242 79)", report)
        self.assertIn("Mission Control uses Control+Up", report)
        self.assertIn("set it to Command+Option+Up", report)
        self.assertIn("Move left a space uses Control+Left", report)

    def test_input_sources_follow_assigned_keys(self):
        report = self.report("com.apple.keylayout.US", "",
                             "60\t1\t49\t0x0c0000\n61\t1\t40\t0x040000")
        self.assertIn("input-source switching is enabled on Control+Option+Space", report)
        self.assertIn("input-source switching does not use Control+Space", report)
        report = self.report("com.apple.keylayout.US", "",
                             "60\t0\t49\t0x040000\n61\t1\t49\t0x120000")
        self.assertNotIn("input-source switching is enabled", report)

    def test_pending_does_not_hide_unrelated_conflicts(self):
        rows = "32\t1\t126\t0x840000\n240\t1\t123\t0x840000\n60\t1\t49\t0x040000"
        report = self.report("com.apple.keylayout.US", "", rows, pending="32 240 60")
        self.assertIn("awaiting activation", report)
        self.assertIn("Overlap", report)
        self.assertIn("Review keyboard settings", report)
        self.assertNotIn("FAIL", report)
        self.assertNotIn("terminal arrows are safe", report)
        self.assertNotIn("does not use Control+Space", report)
        report = self.report("com.apple.keylayout.US", "", rows, pending="32")
        self.assertIn("macOS shortcuts own Control+Left (IDs 240)", report)
        self.assertIn("input-source switching is enabled on Control+Space", report)

    def test_missing_source(self):
        self.assertIn("keyboard input source could not be determined", self.report("", "", ""))
