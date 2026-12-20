# Release notes

## 1.0.0-rc.1 — 2026-12-21

This release candidate keeps the existing Linux and Linux (except UTM)
keyboard mappings. It focuses on diagnosing conflicts and safely reversing
installer changes.

### Install or update

Follow the [quick start](README.md#quick-start). If using the source archive,
extract it and start with the preview from the extracted directory.
Use the same base profile name as your existing installation.

```sh
./install-karabiner-config.sh --version
./install-karabiner-config.sh --preview Linux
./install-karabiner-config.sh Linux
./verify-macos-setup.sh
```

### Changes

- Full uninstall checks the Karabiner profiles, native bindings, editor
  settings and shell snippets before removing files. Run
  `./install-karabiner-config.sh --preview-uninstall` to check without writing.
- Full operations that change configuration keep one private undo point.
  [Review recovery instructions](README.md#undo-the-last-change) before
  using `./install-karabiner-config.sh --restore-last`.
- Run `./scripts/explain-shortcut --diagnose --app vscode Ctrl+Shift+Right`
  to trace a shortcut and check active system assignments, user bindings
  and possible extension commands. Use `--app codium` for VSCodium.
- Unknown installer flags are rejected to prevent accidental profile creation.

### Compatibility and limits

See the [VM results](ROADMAP.md#latest-validation-boundary) for application
versions, coverage and open questions. Physical input, Globe handling,
UTM forwarding and individual extension settings still need local validation.
Recovery requires an intact snapshot and unchanged tracked files. Retain
your separate macOS shortcut backup and any personal shell startup changes.
