"""Build fixed editor inputs and check the resulting GNU nano files."""

import json
import os
from pathlib import Path
import runpy
import select
import subprocess
import sys
import tempfile


def build(resources):
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    sessions = runpy.run_path(str(scripts / "check-terminal-sessions"))
    # Resolve the optional editor configuration without reading personal settings.
    with tempfile.TemporaryDirectory() as home:
        os.environ["HOME"] = home
        editor = runpy.run_path(str(scripts / "manage-editor-keybindings"))
        options = editor["OPTIONS"]
        options.parent.mkdir(parents=True)
        options.write_text('{"linux_editor_terminal_keys":true}')
        (resources / "nano.json").write_text(json.dumps(editor["reference_bindings"]()))
    (resources / "nano.keys").write_bytes(sessions["full_edits"](desktop=True))


def probe(folder):
    sessions = runpy.run_path(str(folder / "check-terminal-sessions"))
    os.chdir(folder)
    env = dict(HOME=str(folder), LC_ALL="C", TERM="xterm-256color",
               PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin")
    nano = next((p for p in ("/opt/homebrew/bin/nano", "/usr/local/bin/nano")
                 if os.access(p, os.X_OK) and Path(p).resolve().name != "pico"), None)
    if not nano:
        raise RuntimeError("Homebrew GNU nano required")
    Path("insert").write_text("text")
    for shell, flags in (("bash", ["--noprofile", "--norc", "-ic"]), ("zsh", ["-fic"])):
        result = Path(shell + ".txt")
        result.write_text("\n" + "".join(f"row{i}\n" for i in range(50)))
        subprocess.run(["/bin/stty", "rows", "30", "cols", "100"], check=True)
        command = f"touch ready-{shell} && exec {nano} -I {result}"
        subprocess.run(["/bin/" + shell, *flags, command], env=env, check=True)
        sessions["verify_full"](result.read_text().splitlines(), shell=False)
        Path("ok-" + shell).touch()
    select.select([0], [], [], 15)


if __name__ == "__main__":
    if sys.argv[1] == "--build":
        build(Path(sys.argv[2]))
    else:
        probe(Path(sys.argv[1]))
