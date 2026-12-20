"""Receive the fixed editor checks inside a temporary integrated terminal."""

import os
from pathlib import Path
import runpy
import select
import sys
import termios
import tty


def probe(folder):
    expected = [data for _, data in runpy.run_path(str(Path(__file__).with_name("check-terminal")))["CASES"]]
    expected.append(b"\x00")  # Ctrl+Space
    number = 1 + len(list(folder.glob("ready-*")))
    if number == 1:
        # Ctrl+C after switching back, Ctrl+E after closing the other terminal.
        expected.extend([b"\x03", b"\x05"])
    else:
        expected = expected[:2]  # Ctrl+C on creation, Ctrl+A after Ctrl+PageDown
    original = termios.tcgetattr(0)
    try:
        tty.setraw(0)
        (folder / f"ready-{number}").touch()
        for index, value in enumerate(expected):
            data = bytearray()
            while len(data) < len(value):
                if not select.select([0], [], [], 30)[0]:
                    return
                part = os.read(0, 64)
                if not part:
                    return
                data.extend(part)
                if not value.startswith(data):
                    return
            (folder / f"ok-{number}-{index}").touch()
        # Keep the first terminal alive until focus checks have finished.
        select.select([0], [], [], 45)
    finally:
        termios.tcsetattr(0, termios.TCSAFLUSH, original)


if __name__ == "__main__":
    probe(Path(sys.argv[1]))
