"""Portable checks of the offline Karabiner fixture adapter."""

import runpy
import unittest
from pathlib import Path


engine = runpy.run_path(str(Path(__file__).with_name("karabiner_engine.py")))


def report(keys=(), modifiers=()):
    return {"type": "keyboard_input", "keyboard_input": {
        "keys": [{"key_code": key} for key in keys], "modifiers": list(modifiers),
    }}


class EngineReportTests(unittest.TestCase):
    def test_press_order_and_modifier_changes(self):
        reports = [
            report(["escape"]), report(), report(["a"], ["left_shift"]),
            report(["a"]), report(), report(["a"]), report(),
        ]
        self.assertEqual(engine["output"](reports), ["escape", "left_shift+a", "a"])

    def test_mute_key_and_release(self):
        down = {"type": "consumer_input", "consumer_input": {"keys": [{"consumer_key_code": "mute"}]}}
        up = {"type": "consumer_input", "consumer_input": {"keys": []}}
        reports = [report([], ["left_option"]), down, down, up, report()]
        self.assertEqual(engine["output"](reports), ["left_option+consumer:mute"])
        self.assertIn("unreleased keys or modifiers", engine["output"]([down]))

    def test_wrong_modifier_and_missing_release_are_detected(self):
        actual = engine["output"]([report(["c"], ["left_command"]), report()])
        self.assertNotEqual(actual, engine["normalized"]("left_control+c"))
        for last in [report(["c"]), report([], ["left_control"])]:
            self.assertIn("unreleased keys or modifiers", engine["output"]([last]))

    def test_physical_modifier_order_and_final_release(self):
        queue = engine["events"]("com.apple.Terminal", "left_control+fn+delete_or_backspace")
        keys = [e["event"]["momentary_switch_event"]["key_code"] for e in queue[2:-1]]
        self.assertEqual(keys, ["left_control", "fn", "delete_or_backspace",
                                "delete_or_backspace", "fn", "left_control"])
        self.assertEqual(queue[-1]["event"]["type"], "device_keys_and_pointing_buttons_are_released")
        self.assertEqual(queue[-1]["event_time_stamp"], queue[-2]["event_time_stamp"])

    def test_focus_changes_while_modifier_is_held(self):
        queue = engine["events"]("com.apple.TextEdit", "left_control+c,@com.apple.Terminal,c")
        self.assertEqual([e["event_type"] for e in queue[2:-1]],
                         ["key_down", "key_down", "key_up", "single", "key_down", "key_up", "key_up"])
        self.assertEqual(queue[5]["event"]["frontmost_application"]["bundle_identifier"],
                         "com.apple.Terminal")

    def test_same_inputs_different_utm_expectations(self):
        def index(passthrough):
            cases = list(engine["cases"](passthrough))
            mapped = {(app, chord, *layout): expected for app, chord, expected, *layout in cases}
            self.assertEqual(len(mapped), len(cases))
            return mapped

        full, excluded = index(False), index(True)
        self.assertEqual(full.keys(), excluded.keys())
        self.assertEqual(full[("com.utmapp.UTM", "left_control+c")], "left_command+c")
        for key in full:
            expected = key[1] if key[0] == "com.utmapp.UTM" else full[key]
            self.assertEqual(excluded[key], expected)
