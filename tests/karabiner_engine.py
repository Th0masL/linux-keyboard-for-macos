"""Feed physical chords through Karabiner's offline runner and check its HID reports."""

from __future__ import annotations

import json
import os
from pathlib import Path
import runpy
import string
import subprocess
import sys
import tempfile

CONFIG = Path(__file__).resolve().parents[1] / "config/karabiner.json"
TERMINALS = ("com.apple.Terminal", "com.googlecode.iterm2", "com.mitchellh.ghostty",
             "com.github.wez.wezterm", "org.alacritty", "io.alacritty", "com.alacritty",
             "net.kovidgoyal.kitty", "co.zeit.hyper", "com.raphaelamorim.rio")
FINDER = "com.apple.finder"
UTM = "com.utmapp.UTM"
ARROWS = ("up_arrow", "down_arrow", "right_arrow", "left_arrow")


CHROME_VARIANTS = ("com.google.Chrome.beta", "com.google.Chrome.dev",
                   "com.google.Chrome.canary", "org.chromium.Chromium")


def cases(passthrough):
    """Replay the entire stable Chrome suite for each side-by-side browser."""
    for case in base_cases(passthrough):
        yield case
        if case[0] == "com.google.Chrome":
            for bundle in CHROME_VARIANTS:
                yield (bundle, *case[1:])


def everyday_cases(passthrough):
    """Common GUI chords. Check translated events separately from application behavior."""
    # cases() repeats stable Chrome for the side-by-side Chrome channels.
    editors = ("com.microsoft.VSCode", "com.microsoft.VSCodeInsiders", "com.vscodium")
    apps = (UTM, FINDER, "com.apple.TextEdit", "com.apple.Notes", "com.apple.Safari",
            "com.google.Chrome", "com.google.chrome", "com.brave.Browser",
            "org.mozilla.firefox", "org.mozilla.nightly", "com.sublimetext.4",
            "com.jetbrains.intellij", "com.jetbrains.pycharm", "com.jetbrains.WebStorm",
            "com.jetbrains.PhpStorm", "com.jetbrains.goland", "example.App", *editors)
    for app in apps:
        def mapped(key, output):
            return app, key, key if passthrough and app == UTM else output

        for key in ("c", "x", "v", "a", "z", "left_shift+z", "s", "o", "f", "w"):
            yield mapped("left_control+" + key, "left_command+" + key)
        for shift in ("", "left_shift+"):
            yield mapped("left_control+" + shift + "tab", "left_control+" + shift + "tab")
            for key in ("left_arrow", "right_arrow"):
                mod = "left_command+" if app in editors else "left_option+"
                yield mapped("left_control+" + shift + key, mod + shift + key)
        for key in ("delete_or_backspace", "delete_forward"):
            mod = "left_command+" if app in editors else "left_option+"
            yield mapped("left_control+" + key, mod + key)
    for app in editors:
        for key in ("page_up", "page_down", "fn+up_arrow", "fn+down_arrow"):
            yield app, "left_control+" + key, "left_command+" + key
        for key in ("home", "end", "fn+left_arrow", "fn+right_arrow"):
            for shift in ("", "left_shift+"):
                yield app, shift + key, shift + key
                yield app, "left_control+" + shift + key, "left_command+" + shift + key


def base_cases(passthrough):
    """Physical Apple key labels in, expected output chords out. Spaces separate taps."""
    yield from everyday_cases(passthrough)
    # Hold a modifier across repeated taps and a change of frontmost app.
    yield "com.apple.TextEdit", "left_control+c,v,c", "left_command+c left_command+v left_command+c"
    yield "com.apple.TextEdit", "left_control+c,@com.apple.Terminal,c", "left_command+c left_control+c"
    yield "com.apple.Terminal", "left_control+c,@com.apple.TextEdit,c", "left_control+c left_command+c"
    yield "com.apple.TextEdit", "right_shift+left_control+left_arrow", "left_option+left_shift+left_arrow"
    for app in ("com.apple.TextEdit", "com.apple.Terminal", UTM):
        for key in ("a", "v", "left_shift+c"):
            yield app, "right_control+" + key, "right_control+" + key
    for key in ("keypad_1", "keypad_0", "keypad_plus", "keypad_enter"):
        yield "com.apple.TextEdit", key, key
    for app in TERMINALS:
        for side in ("left_", "right_"):
            for key in "bf":
                chord = side + "command+" + key
                yield app, chord, "escape " + key
                yield app, chord, side + "option+" + key, "German"
        for letter in string.ascii_lowercase:
            target = "left_control+" + letter
            if app == "com.mitchellh.ghostty":
                target = {"i": "tab", "m": "return_or_enter"}.get(letter, target)
            yield app, "left_control+" + letter, target
        for page, arrow, bracket in (("page_up", "up_arrow", "open_bracket"),
                                     ("page_down", "down_arrow", "close_bracket")):
            for key in (page, "fn+" + arrow):
                yield app, "left_control+" + key, "left_command+left_shift+" + bracket
        for key, target in (("equal_sign", "equal_sign"), ("hyphen", "hyphen"),
                            ("keypad_plus", "equal_sign"), ("keypad_hyphen", "hyphen")):
            yield app, "left_control+left_shift+" + key, "left_command+" + target
        for key in "cvtqwf":
            yield app, "left_control+left_shift+" + key, "left_command+" + key
        for key, suffix in zip(ARROWS, "abcd"):
            yield app, "left_control+" + key, "escape open_bracket 1 semicolon 5 left_shift+" + suffix
            yield app, "left_control+" + key, "left_control+" + key, "Estonian"
        for key in ("fn+delete_or_backspace", "delete_forward", "fn+delete_forward"):
            yield app, "left_control+" + key, "escape d"
        mark = "left_control+6" if app == "com.github.wez.wezterm" else "left_control+left_shift+6"
        yield app, "left_control+left_shift+6", mark
        yield app, "left_control+delete_or_backspace", "left_control+w"
        yield app, "fn+delete_or_backspace", "escape open_bracket 3 left_shift+grave_accent_and_tilde"
        yield app, "fn+delete_or_backspace", "delete_forward", "Estonian"
        for layout in ("ABC", "USInternational-PC", "German", "French", "Dvorak"):
            for key, suffix in zip(ARROWS, "abcd"):
                target = ("escape open_bracket 1 semicolon 5 left_shift+" + suffix
                          if layout in ("ABC", "USInternational-PC") else "left_control+" + key)
                yield app, "left_control+" + key, target, layout
            delete = "escape open_bracket 3 left_shift+grave_accent_and_tilde"
            yield app, "fn+delete_or_backspace", delete if layout == "ABC" else "delete_forward", layout
        for key, arrow, letter in (("home", "left_arrow", "a"), ("end", "right_arrow", "e")):
            for source in (key, "fn+" + arrow):
                yield app, source, "left_control+" + letter
                yield app, "left_shift+" + source, "left_command+" + key
        yield app, "left_control+tab", "left_command+left_shift+close_bracket"
        yield app, "left_control+left_shift+tab", "left_command+left_shift+open_bracket"
        for digit in "123456789":
            yield app, "left_command+" + digit, "left_command+" + digit

    for app in ("com.microsoft.VSCode", "com.vscodium"):
        for key in "bf":
            yield app, "left_command+" + key, "left_option+" + key
        for key in ("left_shift+t", "left_shift+w", "left_shift+c", "left_shift+v", "up_arrow", "down_arrow"):
            yield app, "left_control+" + key, "left_command+" + key

    for app in ("com.microsoft.VSCode", "com.microsoft.VSCodeInsiders", "com.vscodium"):
        for role in ("AXTextArea", "AXTextField", "AXRow", None):
            for key in ("left_arrow", "right_arrow", "left_shift+left_arrow", "left_shift+right_arrow",
                        "delete_or_backspace", "delete_forward", "fn+delete_or_backspace"):
                target = "left_command+" + key
                if role == "AXTextArea":
                    target = "left_option+" + ("delete_forward" if key.startswith("fn+") else key)
                yield app, "left_control+" + key, target, "US", None, role
        for shift in ("", "left_shift+"):
            key = shift + "grave_accent_and_tilde"
            yield app, "left_control+" + key, "left_control+" + key
            for side in ("left_", "right_"):
                yield app, side + "command+" + key, "left_command+" + key

    sublime = "com.sublimetext.4"
    yield sublime, "left_control+g", "left_control+g"
    yield sublime, "left_control+h", "left_command+left_option+f"
    yield sublime, "left_control+left_shift+k", "left_control+left_shift+k"
    yield sublime, "left_control+left_shift+slash", "left_command+left_option+slash"
    for key in ("p", "left_shift+p", "left_shift+d", "slash", "left_shift+f"):
        yield sublime, "left_control+" + key, "left_command+" + key
    for app in ("com.microsoft.VSCode", "com.vscodium"):
        for key in ("return_or_enter", "escape"):
            yield app, key, key
        for direction in ("left_arrow", "right_arrow"):
            for shift in ("", "left_shift+"):
                yield app, "left_command+" + shift + direction, "left_option+" + shift + direction
        for key in ("1", "left_shift+e", "p", "left_shift+p", "left_shift+f", "h", "left_shift+h", "d", "slash", "y"):
            yield app, "left_control+" + key, "left_command+" + key
        for key in ("up_arrow", "down_arrow", "left_shift+up_arrow", "left_shift+down_arrow"):
            yield app, "left_command+" + key, "left_option+" + key
        yield app, "left_control+j", "left_control+j"
        yield app, "left_control+spacebar", "left_command+left_option+left_shift+spacebar"
        for key in ("f2", "f5", "f12"):
            yield app, key, key, "US", True
    for app in ("com.apple.TextEdit", "com.apple.Safari", "com.google.Chrome", "com.brave.Browser",
                "org.mozilla.firefox", "org.mozilla.nightly"):
        for key in ("up_arrow", "down_arrow", "left_shift+up_arrow", "left_shift+down_arrow"):
            yield app, "left_control+" + key, "left_option+" + key
    for role in ("AXTextArea", "AXTextField", "AXOutline", None):
        for key in ("up_arrow", "down_arrow", "left_shift+up_arrow", "left_shift+down_arrow"):
            modifier = "left_option+" if role == "AXTextArea" else "left_command+"
            yield "com.apple.Notes", "left_control+" + key, modifier + key, "US", None, role
    yield "com.apple.TextEdit", "left_control+y", "left_command+left_shift+z"
    yield "com.apple.TextEdit", "left_control+left_shift+v", "left_command+left_option+left_shift+v"
    yield "com.apple.TextEdit", "left_control+insert", "left_command+c"
    yield "com.apple.TextEdit", "left_shift+insert", "left_command+v"
    for product in ("pycharm", "WebStorm", "PhpStorm", "goland"):
        app = "com.jetbrains." + product
        yield app, "left_control+g", "left_command+l"
        yield app, "left_control+n", "left_command+o"
        yield app, "left_control+left_shift+n", "left_command+left_shift+o"
    idea = "com.jetbrains.intellij"
    yield idea, "left_control+g", "left_command+l"
    yield idea, "left_control+n", "left_command+o"
    yield idea, "left_control+left_shift+n", "left_command+left_shift+o"
    for key in ("b", "y", "left_shift+f"):
        yield idea, "left_control+" + key, "left_command+" + key
    for app in ("com.jetbrains.intellij.preview", "com.jetbrains.pycharm.preview", "com.apple.TextEdit"):
        for key in ("g", "h", "n", "left_shift+n", "left_shift+k", "left_shift+slash"):
            yield app, "left_control+" + key, "left_command+" + key

    for app in ("com.apple.Safari", "com.google.Chrome", "com.brave.Browser", "org.mozilla.firefox", "com.sublimetext.4"):
        for edge, line, doc in (("home", "left_arrow", "up_arrow"), ("end", "right_arrow", "down_arrow")):
            for source in (edge, "fn+" + line):
                for shift in ("", "left_shift+"):
                    yield app, shift + source, "left_command+" + shift + line
                    yield app, "left_control+" + shift + source, "left_command+" + shift + doc
                    if app != "com.sublimetext.4":
                        for role in ("AXWebArea", "AXTextField", "AXTextArea"):
                            page = role == "AXWebArea" and not shift
                            for modifier, arrow in (("", line), ("left_control+", doc)):
                                target = "left_command+" + shift + arrow
                                if page:
                                    target = "left_command+" + doc if app == "com.apple.Safari" else edge
                                yield app, modifier + shift + source, target, "US", None, role
                    elif not shift:
                        yield app, source, "left_command+" + line, "US", None, "AXWebArea"
    yield "com.apple.Safari", "fn+f5", "left_command+r"
    yield "com.apple.Safari", "left_control+fn+delete_or_backspace", "left_option+delete_forward"
    for app in ("com.apple.Safari", "com.google.Chrome",
                "com.brave.Browser", "org.mozilla.firefox", "org.mozilla.nightly"):
        firefox = app.startswith("org.mozilla.")
        safari = app == "com.apple.Safari"
        paste = "left_command+left_option+left_shift+v" if safari else "left_command+left_shift+v"
        yield app, "left_control+left_shift+v", paste
        yield app, "left_control+h", "left_command+left_shift+h" if firefox else "left_command+y"
        downloads = "left_command+j" if firefox else "left_command+left_shift+j"
        yield app, "left_control+j", "left_command+left_option+l" if safari else downloads
        yield app, "left_control+u", "left_command+u" if firefox else "left_command+left_option+u"
        yield app, "left_control+left_shift+r", "left_command+left_option+r" if safari else "left_command+left_shift+r"
        yield app, "left_control+left_shift+b", "left_command+left_shift+b"
        for key in (*"1234567890", "equal_sign", "hyphen", "left_shift+equal_sign"):
            yield app, "left_control+" + key, "left_command+" + key
        for side in ("left_", "right_"):
            yield app, side + "command+left_arrow", "left_command+open_bracket"
            yield app, side + "command+right_arrow", "left_command+close_bracket"
            yield app, side + "command+fn+left_arrow", "left_option+home" if firefox else "left_command+left_shift+h"
            yield app, side + "command+home", side + "option+home" if firefox else "left_command+left_shift+h"
        if not safari:
            for key in ("delete_forward", "fn+delete_or_backspace", "fn+delete_forward"):
                delete = "delete_forward" if firefox else "delete_or_backspace"
                yield app, "left_control+left_shift+" + key, "left_command+left_shift+" + delete
            for key, arrow in (("page_up", "up_arrow"), ("page_down", "down_arrow")):
                for source in (key, "fn+" + arrow):
                    yield app, "left_control+left_shift+" + source, "left_control+left_shift+" + key
        for key in ("t", "r"):
            yield app, "left_control+" + key, "left_command+" + key
        yield app, "left_control+left_shift+t", "left_command+left_shift+t"
        yield app, "left_control+l", "left_command+l"
        for page, arrow, bracket in (("page_up", "up_arrow", "open_bracket"),
                                     ("page_down", "down_arrow", "close_bracket")):
            target = ("left_control+" + page if app.startswith("org.mozilla.")
                      else "left_command+left_shift+" + bracket)
            yield app, "left_control+" + page, target
            yield app, "left_control+fn+" + arrow, target

    for app in ("com.google.Chrome", "com.google.chrome",
                "com.brave.Browser", "org.mozilla.firefox", "org.mozilla.nightly"):
        console, other = ("k", "j") if app.startswith("org.mozilla.") else ("j", "k")
        for key in ("i", "c", console):
            yield app, "left_control+left_shift+" + key, "left_command+left_option+" + key
        yield app, "left_control+left_shift+" + other, "left_command+left_shift+" + other
        yield app, "fn+f12", "left_command+left_option+i"
    for app in ("com.apple.Safari", "com.microsoft.VSCode", "com.vscodium"):
        for key in "ijk":
            yield app, "left_control+left_shift+" + key, "left_command+left_shift+" + key

    # Editors keep their own commands for the same physical shortcuts.
    for app in ("com.microsoft.VSCode", "com.vscodium", "com.apple.TextEdit"):
        yield app, "left_control+l", "left_command+l"
        yield app, "left_command+return_or_enter", "left_option+return_or_enter"
        yield app, "left_command+home", "left_option+home"
    for key in ("page_up", "page_down", "fn+up_arrow", "fn+down_arrow"):
        yield "com.apple.TextEdit", "left_control+" + key, "left_command+" + key

    for app, role in ((FINDER, "AXTextField"), ("com.apple.Notes", "AXTextArea"),
                      ("com.apple.TextEdit", "AXTextArea"), ("com.google.Chrome", "AXTextField"),
                      ("com.apple.Safari", "AXTextArea"), ("org.mozilla.firefox", "AXTextField")):
        for key in ("left_arrow", "right_arrow", "left_shift+left_arrow", "left_shift+right_arrow",
                    "delete_or_backspace", "delete_forward"):
            yield app, "left_control+" + key, "left_option+" + key, "US", None, role
    yield FINDER, "spacebar", "spacebar"
    yield FINDER, "left_control+left_shift+n", "left_command+left_shift+n"
    yield FINDER, "left_control+l", "left_command+left_shift+g"
    for side in ("left_", "right_"):
        for home in ("home", "fn+left_arrow"):
            yield FINDER, side + "command+" + home, "left_command+left_shift+h"
        for enter in ("return_or_enter", "keypad_enter"):
            yield FINDER, side + "command+" + enter, "left_command+i"
    yield FINDER, "left_control+h", "left_command+left_shift+period"
    yield FINDER, "left_command+left_arrow", "left_command+open_bracket"
    yield FINDER, "left_command+right_arrow", "left_command+close_bracket"
    yield FINDER, "left_command+up_arrow", "left_command+up_arrow"
    for role in ("AXTextField", "AXList", "AXOutline", "AXUnknown", "AXComboBox", "AXButton", "AXSheet", None):
        view = role in ("AXList", "AXOutline")
        if view:
            for key in ("x", "c", "v", "z", "a"):
                yield FINDER, "left_control+" + key, "left_command+" + key, "US", None, role
            for source, target in (("left_control+l", "left_command+left_shift+g"),
                                   ("left_control+h", "left_command+left_shift+period"),
                                   ("left_control+left_shift+n", "left_command+left_shift+n"),
                                   ("right_command+left_arrow", "left_command+open_bracket"),
                                   ("right_command+right_arrow", "left_command+close_bracket"),
                                   ("right_command+up_arrow", "left_command+up_arrow")):
                yield FINDER, source, target, "US", None, role
        for standard in (False, True):
            for source in ("f2", "fn+f2"):
                rename = view and (source == "f2") == standard
                yield FINDER, source, "return_or_enter" if rename else source, "US", standard, role
        for key, target in (("return_or_enter", "left_command+o"), ("keypad_enter", "left_command+o"),
                            ("delete_forward", "left_command+delete_or_backspace"),
                            ("fn+delete_or_backspace", "left_command+delete_or_backspace"),
                            ("fn+delete_forward", "left_command+delete_or_backspace"),
                            ("left_shift+fn+delete_forward", "left_command+left_option+delete_or_backspace"),
                            ("left_shift+delete_forward", "left_command+left_option+delete_or_backspace"),
                            ("left_shift+fn+delete_or_backspace", "left_command+left_option+delete_or_backspace"),
                            ("left_control+left_shift+v", "left_command+left_option+v")):
            yield FINDER, key, target if view else key.replace("left_control", "left_command"), "US", None, role

    for app in (FINDER, UTM, "com.apple.TextEdit"):
        def expected(physical, mapped):
            return app, physical, physical if passthrough and app == UTM else mapped

        for shift in ("", "left_shift+"):
            for side in ("left_", "right_"):
                for key in ("tab", "grave_accent_and_tilde"):
                    yield expected(side + "command+" + shift + key, "left_command+" + shift + key)
        for side in ("left_", "right_"):
            yield expected(side + "command+a", side + "option+a")
            yield expected(side + "option+a", side + "control+a")
            yield expected(side + "command+f4", "left_command+w")
            yield expected(side + "option+d", "fn+f11")
            yield expected(side + "option+spacebar", "left_command+spacebar")
            yield expected(side + "option+l", "left_command+left_control+q")
            yield expected(side + "option+e", 'shell:/usr/bin/open -a Finder "$HOME"')
            for key in ("left_arrow", "right_arrow"):
                yield expected(side + "option+" + key, "left_control+left_option+left_command+" + key)
        for key in ("delete_forward", "fn+delete_or_backspace", "fn+delete_forward"):
            yield expected("left_control+left_command+" + key, "left_command+left_option+escape")
        for ctrl in ("", "left_control+"):
            for shift, key in (("", "3"), ("left_shift+", "4")):
                yield expected(ctrl + shift + "print_screen", ctrl + "left_command+left_shift+" + key)
        yield expected("left_control+left_shift+escape", "shell:/usr/bin/open -b com.apple.ActivityMonitor")
        if app == UTM:
            yield expected("left_control+l", "left_command+l")
            yield expected("left_control+page_up", "left_command+page_up")
            yield expected("left_control+fn+down_arrow", "left_command+fn+down_arrow")
            yield expected("left_command+return_or_enter", "left_option+return_or_enter")
            yield expected("left_command+fn+left_arrow", "left_option+fn+left_arrow")
        yield expected("fn+f1", "left_command+left_shift+slash")
        yield expected("fn+f3", "left_command+g")
        bundle = os.environ.get("TERMINAL_BUNDLE_ID", "com.googlecode.iterm2")
        yield expected("left_control+left_command+t", "shell:open -b " + bundle)

    for app in ("com.google.Chrome", "com.google.chrome", "com.brave.Browser",
                "com.apple.Safari", "org.mozilla.firefox", "org.mozilla.nightly",
                "com.microsoft.VSCode", "com.microsoft.VSCodeInsiders", "com.vscodium"):
        editor = app.startswith("com.microsoft.VSCode") or app == "com.vscodium"
        close = "left_command+left_control+left_shift+w" if editor else "left_command+left_shift+w"
        for side in ("left_", "right_"):
            for standard in (False, True):
                yield app, side + "command+f4", close, "US", standard
                fn = side + "option+fn+f4" if standard else close
                yield app, side + "command+fn+f4", fn, "US", standard

    # macOS handles these chords after modifier rotation.
    for app in ("com.apple.Terminal", "com.google.Chrome", "com.microsoft.VSCode", UTM):
        for side in ("left_", "right_"):
            for arrow in ARROWS:
                chord = "left_control+" + side + "command+" + arrow
                output = "left_command+" + side + "option+" + arrow
                yield app, chord, chord if passthrough and app == UTM else output

    # Replay the preference event the Karabiner daemon sends on a mode change.
    for app, key, mapped in [
        ("com.apple.TextEdit", "f1", "left_command+left_shift+slash"),
        ("com.apple.TextEdit", "f3", "left_command+g"),
        ("com.apple.Safari", "f5", "left_command+r"),
        ("com.google.Chrome", "f6", "left_command+l"),
        ("com.google.Chrome", "f12", "left_command+left_option+i"),
    ]:
        for standard in (False, True):
            yield app, key, mapped if standard else key, "US", standard
            yield app, "fn+" + key, "fn+" + key if standard else mapped, "US", standard
    # Match the window checks across native apps, browsers and editor/terminal
    # focus. Both physical Command keys should support both function-key modes.
    for app in (FINDER, "com.apple.TextEdit", "com.google.Chrome", "com.brave.Browser",
                "org.mozilla.firefox", "com.apple.Safari", "com.apple.Terminal",
                "com.microsoft.VSCode", "com.vscodium", UTM):
        for side in ("left_", "right_"):
            for key, output in (("m", "left_command+m"), ("up_arrow", "left_control+fn+f"),
                                ("down_arrow", "left_control+fn+r")):
                chord = side + "option+" + key
                yield app, chord, chord if passthrough and app == UTM else output
            for standard in (False, True):
                for key, output in (("f10", "left_control+fn+f"), ("f11", "left_command+left_control+f")):
                    chord = side + "command+" + ("" if standard else "fn+") + key
                    yield app, chord, chord if passthrough and app == UTM else output, "US", standard

    for app in ("com.apple.TextEdit", UTM):
        for standard in (False, True):
            for side in ("left_", "right_"):
                unhandled = "fn+f11" if standard else "f10"
                for chord, mapped in [
                    (side + "command+" + unhandled, side + "option+" + unhandled),
                    (side + "option+d", "f11" if standard else "fn+f11"),
                    (side + "command+f4", "left_command+w"),
                    (side + "command+fn+f4", side + "option+fn+f4" if standard else "left_command+w"),
                ]:
                    yield app, chord, chord if passthrough and app == UTM else mapped, "US", standard


def events(bundle, chord, layout="US", standard=None, role=None):
    queue = []

    def emit(event, kind="single"):
        # The upstream JSON parser uses milliseconds, including for taps.
        queue.append(dict(device_id=1, event=event, original_event=event, event_type=kind,
                          event_time_stamp={"time_stamp": (len(queue) + 1) * 10}))

    if standard is not None:
        emit(dict(type="system_preferences_properties_changed",
                  system_preferences_properties=dict(use_fkeys_as_standard_function_keys=standard)))
    emit(dict(type="frontmost_application_changed",
              frontmost_application=dict(bundle_identifier=bundle, detection_source="workspace")))
    emit(dict(type="input_source_changed",
              input_source_properties=dict(input_source_id="com.apple.keylayout." + layout)))
    if role:
        emit(dict(type="set_variable", set_variable=dict(
            name="accessibility.focused_ui_element.role_string", value=role)), "key_down")
    keys = chord.split("+")
    def switch(key, kind):
        emit(dict(type="momentary_switch_event", momentary_switch_event=dict(key_code=key)), kind)

    for key in keys[:-1]:
        switch(key, "key_down")
    for tap in keys[-1].split(","):
        if tap.startswith("@"):
            emit(dict(type="frontmost_application_changed",
                      frontmost_application=dict(bundle_identifier=tap[1:], detection_source="workspace")))
        else:
            switch(tap, "key_down")
            switch(tap, "key_up")
    for key in reversed(keys[:-1]):
        switch(key, "key_up")
    # event_queue::utility adds this immediately after the final physical
    # key-up. The output stage uses it to flush lazy modifier releases.
    emit(dict(type="device_keys_and_pointing_buttons_are_released"))
    queue[-1].update(state="virtual_event", event_time_stamp=queue[-2]["event_time_stamp"])
    return queue


def output(reports):
    """Read modifier state at each key-down and require a clean final release."""
    result = []
    held = set()
    consumer = set()
    mods = set()
    fn = False
    for report in reports:
        kind = report["type"]
        data = report[kind]
        if kind == "apple_vendor_top_case_input":
            fn = bool(data["keys"])
        elif kind == "consumer_input":
            # The upstream fixture maps unhandled F10 to the Mute usage.
            keys = {k["consumer_key_code"] for k in data["keys"]}
            for key in sorted(keys - consumer):
                result.append("+".join(sorted(mods | ({"fn"} if fn else set())) + ["consumer:" + key]))
            consumer = keys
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
    if held or consumer or mods or fn:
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


OPTIONAL_SETTINGS = {
    "exclude": ["com.google.Chrome", "com.vmware.fusion"], "tap_super": True,
    "spotlight_clipboard": True, "workspace_page_keys": True,
    "pinned": {"1": "com.apple.Terminal"}, "rectangle_displays": True,
    "terminal_home_end": True, "linux_terminal_keys": True, "linux_terminal_apps": ["iterm2", "ghostty", "wezterm", "kitty", "rio"],
}

def optional_cases(passthrough):
    for app in ("com.apple.Terminal", "com.googlecode.iterm2", "com.mitchellh.ghostty",
                "com.github.wez.wezterm", "net.kovidgoyal.kitty", "com.raphaelamorim.rio"):
        yield from terminal_options(app)
        for key, suffix in (("home", "h"), ("end", "f"), ("fn+left_arrow", "h"), ("fn+right_arrow", "f")):
            yield app, key, "escape left_shift+o left_shift+" + suffix
    yield "org.alacritty", "left_control+delete_or_backspace", "left_control+w"
    yield from desktop_options(passthrough)


def terminal_options(app):
    yield app, "left_control+delete_or_backspace", "escape delete_or_backspace"
    yield app, "left_control+w", "left_control+w"
    for key in ("fn+delete_or_backspace", "delete_forward", "fn+delete_forward"):
        yield app, "left_control+" + key, "escape open_bracket 3 semicolon 5 left_shift+grave_accent_and_tilde"
        yield app, "left_control+" + key, "escape d", "USInternational-PC"
    for key, suffix in (("fn+left_arrow", "h"), ("fn+right_arrow", "f"), ("home", "h"), ("end", "f")):
        yield app, "left_control+" + key, "escape open_bracket 1 semicolon 5 left_shift+" + suffix


def desktop_options(passthrough):
    for app in ("com.apple.TextEdit", "com.google.Chrome", "com.vmware.fusion", UTM):
        skip = passthrough and app != "com.apple.TextEdit"
        yield app, "left_option", "" if skip else "left_command+spacebar"
        yield app, "left_option+c", "left_option+c" if skip else "left_control+c"
        command = 'shell:/usr/bin/open -g "$HOME/Applications/Linux Keyboard Clipboard.app"'
        yield app, "left_option+v", "left_option+v" if skip else command
        yield app, "right_control+v", "right_control+v"
        yield app, "left_control+v", "left_control+v" if skip else "left_command+v"
        for side in ("left_", "right_"):
            for direction, arrow in (("up", "left_arrow"), ("down", "right_arrow")):
                for key in ("page_" + direction, "fn+" + direction + "_arrow"):
                    chord = side + "option+" + key
                    yield app, chord, chord if skip else "left_command+left_option+" + arrow
        yield app, "left_option+m", "left_option+m" if skip else "left_command+m"
        yield app, "left_option+1", "left_option+1" if skip else "shell:/usr/bin/open -b com.apple.Terminal"
        history = "left_command+y" if app == "com.google.Chrome" else "left_command+h"
        yield app, "left_control+h", "left_control+h" if skip else history
        move = "shell:/usr/bin/open -g 'rectangle://execute-action?name=previous-display'"
        chord = "left_option+left_shift+left_arrow"
        yield app, chord, chord if skip else move


def run(engine, profile, folder, fixtures_for=cases):
    name = profile["name"]
    # CoreService expands each global simple modification with optional:any.
    simple = [{"type": "basic", "from": dict(m["from"], modifiers={"optional": ["any"]}),
               "to": m["to"]} for m in profile["simple_modifications"]]
    complex_rules = [m for rule in profile["complex_modifications"]["rules"] for m in rule["manipulators"]]
    (folder / "simple.json").write_text(json.dumps(simple))
    (folder / "complex.json").write_text(json.dumps(complex_rules))
    fixtures = []
    checks = list(fixtures_for(name == "Linux (except UTM)"))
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
        # This final F10 transformation is specific to the upstream test
        # fixture. Keep pre-function-key expectations in the portable table.
        if expected.endswith("+f10"):
            expected = expected[:-3] + "consumer:mute"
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
    customize = runpy.run_path(str(CONFIG.parents[1] / "scripts/manage-karabiner-profile"))["customize"]
    for name in ("Linux", "Linux (except UTM)"):
        profile, = [p for p in profiles if p["name"] == name]
        with tempfile.TemporaryDirectory() as folder:
            failures += run(engine, profile, Path(folder))
        customize(profile, name.endswith("(except UTM)"), OPTIONAL_SETTINGS)
        print("With local options:", end=" ", flush=True)
        with tempfile.TemporaryDirectory() as folder:
            failures += run(engine, profile, Path(folder), optional_cases)
    return int(failures != 0)


if __name__ == "__main__":
    sys.exit(main())
