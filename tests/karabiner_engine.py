"""Feed physical chords through Karabiner's offline runner and check its HID reports."""

from __future__ import annotations

import json
import os
from pathlib import Path
import string
import subprocess
import sys
import tempfile

CONFIG = Path(__file__).resolve().parents[1] / "config/karabiner.json"
TERMINALS = ("com.apple.Terminal", "com.googlecode.iterm2", "com.mitchellh.ghostty",
             "com.github.wez.wezterm", "io.alacritty", "com.alacritty",
             "net.kovidgoyal.kitty", "co.zeit.hyper")
FINDER = "com.apple.finder"
UTM = "com.utmapp.UTM"
ARROWS = ("up_arrow", "down_arrow", "right_arrow", "left_arrow")


def cases(passthrough):
    """Physical Apple key labels in, expected output chords out. Spaces separate taps."""
    for app in TERMINALS:
        for letter in string.ascii_lowercase:
            yield app, "left_control+" + letter, "left_control+" + letter
        for key in "cvtq":
            yield app, "left_control+left_shift+" + key, "left_command+" + key
        for key, suffix in zip(ARROWS, "abcd"):
            yield app, "left_control+" + key, "escape open_bracket 1 semicolon 5 left_shift+" + suffix
            yield app, "left_control+" + key, "left_control+" + key, "Estonian"
        for key in ("fn+delete_or_backspace", "delete_forward", "fn+delete_forward"):
            yield app, "left_control+" + key, "escape d"
        yield app, "left_control+left_shift+6", "left_control+left_shift+6"
        yield app, "left_control+delete_or_backspace", "left_control+w"
        yield app, "fn+delete_or_backspace", "escape open_bracket 3 left_shift+grave_accent_and_tilde"
        yield app, "fn+delete_or_backspace", "delete_forward", "Estonian"
        for key, arrow, letter in (("home", "left_arrow", "a"), ("end", "right_arrow", "e")):
            for source in (key, "fn+" + arrow):
                yield app, source, "left_control+" + letter
                yield app, "left_shift+" + source, "left_command+" + key
        yield app, "left_control+tab", "left_command+left_shift+close_bracket"
        yield app, "left_control+left_shift+tab", "left_command+left_shift+open_bracket"
        for digit in "123456789":
            yield app, "left_command+" + digit, "left_command+" + digit

    for app in ("com.microsoft.VSCode", "com.vscodium"):
        for key in ("c", "v", "left_shift+c", "left_shift+v", *ARROWS):
            yield app, "left_control+" + key, "left_command+" + key

    for app in ("com.apple.Safari", "com.google.Chrome", "org.mozilla.firefox", "com.sublimetext.4"):
        for edge, line, doc in (("home", "left_arrow", "up_arrow"), ("end", "right_arrow", "down_arrow")):
            for source in (edge, "fn+" + line):
                for shift in ("", "left_shift+"):
                    yield app, shift + source, "left_command+" + shift + line
                    yield app, "left_control+" + shift + source, "left_command+" + shift + doc
    yield "com.apple.Safari", "fn+f5", "left_command+r"
    yield "com.apple.Safari", "left_control+fn+delete_or_backspace", "left_option+delete_forward"
    yield FINDER, "left_control+h", "left_command+left_shift+period"
    yield FINDER, "left_command+left_arrow", "left_command+open_bracket"
    yield FINDER, "left_command+right_arrow", "left_command+close_bracket"
    yield FINDER, "left_command+up_arrow", "left_command+up_arrow"
    yield FINDER, "fn+f2", "return_or_enter"

    for app in (FINDER, UTM, "com.apple.TextEdit"):
        def expected(physical, mapped):
            return app, physical, physical if passthrough and app == UTM else mapped

        for key in "acvxs":
            yield expected("left_control+" + key, "left_command+" + key)
        for key in ("left_arrow", "right_arrow", "delete_or_backspace", "delete_forward"):
            yield expected("left_control+" + key, "left_option+" + key)
        for shift in ("", "left_shift+"):
            yield expected("left_control+" + shift + "tab", "left_control+" + shift + "tab")
            for key in ("left_arrow", "right_arrow"):
                if shift:
                    yield expected("left_control+" + shift + key, "left_option+" + shift + key)
            for side in ("left_", "right_"):
                for key in ("tab", "grave_accent_and_tilde"):
                    yield expected(side + "command+" + shift + key, "left_command+" + shift + key)
        for side in ("left_", "right_"):
            yield expected(side + "command+a", side + "option+a")
            yield expected(side + "option+a", side + "control+a")
            yield expected(side + "command+f4", "left_command+w")
            yield expected(side + "option+l", "left_command+left_control+q")
            yield expected(side + "option+e", 'shell:/usr/bin/open -a Finder "$HOME"')
            for key in ("left_arrow", "right_arrow"):
                yield expected(side + "option+" + key, "left_control+left_option+left_command+" + key)
            yield expected(side + "option+up_arrow", "left_control+fn+f")
            yield expected(side + "option+down_arrow", "left_control+fn+r")
        yield expected("fn+f1", "left_command+left_shift+slash")
        yield expected("fn+f3", "left_command+g")
        bundle = os.environ.get("TERMINAL_BUNDLE_ID", "com.googlecode.iterm2")
        yield expected("left_control+left_command+t", "shell:open -b " + bundle)


def events(bundle, chord, layout="US"):
    queue = []

    def emit(event, kind="single"):
        queue.append(dict(device_id=1, event=event, original_event=event, event_type=kind,
                          event_time_stamp={"time_stamp": (len(queue) + 1) * 10000000}))

    emit(dict(type="frontmost_application_changed",
              frontmost_application=dict(bundle_identifier=bundle, detection_source="workspace")))
    emit(dict(type="input_source_changed",
              input_source_properties=dict(input_source_id="com.apple.keylayout." + layout)))
    keys = chord.split("+")
    for kind, sequence in (("key_down", keys), ("key_up", reversed(keys))):
        for key in sequence:
            emit(dict(type="momentary_switch_event", momentary_switch_event=dict(key_code=key)), kind)
    # event_queue::utility adds this immediately after the final physical
    # key-up. The output stage uses it to flush lazy modifier releases.
    emit(dict(type="device_keys_and_pointing_buttons_are_released"))
    queue[-1].update(state="virtual_event", event_time_stamp=queue[-2]["event_time_stamp"])
    return queue


def output(reports):
    """Read modifier state at each key-down and require a clean final release."""
    result = []
    held = set()
    mods = set()
    fn = False
    for report in reports:
        kind = report["type"]
        data = report[kind]
        if kind == "apple_vendor_top_case_input":
            fn = bool(data["keys"])
        elif kind == "shell_command":
            result.append("shell:" + data)
        elif kind == "keyboard_input":
            mods = set(data["modifiers"])
            keys = {k["key_code"] for k in data["keys"]}
            for key in sorted(keys - held):
                result.append("+".join(sorted(mods | ({"fn"} if fn else set())) + [key]))
            held = keys
        else:
            result.append("unexpected:" + kind)
    if held or mods or fn:
        result.append("unreleased keys or modifiers")
    return result


def normalized(expected):
    if expected.startswith("shell:"):
        return [expected]
    result = []
    for chord in expected.split():
        *mods, key = chord.split("+")
        result.append("+".join(sorted(mods) + [key]))
    return result


def run(engine, profile, folder):
    name = profile["name"]
    # CoreService expands each global simple modification with optional:any.
    simple = [{"type": "basic", "from": dict(m["from"], modifiers={"optional": ["any"]}),
               "to": m["to"]} for m in profile["simple_modifications"]]
    complex_rules = [m for rule in profile["complex_modifications"]["rules"] for m in rule["manipulators"]]
    (folder / "simple.json").write_text(json.dumps(simple))
    (folder / "complex.json").write_text(json.dumps(complex_rules))
    fixtures = []
    checks = list(cases(name == "Linux (except UTM)"))
    for i, (app, chord, expected, *layout) in enumerate(checks):
        source = f"in-{i}.json"
        (folder / source).write_text(json.dumps(events(app, chord, *layout)))
        fixtures.append(dict(description=f"{app} {chord}", rules=["simple.json", "complex.json"],
                             input_event_queue=source, expected_post_event_to_virtual_devices_queue=f"out-{i}.json"))

    # The upstream tool writes its own output files. They are observations,
    # never the pass/fail oracle. Run only inside a fresh scratch directory.
    manifest = folder / "json/manipulator_manager/tests.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps(fixtures))
    proc = subprocess.run([engine], cwd=folder, capture_output=True, text=True, timeout=180)
    if proc.returncode:
        raise RuntimeError((proc.stdout + proc.stderr)[-3000:])
    failures = 0
    for i, (app, chord, expected, *layout) in enumerate(checks):
        actual = output(json.loads((folder / f"out-{i}.json").read_text()))
        if actual != normalized(expected):
            failures += 1
            if failures <= 12:
                print(f"FAIL {app} {chord} {layout or ['US']} expected {expected}, received {actual}")
    print(f"{name}: {len(checks)-failures}/{len(checks)} passed", flush=True)
    return failures


def main():
    engine = Path(sys.argv[1]).resolve()
    profiles = json.loads(CONFIG.read_text())["profiles"]
    failures = 0
    for name in ("Linux", "Linux (except UTM)"):
        profile, = [p for p in profiles if p["name"] == name]
        with tempfile.TemporaryDirectory() as folder:
            failures += run(engine, profile, Path(folder))
    return int(failures != 0)


if __name__ == "__main__":
    sys.exit(main())
