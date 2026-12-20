#!/usr/bin/env python3
"""Tests for the reversible VS Code/VSCodium keybinding manager."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/manage-editor-keybindings"
SPEC = importlib.util.spec_from_loader(
    "manage_editor_keybindings",
    SourceFileLoader("manage_editor_keybindings", str(SCRIPT)),
)
assert SPEC and SPEC.loader
manager = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(manager)


class EditorReferenceTests(unittest.TestCase):
    def setUp(self):
        path = ROOT / "config/vscode-keybindings.json"
        self.bindings = manager.parse_bindings(path.read_text(encoding="utf-8"), path)

    def test_explorer_keys_leave_text_inputs_alone(self):
        bindings = self.bindings
        tree = "foldersViewVisible && filesExplorerFocus && listFocus && !inputFocus"
        for key, command, scope in (
            ("enter", "list.select", tree),
            ("f2", "renameFile", tree + " && !explorerResourceIsRoot && !explorerResourceReadonly"),
        ):
            self.assertEqual([b for b in bindings if b["key"] == key],
                             [{"key": key, "command": command, "when": scope}])

    def test_explorer_conflicts(self):
        for key in ("enter", "f2"):
            for scope in ("filesExplorerFocus", "listFocus && !inputFocus", "explorerViewletFocus"):
                custom = {"key": key, "command": "custom", "when": scope}
                self.assertEqual(manager.conflict_keys([custom], self.bindings), [key])
            for scope in ("editorTextFocus", "terminalFocus", "filesExplorerFocus && inputFocus",
                          "listFocus && !filesExplorerFocus", "openEditorsFocus && listFocus"):
                custom = {"key": key, "command": "custom", "when": scope}
                self.assertEqual(manager.conflict_keys([custom], self.bindings), [])

    def test_line_and_document_shortcuts_depend_on_focus(self):
        bindings = self.bindings

        def lookup(key, scope):
            binding, = [b for b in bindings if b["key"] == key and b["when"] == scope]
            return binding

        self.assertEqual(lookup("cmd+ctrl+shift+w", "isMac")["command"], "workbench.action.closeWindow")
        for key, line, document, sequence in [
            ("home", "cursorHome", "cursorTop", "\x01"),
            ("end", "cursorEnd", "cursorBottom", "\x05"),
        ]:
            for prefix, command in [("", line), ("cmd+", document)]:
                for shift, suffix in [("", ""), ("shift+", "Select")]:
                    editor = lookup(prefix + shift + key, "editorTextFocus")
                    self.assertEqual(editor["command"], command + suffix)
            terminal = lookup(key, "terminalFocus")
            self.assertEqual(terminal["command"], "workbench.action.terminal.sendSequence")
            self.assertEqual(terminal["args"]["text"], sequence)
        for key, command, byte in (("cmd+h", "editor.action.startFindReplaceAction", "\x08"),
                                   ("cmd+y", "redo", "\x19"),
                                   ("cmd+alt+shift+space", "editor.action.triggerSuggest", "\x00")):
            binding, = [b for b in bindings if b["key"] == key and "editorTextFocus" in b["when"]]
            self.assertEqual(binding["command"], command)
            self.assertEqual(lookup(key, "terminalFocus")["args"]["text"], byte)
        self.assertEqual(lookup("cmd+shift+f", "terminalFocus")["command"],
                         "workbench.action.terminal.focusFind")
        for key, command in (("pageup", "previousEditor"), ("pagedown", "nextEditor")):
            self.assertEqual(lookup("cmd+" + key, "editorTextFocus")["command"],
                             "workbench.action." + command)
        for key, command in (("shift+t", "new"), ("shift+w", "kill"),
                             ("pageup", "focusPrevious"), ("pagedown", "focusNext")):
            self.assertEqual(lookup("cmd+" + key, "terminalFocus")["command"],
                             "workbench.action.terminal." + command)
        self.assertEqual(lookup("ctrl+j", "!terminalFocus")["command"], "workbench.action.togglePanel")
        self.assertFalse(any(b["key"] in ("cmd+j", "ctrl+j") and b["when"] == "terminalFocus"
                             for b in bindings))
        for key in "bf":
            binding = lookup("alt+" + key, "terminalFocus")
            self.assertEqual(binding["command"], "workbench.action.terminal.sendSequence")
            self.assertEqual(binding["args"]["text"], "\x1b" + key)
        paste = lookup("cmd+shift+v", "editorTextFocus && !editorReadonly && editorLangId != markdown")
        self.assertEqual(paste["command"], "editor.action.pasteAsText")
        copy = lookup("cmd+shift+c", "terminalTextSelectedInFocused || (terminalFocus && terminalTextSelected)")
        self.assertEqual(copy["command"], "workbench.action.terminal.copySelection")
        self.assertEqual(lookup("cmd+shift+v", "terminalFocus")["command"],
                         "workbench.action.terminal.paste")
        self.assertEqual(lookup("cmd+c", "terminalFocus")["args"]["text"], "\x03")


class EditorKeybindingManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.output = io.StringIO()
        self.error_output = io.StringIO()
        self.stdout_redirect = contextlib.redirect_stdout(self.output)
        self.stderr_redirect = contextlib.redirect_stderr(self.error_output)
        self.stdout_redirect.__enter__()
        self.stderr_redirect.__enter__()
        self.addCleanup(self.stderr_redirect.__exit__, None, None, None)
        self.addCleanup(self.stdout_redirect.__exit__, None, None, None)
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.reference = self.root / "reference.json"
        self.state = self.root / "state.plist"
        self.code = self.root / "Code/User/keybindings.json"
        self.codium = self.root / "VSCodium/User/keybindings.json"
        manager.REFERENCE = self.reference
        manager.OPTIONS = self.root / "options.json"
        manager.STATE = self.state
        manager.EDITORS = {"VS Code": self.code, "VSCodium": self.codium}
        self.write_reference([self.binding("cmd+c", "\u0003")])

    def tearDown(self) -> None:
        self.temporary.cleanup()

    @staticmethod
    def binding(key: str, text: str) -> dict[str, object]:
        return {
            "key": key,
            "command": "workbench.action.terminal.sendSequence",
            "args": {"text": text},
            "when": "terminalFocus",
        }

    def write_reference(self, bindings: list[dict[str, object]]) -> None:
        import json

        self.reference.write_text(json.dumps(bindings, indent=2) + "\n", encoding="utf-8")

    def test_optional_home_end_only_changes_integrated_terminals(self):
        manager.REFERENCE = ROOT / "config/vscode-keybindings.json"
        original = manager.reference_bindings()
        manager.OPTIONS.write_text('{"terminal_home_end":true}')
        changed = manager.reference_bindings()
        self.assertEqual([b for b in changed if b not in original],
                         [self.binding("home", "\x1bOH"), self.binding("end", "\x1bOF")])
        manager.OPTIONS.write_text('{"terminal_home_end":1}')
        with self.assertRaises(ValueError):
            manager.reference_bindings()

    def test_linux_keys_are_scoped_and_reversible(self):
        manager.REFERENCE = ROOT / "config/vscode-keybindings.json"
        for path in (self.code, self.codium):
            path.parent.mkdir(parents=True)
            path.write_text('[{"key":"ctrl+9","command":"custom"}]\n')
        manager.install()
        before = self.code.read_text()
        manager.OPTIONS.write_text('{"linux_editor_terminal_keys":true}')
        self.assertEqual(manager.check(), 1)
        manager.install()
        self.assertEqual(manager.check(), 0)
        for path in (self.code, self.codium):
            bindings = manager.parse_bindings(path.read_text(), path)
            for key, text in (("cmd+backspace", "\x1b\x7f"), ("cmd+delete", "\x1b[3;5~"),
                              ("cmd+home", "\x1b[1;5H"), ("cmd+end", "\x1b[1;5F")):
                self.assertEqual([item for item in bindings if item.get("key") == key
                                  and item.get("when") == "terminalFocus"], [self.binding(key, text)])
            original = manager.parse_bindings(before, path)
            self.assertEqual([b for b in bindings if b.get("when") != "terminalFocus"],
                             [b for b in original if b.get("when") != "terminalFocus"])
        manager.OPTIONS.unlink()
        manager.install()
        self.assertEqual(self.code.read_text(), before)
        self.assertEqual(self.codium.read_text(), before)

    def test_crlf_survives_reinstall_and_uninstall(self) -> None:
        self.code.parent.mkdir(parents=True)
        original = b'[\r\n  // keep\r\n  {"key":"a","command":"example"}\r\n]\r\n'
        self.code.write_bytes(original)
        manager.install()
        installed = self.code.read_bytes()
        self.assertNotIn(b"\n", installed.replace(b"\r\n", b""))
        self.assertEqual(manager.check(), 0)
        manager.install()
        self.assertEqual(self.code.read_bytes(), installed)
        manager.uninstall()
        self.assertEqual(self.code.read_bytes(), original)

    def test_bindings_appended_after_managed_block(self) -> None:
        self.code.parent.mkdir(parents=True)
        for prefix in ("", '{"key":"a"}', '{"key":"a"},'):
            for reinstall in (False, True):
                with self.subTest(prefix=prefix, reinstall=reinstall):
                    self.code.write_text("[" + prefix + "]", encoding="utf-8")
                    manager.install()
                    text = self.code.read_text(encoding="utf-8")
                    self.code.write_text(
                        text[:-1] + '/* keep , */ , {"key":"b"}]', encoding="utf-8"
                    )
                    if reinstall:
                        self.assertEqual(manager.install(), 0)
                    self.assertEqual(manager.uninstall(), 0)
                    restored = self.code.read_text(encoding="utf-8")
                    self.assertIn("/* keep , */", restored)
                    expected = [{"key": "a"}] if prefix else []
                    self.assertEqual(manager.parse_bindings(restored, self.code),
                                     expected + [{"key": "b"}])

    def test_existing_jsonc_is_restored_byte_for_byte(self) -> None:
        original = """// user header
[
  { "key": "cmd+x", "command": "example", "when": "editorTextFocus" }, // keep
]
"""
        self.code.parent.mkdir(parents=True)
        self.code.write_text(original, encoding="utf-8")

        self.assertEqual(manager.install(), 0)
        installed = self.code.read_text(encoding="utf-8")
        self.assertIn(manager.BEGIN_MARKER, installed)
        self.assertEqual(len(manager.parse_bindings(installed, self.code)), 2)

        self.assertEqual(manager.uninstall(), 0)
        self.assertEqual(self.code.read_text(encoding="utf-8"), original)

    def test_new_file_is_removed_on_uninstall(self) -> None:
        self.code.parent.mkdir(parents=True)
        self.assertEqual(manager.install(), 0)
        self.assertTrue(self.code.exists())
        self.assertEqual(manager.uninstall(), 0)
        self.assertFalse(self.code.exists())

    def test_exact_old_reference_copy_is_migrated_without_duplicates(self) -> None:
        self.code.parent.mkdir(parents=True)
        copied = self.reference.read_text(encoding="utf-8")
        self.code.write_text(copied, encoding="utf-8")

        self.assertEqual(manager.install(), 0)
        installed = manager.parse_bindings(self.code.read_text(encoding="utf-8"), self.code)
        self.assertEqual(installed, manager.parse_bindings(copied, self.reference))
        self.assertIn(manager.BEGIN_MARKER, self.code.read_text(encoding="utf-8"))

        self.assertEqual(manager.uninstall(), 0)
        self.assertFalse(self.code.exists())

    def test_reinstall_upgrades_the_owned_block(self) -> None:
        original = "[\n  {\"key\": \"cmd+x\", \"command\": \"example\"}\n]\n"
        self.code.parent.mkdir(parents=True)
        self.code.write_text(original, encoding="utf-8")
        self.assertEqual(manager.install(), 0)

        self.write_reference(
            [self.binding("cmd+c", "\u0003"), self.binding("cmd+d", "\u0004")]
        )
        self.assertEqual(manager.install(), 0)
        installed = manager.parse_bindings(self.code.read_text(encoding="utf-8"), self.code)
        self.assertEqual(len(installed), 3)
        self.assertEqual(manager.uninstall(), 0)
        self.assertEqual(self.code.read_text(encoding="utf-8"), original)

    def test_upgrade_preserves_later_overrides_and_warns_about_the_key(self):
        self.code.parent.mkdir(parents=True)
        manager.install()
        override = '{"key":"CMD+C","when":"terminalFocus","command":"custom"}'
        self.code.write_text(self.code.read_text().rstrip()[:-1] + ', ' + override + ']')
        self.write_reference([self.binding("cmd+c", "\x03"), self.binding("cmd+d", "\x04")])
        manager.install()
        content = self.code.read_text()
        self.assertLess(content.index(manager.END_MARKER), content.index(override))
        self.assertIn("overlapping custom bindings for cmd+c", self.output.getvalue())
        manager.audit(self.code)
        self.assertIn("CONFLICT\tcmd+c", self.output.getvalue())
        manager.uninstall()
        self.assertIn(override, self.code.read_text())

    def test_user_supplied_bindings_can_replace_the_entire_block(self):
        self.code.parent.mkdir(parents=True)
        manager.install()
        current = self.code.read_text().rstrip()[:-1]
        duplicate = self.reference.read_text().strip()[1:-1]
        self.code.write_text(current + ", " + duplicate + "]")
        manager.install()
        self.assertNotIn(manager.BEGIN_MARKER, self.code.read_text())
        self.assertFalse(self.state.exists())
        manager.install()
        manager.uninstall()
        self.assertIn(duplicate, self.code.read_text())

    def test_conflicts_ignore_unrelated_scopes_and_removal_commands(self):
        reference = [self.binding("cmd+shift+c", "test")]
        for scope, command, expected in [
            ("editorTextFocus", "custom", []), ("terminalFocus", "-custom", []),
            ("terminalFocus", "custom", ["cmd+shift+c"]), ("", "custom", ["cmd+shift+c"])
        ]:
            custom = {"key": "shift+cmd+c", "command": command, "when": scope}
            self.assertEqual(manager.conflict_keys([custom], reference), expected)

    def test_failed_upgrade_keeps_previous_ownership(self):
        self.code.parent.mkdir(parents=True)
        manager.install()
        before = self.code.read_bytes(), self.state.read_bytes()
        self.write_reference([self.binding("cmd+d", "\x04")])
        with mock.patch.object(manager, "atomic_write_text", side_effect=OSError("test")):
            with self.assertRaises(OSError):
                manager.install()
        self.assertEqual((self.code.read_bytes(), self.state.read_bytes()), before)
        manager.uninstall()
        self.assertFalse(self.code.exists())

    def test_reinstall_is_idempotent(self) -> None:
        self.code.parent.mkdir(parents=True)
        self.code.write_text(manager.EMPTY_DOCUMENT, encoding="utf-8")
        self.assertEqual(manager.install(), 0)
        installed = self.code.read_bytes()
        state = self.state.read_bytes()
        backups = sorted(self.code.parent.glob("keybindings.json.backup.*"))

        self.assertEqual(manager.install(), 0)
        self.assertEqual(self.code.read_bytes(), installed)
        self.assertEqual(self.state.read_bytes(), state)
        self.assertEqual(sorted(self.code.parent.glob("keybindings.json.backup.*")), backups)

    def test_uninstall_preserves_an_edited_managed_block(self) -> None:
        self.code.parent.mkdir(parents=True)
        self.code.write_text(manager.EMPTY_DOCUMENT, encoding="utf-8")
        self.assertEqual(manager.install(), 0)
        edited = self.code.read_text(encoding="utf-8").replace(
            "workbench.action.terminal.sendSequence", "user.changed.command", 1
        )
        self.code.write_text(edited, encoding="utf-8")

        self.assertEqual(manager.uninstall(), 1)
        self.assertEqual(self.code.read_text(encoding="utf-8"), edited)
        self.assertTrue(self.state.exists())

    def test_jsonc_parser_preserves_comment_like_string_content(self) -> None:
        text = """[
  {"key":"cmd+x", "command":"send", "args":{"text":"https://x/*y*/"}},
] // trailing comment
"""
        parsed = manager.parse_bindings(text, "memory")
        self.assertEqual(parsed[0]["args"]["text"], "https://x/*y*/")

    def test_audit_reports_count_missing_bindings_and_unscoped_leaks(self) -> None:
        self.write_reference(
            [self.binding("cmd+c", "\u0003"), self.binding("cmd+d", "\u0004")]
        )
        self.code.parent.mkdir(parents=True)
        self.code.write_text(
            '[{"key":"cmd+c","command":"workbench.action.terminal.sendSequence",'
            '"args":{"text":"\\u0003"},"when":"terminalFocus"},'
            '{"key":"cmd+x","command":"example"}]\n',
            encoding="utf-8",
        )

        self.assertEqual(manager.audit(self.code), 0)
        output = self.output.getvalue()
        self.assertIn("COUNT\t2", output)
        self.assertIn("MISSING\tcmd+d", output)
        self.assertIn("LEAK\tcmd+x", output)


if __name__ == "__main__":
    unittest.main()
