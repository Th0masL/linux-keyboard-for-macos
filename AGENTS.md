# Working on Linux Keyboard for macOS

Run commands from the repository root. Read the [README](README.md) for the
user workflow, [shortcut tables](docs/shortcuts.md) for existing behavior and
[roadmap](ROADMAP.md) for what has actually been tested. Prefer common Linux
shortcuts. When apps disagree, document which behavior the change targets.

## Start with the physical keys

Identify the printed keys, target app, focused control, expected action and
a nearby context that must keep its current behavior. For example, Ctrl+C
copies selected text in a VS Code editor and interrupts in its terminal.
Check the current mapping before adding a rule.

```sh
./scripts/explain-shortcut --app finder Ctrl+H
./scripts/explain-shortcut --app vscode Ctrl+Left
./scripts/explain-shortcut --app utm --profile 'Linux (except UTM)' Ctrl+H
```

The tracer uses printed Apple keys and reads local options. Use `--role`
for focus-sensitive mappings and `--standard` for standard function keys.
It predicts events. To investigate a local conflict on the Mac, add
`--diagnose`. Avoid including personal paths or settings in shared logs.

## Choose where to implement the change

| Behavior | Source | Tests |
|---|---|---|
| Physical modifiers, app rules, navigation, function keys | `scripts/generate-karabiner` | `tests/test_generate_karabiner.py`, `tests/karabiner_engine.py` |
| Profile variants, optional rules and local settings | `scripts/manage-karabiner-profile` | `tests/test_manage_karabiner_profile.py` |
| VS Code and VSCodium focus-specific commands | `config/vscode-keybindings.json` and `scripts/manage-editor-keybindings` | `tests/test_manage_editor_keybindings.py` |
| Native macOS text editing | `scripts/manage-appkit-keybindings` | `tests/test_manage_appkit_keybindings.py`, `tests/test_macos_editing.py` |
| Bash, Readline and zsh | Shell snippets and `terminal-keys.*` in `config/`, `scripts/manage-shell-bindings` | `tests/test_shell_bindings.py`, `tests/test_terminal_check.py` |
| Conflicts with macOS shortcuts | `scripts/manage-macos-shortcuts`, `verify-macos-setup.sh` | `tests/test_manage_macos_shortcuts.py`, `tests/test_verifier.py` |

Keep Python tools dependency-free and shell scripts compatible with the
system Bash on macOS. Preserve user-owned settings and installer state.
If a feature manages another file, review preview, upgrade, removal and
`scripts/manage-recovery` coverage. Test those paths with a disposable home.

## Add a Karabiner shortcut

1. Find the closest rule in `layout(except_utm)`. Check for an existing
   macOS Command shortcut first. The base remap already covers most of them.
2. Match modifiers **after** simple modifications. Physical Left Control
   becomes Command, either Option becomes Control and either Command becomes
   Option. Use generic input modifiers when either side should work.
3. Use `rule()`, `man()` and existing condition groups. Keep the description
   prefix for that group because `disable_groups` uses it. Check rule order
   and avoid broad matches that shadow existing commands. The helper allows
   Caps Lock while requiring the other modifiers exactly.
4. Keep both generated profiles working. Use the existing UTM-aware scopes
   for general rules. Preserve the companion profile's modifier passthrough,
   including physical Right Control. Limit app actions to their intended
   bundles and focus roles. Check text fields and dialogs before mapping
   Return, Delete or a function key.
5. Add a positive case and a negative case. Cover both profiles and any
   relevant layouts, focus roles, Shift variants or Globe modes. For terminal
   sequences verify the bytes and the receiving program's behavior separately.

### Worked example from Finder

This existing rule in `scripts/generate-karabiner` maps physical Ctrl+H to
Finder’s Show Hidden Files command. Use it as a pattern without duplicating it.

```python
rule("finder: Ctrl+H toggles hidden files",
     man("h", "command", "period", "left_command+left_shift", IF_FINDER))
```

The corresponding fixture in `tests/karabiner_engine.py` starts with the
**physical** input, before the modifier remap.

```python
yield FINDER, "left_control+h", "left_command+left_shift+period"
```

For a similar change, assert that the Finder rule does not match in a
terminal. Use `cases()` for defaults and `optional_cases()` for local options.
If you introduce a new condition or output type, check the tracer and
`tests/test_explain_shortcut.py` as well.

## Regenerate and verify

```sh
./generate-karabiner          # after changing the generator
./generate-karabiner --check
./test
git diff --check
```

Treat `config/karabiner.json` as generated output. Include it with source
changes and inspect the diff for unexpected changes in either profile.
Use the default `TERMINAL_BUNDLE_ID` environment setting for repository
generation. Put personal choices in the user's local options file.

On macOS, `./scripts/check-karabiner-engine` downloads and compiles the
pinned upstream test runner. It replays events without installing a profile.
See [testing](docs/testing.md) for app checks and [terminal setup](docs/terminal.md)
for shell and terminal probes. Linux checks alone cannot confirm how macOS,
an app or the host keyboard handles input.

For routine development, avoid changing the live keyboard, system settings,
clipboard or shell startup files. Use an authorized test environment for live
installation and GUI tests. Preserve unrelated work. Obtain approval before
Git writes unless the user specifically requested them.

Update the affected guide and any changed README examples. Recheck the
mapping totals in “What you can do” when adding or removing entries. Count
the default Linux profile's simple modifications and complex manipulators,
the reference editor bindings once, and AppKit's `MANAGED` dictionary. The installation
test reads the first JSON example under `### Local settings` in the README.
Report the tested scope, skipped checks and remaining physical verification.
