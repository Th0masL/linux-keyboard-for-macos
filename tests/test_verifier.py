"""Run the verifier's first section with simulated macOS query results."""

import os
import plistlib
from pathlib import Path
import subprocess
import tempfile
import unittest


VERIFY = Path(__file__).resolve().parents[1] / "verify-macos-setup.sh"


class VerifierTests(unittest.TestCase):
    def report(self, active, saved, shortcuts, apps=None):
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
            for name, body in commands.items():
                path = home / name
                path.write_text("#!/bin/sh\n" + body + "\n")
                path.chmod(0o700)
            env = dict(HOME=folder, TMPDIR=folder, PATH=folder + os.pathsep + os.environ["PATH"],
                       ACTIVE=active, SAVED=saved, SHORTCUTS=shortcuts)
            result = subprocess.run(["bash", "-c", section, str(VERIFY), "Linux"],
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
        self.assertIn("macOS shortcuts own a plain [2]+arrow: 240", report)
        self.assertIn("uses Control+Left (conflicts with terminal arrows)", report)
        self.assertIn("Windows > Halves > Right is bound to Control+Option+Command+Right", report)

    def test_input_sources_follow_assigned_keys(self):
        report = self.report("com.apple.keylayout.US", "",
                             "60\t1\t49\t0x0c0000\n61\t1\t40\t0x040000")
        self.assertIn("input-source switching is enabled on Control+Option+Space", report)
        self.assertIn("input-source switching does not use Control+Space", report)
        report = self.report("com.apple.keylayout.US", "",
                             "60\t0\t49\t0x040000\n61\t1\t49\t0x120000")
        self.assertNotIn("input-source switching is enabled", report)

    def test_missing_source(self):
        self.assertIn("keyboard input source could not be determined", self.report("", "", ""))
