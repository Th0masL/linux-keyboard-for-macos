[Home](../README.md) · [Shortcuts](shortcuts.md) · [Setup](setup.md) · [Terminal](terminal.md) · [Testing](testing.md)

# Troubleshooting and tests

Run commands from the repository root. Start with the affected shortcut
or [verify the installation](#installed-configuration). For shell and
terminal issues, try the [guided terminal check](terminal.md#guided-terminal-check).

[Physical keys](#short-physical-check) · [Repository checks](#repository-checks) · [Compatibility report](#compatibility-report) · [Karabiner engine](#karabiner-engine-checks) · [Desktop Check](#optional-desktop-check-on-macos) · [Project structure](#project-structure)

## Explain a shortcut

For a shortcut that behaves unexpectedly, run one command on the Mac.

```sh
./scripts/explain-shortcut --diagnose --app vscode Ctrl+Shift+Right
```

This traces the physical combination and compares the output with active
macOS shortcuts for common keys. In VS Code and VSCodium it also reads
the default user's keybindings and installed extension manifests. It reports
missing bindings, possible overrides with their entry numbers and extension
commands that share the key. It never loads extension code. A matching
extension can be disabled or inactive in the current focus. Check Keyboard
Shortcuts in the editor for the active command. Named editor profiles and
custom extension directories may have different settings.

Use the printed Apple key names. Modifiers default to the left side.
`Delete` means the key marked ⌫ and `Forward Delete` means ⌦.

```sh
./scripts/explain-shortcut --app terminal Ctrl+Left
./scripts/explain-shortcut --app vscode Globe+Left
./scripts/explain-shortcut --app chrome-beta --role AXWebArea Globe+Right
./scripts/explain-shortcut --app utm --profile 'Linux (except UTM)' Ctrl+Click
```

The diagnostic reads the project rules and local options, warns about a
missing or different installed profile, and shows the held modifiers and
expected output. It can also show terminal bytes and matching editor bindings.
Use `--layout ABC`, `--standard` for standard F-keys or `--role AXTextArea`
for a text field. The defaults assume U.S. input, media keys and unknown
focus. This predicts one shortcut at a time. It does not collect keystrokes,
execute mapped actions or detect interception by another app.

## Installed configuration

Run the verifier on the Mac where you installed the profile.

```sh
./verify-macos-setup.sh
```

The installer runs this same verifier after installation. It reports
Karabiner setup requests for background services, Accessibility, Input
Monitoring and driver approval. It also checks driver connection alerts,
configuration access and virtual keyboard readiness when the CLI provides
them. Missing status produces a warning. No permission is granted by the
verifier. The shortcut audit includes word editing, Go to Folder, new folder
and Command+Enter.

The verifier checks the active input source first. If unavailable, it labels
the last saved layout separately. Disabled Left and Right window tiling
shortcuts are informational. Enable them only if you want Option+Left/Right
to tile windows. Active shortcuts that intercept Control+arrow still fail
verification.

The report compares the selected Linux profile and its paired profile with
the repository and your local options. It identifies changed rules, checks
common overlapping Karabiner triggers, and reports dedicated browser and
terminal mappings for apps found in the standard installation folders.
Matching rules indicate configuration coverage. Use Desktop Check to verify
behavior in an application.

For each installer-managed shell, the verifier starts fresh interactive
and login sessions with your normal startup files. This also runs commands
in those files. It compares effective Bash and zsh bindings with the project
snippets in the current terminal environment. Each probe times out after
eight seconds. The report lists expected actions for mismatches and omits
shell startup output. Run it inside the terminal where you see a problem.
Startup code that requires a real TTY can behave differently in the probe.

The installer preview and verifier also compare common shortcuts against
active macOS system shortcuts, saved assignments and custom menu shortcuts.
For example, if macOS assigns Command+C to another action, the report flags
Ctrl+C. **Active** means the assignment is in the running session.
**Saved** means the enabled preference differs from the active assignment
or has no live entry. Review it before signing out.

For an **App Shortcuts** warning, open System Settings → Keyboard → Keyboard
Shortcuts → App Shortcuts. Check All Applications or the app identified by
its bundle ID. The audit shows the key combination and omits menu titles.
Keep intentional assignments. The check covers common editing, terminal,
tab and window shortcuts, using U.S. or ABC letter positions. It checks
global menu shortcuts and selected app preferences, including Chrome Beta,
VS Code and VSCodium. Third-party shortcut managers and shortcuts defined
inside apps can still intercept keys.

The editor audit identifies overlapping entries by their position in
`keybindings.json` and the affected project focus condition. It recognizes
common conjunctions such as `terminalFocus && terminalTextSelected`.
Complex expressions, extension defaults and arbitrary Karabiner conditions
still need manual review. A warning indicates a potential conflict.

## Short physical check

Use disposable files and a new browser window. The keys below are the
**printed Apple key labels**. Test on the host outside UTM first. To test
inside a macOS guest, use `Linux (except UTM)` on the host and `Linux` in
the guest. Optional helpers must run on the Mac handling the shortcut.

1. Open two blank Chrome tabs. Left Control + W should close one. Reopen
   it with Left Control + Shift + T. Command + F4 should close the window
   with both tabs. Add Globe if the keyboard sends a media key.
2. With Finder Cut running, select a disposable file. Press Left Control
   + X and then Left Control + V in another folder. Check both folders.
   Repeat with Escape between cut and paste. The source should remain.
3. With two desktops, Left Control + Command + Right and then Left should
   change desktops and return. With the optional page keys, try Option +
   Globe + Down, then Option + Globe + Up.
4. With the clipboard option enabled, press Left Option + V in Chrome.
   Spotlight should show the clipboard view or its setup screen. Dismiss
   it with Escape and verify the browser tab stayed the same.
5. In a terminal, Left Control + C should interrupt `sleep 30`. Try Left
   Control + Left/Right on a line containing two words. The cursor should
   move between words without changing desktops.

## Repository checks

Run the repository checks after changing code or mappings.

```sh
./test
```

This runs Python syntax checks, all unit tests, generated-configuration
freshness, shell syntax checks, and ShellCheck when it is installed. Local
Vim and tmux checks run when available. SSH checks are opt-in. On
macOS, a Carbon check reads the built-in U.S., ABC and U.S. International PC
layout tables without changing your input source. With Swift, it also exercises native editing in an offscreen AppKit
text view and a local WebKit page. WebKit checks plain and rich text with
and without line wrapping, including whether deleting a word preserves
the other word's formatting. These tests use an isolated home
directory and leave your installed bindings alone. The same
command runs automatically in GitHub Actions on pushes and pull requests.

## Compatibility report

Run one command to collect the repository results, the installed setup
on macOS and optional local terminal checks in a Markdown table.

```sh
./scripts/check-compatibility --sessions > compatibility.md
```

The report goes to standard output. Progress goes to standard error. Each
failed row includes the command to run for details. A failed check returns
a nonzero exit status even if later checks pass. The macOS setup check
starts login and interactive shells with your normal startup files.
`--sessions` uses temporary files to test Bash, zsh, Vim and less.

For the additional offline engine suite, add `--engine`. This downloads
and builds the pinned sources on macOS. To include GUI tests, first build
and authorize Desktop Check as described below, then select the checks
explicitly on a disposable, unlocked Mac. Leave the keyboard and mouse alone.

```sh
./scripts/check-compatibility --sessions --desktop dialogs textedit chrome-editing code-focus
```

Run `./scripts/check-compatibility --help` for the supported modes.
The report omits raw logs and never enables clipboard replacement.

## Karabiner engine checks

On a Mac with Xcode Command Line Tools, run the same additional check used
by the macOS CI workflow.

```sh
./scripts/check-karabiner-engine
```

This downloads the [Karabiner-Elements 17.0.0 test runner](https://github.com/pqrs-org/Karabiner-Elements/tree/v17.0.0/tests/src/manipulator)
source and its matching DriverKit headers, checks both archive digests and
compiles in a temporary directory. No installation, admin privileges, running
Karabiner service or keyboard permissions are required. The regular `./test`
command stays independent of these downloads.

The harness starts with physical Apple keys and a simulated foreground app
and input source. Function-key cases also simulate the macOS preference.
It runs simple and complex rules in separate stages, then
compares the output queue with independent expectations for each profile.
It checks modifier state on key presses, ordered sequences, changes of
focus while Ctrl is held, final release and a separate set of local options.
The upstream fixture reports unhandled F10 as the Mute media usage.
Shell actions are compared as strings and never executed. No key events
are sent to the desktop.

Use `tests/karabiner_engine.py` to add cases. The engine check stops at the
virtual device queue. OS shortcut interception, host forwarding, real
function-key hardware, terminal bytes and application commands still need
the separate checks described in [ROADMAP.md](../ROADMAP.md).

## Optional Desktop Check on macOS

Use a disposable, unlocked Mac session. The helper needs Accessibility
permission. The GUI checks temporarily bring the test apps to the front.
These checks send the **macOS output** of a mapping. Most keyboard events
target a specific process. The dialogs and click tests use session events
with focus checks.
Use the engine and physical checks to test the input side.

```sh
./scripts/check-desktop build
# Allow Linux Keyboard Check in Privacy & Security → Accessibility.
./scripts/check-desktop dialogs
./scripts/check-desktop finder
./scripts/check-desktop finder-views
./scripts/check-desktop finder-editing
./scripts/check-desktop textedit
./scripts/check-desktop chrome
./scripts/check-desktop chrome-beta
./scripts/check-desktop brave
./scripts/check-desktop chrome-clicks
./scripts/check-desktop chrome-beta-clicks
./scripts/check-desktop brave-clicks
./scripts/check-desktop finder-clicks
./scripts/check-desktop code-clicks
./scripts/check-desktop codium-clicks
./scripts/check-desktop chrome-editing
./scripts/check-desktop chrome-beta-editing
./scripts/check-desktop brave-editing
./scripts/check-desktop safari-editing
./scripts/check-desktop firefox-editing
./scripts/check-desktop safari-tabs
./scripts/check-desktop firefox-tabs
./scripts/check-desktop code
./scripts/check-desktop codium
./scripts/check-desktop code-focus
./scripts/check-desktop codium-focus
./scripts/check-desktop code-daily
./scripts/check-desktop codium-daily
# With Homebrew GNU nano and U.S. input
./scripts/check-desktop code-nano
./scripts/check-desktop codium-nano
# In a fresh standalone terminal with a U.S. keyboard layout
./scripts/check-terminal --desktop
./scripts/check-terminal --desktop-linux-keys
```

Use U.S. input and English browser labels for these checks.
The tab tests type `ab cd` in the address bar and check Home, End, word
movement, selection and deletion. They press Escape without submitting
a search. Browser suggestions may still send text to a search provider.
Dismiss startup prompts before running the checks. The `chrome`,
`chrome-beta` and `brave` checks open ten local tabs to distinguish Ctrl+9 (last
tab) from selecting the ninth tab. They also verify new, close, reopen,
reload, Find, address focus, history navigation, tab switching and movement,
window closing, source, downloads and history. If Brave asks to close all
tabs, the checker verifies the dialog and cancels it.

The `-clicks` checks use temporary links, files or folders.
`finder-clicks` checks adding and removing one file with Ctrl+click and
compares Shift+click selections in all four Finder views. Use name sorting
with grouping off so the three files appear in order.
These checks move the pointer and send clicks through the macOS session.
The checker verifies the active fixture title and the app under the pointer
before clicking. Use a disposable session and leave the mouse and keyboard
alone during the check.

The browser editing checks also use a local chat fixture in a text area
and a rich text field. They verify Enter, a real newline with Shift+Enter
and Command+Enter from printed Control+Enter. Nothing is submitted.
A website decides which combination sends a message.

Each browser editing check runs 86 other editing cases and two page scroll
checks. It verifies focus, caret movement, selection and word deletion
in a single-line input, a text area and an editable HTML block containing
bold and italic words. Both multiline editors also run with a paragraph
wrapped across three lines. The checker compares exact caret and selection
offsets at word, line, paragraph and document boundaries. Custom web
editors may handle keys differently.
Chrome, Chrome Beta and Brave use temporary profiles with
the apps in `/Applications`. Safari and Firefox open a local test page in
your browser, which may record it in history. Finish any first-run prompts
before testing. The tab checks open two local pages in the same window,
switch between them, close and reopen the second tab, then test history,
reload, zoom and address focus. Use a disposable session with default tab
ordering. The checker closes only test tabs that still have focus.

**Optional formatting check** — This replaces the clipboard, which UTM
may share with the host. It never saves the previous contents. Append
`--replace-clipboard` to `textedit` or a browser editing check to test
formatted paste instead of navigation.

```sh
./scripts/check-desktop textedit --replace-clipboard
./scripts/check-desktop chrome-beta-editing --replace-clipboard
```

The check first verifies that normal paste preserves styled text. It then
checks that Ctrl+Shift+V inserts the same words in the destination style.
Keep the test window focused and avoid copying anything during the check.

The `dialogs` check opens native Save and Open panels in a temporary
directory. It edits the filename, uses Command+Up to reach the parent,
creates a subfolder with Command+Shift+N and Return, then cancels the
panel. It needs English labels and checks the Create button before
confirming. Individual apps may handle these keys differently.

The `finder-views` check opens separate temporary folders in icon, list,
column and gallery view. It verifies the focused role and selected item,
renames a scratch folder and checks Enter in each view, including Right
in column view. It also navigates up, back and forward, opens and dismisses
Go to Folder and creates a folder. It leaves the clipboard and Trash alone.

The TextEdit check opens a temporary text file. It measures a wrapped line
at the current window width and checks Home, End, word and paragraph movement
with and without Shift. The Finder editing check
uses a temporary folder in list view and cancels the rename. Both check
caret position, selection, word deletion and undo. Install the AppKit
bindings and relaunch the apps before testing.

The `code-focus` and `codium-focus` checks use a temporary project and
isolated profiles with extensions disabled. They check word selection and
deletion in Settings search, Find and workspace Search. They switch between
Search, the editor, the terminal and terminal Find three times. The terminal
must receive Ctrl+C, Ctrl+A and Ctrl+B in order. The checks also verify
opening and renaming a scratch file in Explorer. Use U.S. input and
English UI labels.

The daily editor checks use U.S. input, English UI labels and the bundled
JavaScript language support. They save and compare edits in a disposable
file and check tab switching, Find and Replace, Quick Open, the Command
Palette, search, comments, line movement, next occurrence, suggestions,
rename and go to definition. The separate `code` and `codium` checks
verify which terminal receives input after Ctrl+PageUp and Ctrl+PageDown.

The two nano checks use an isolated copy of the optional editor bindings.
Each runs GNU nano from Bash and zsh and checks the saved multi-page
document. They look for nano in /opt/homebrew/bin and /usr/local/bin.

The build installs `~/Applications/Linux Keyboard Check.app`. Build once
and reuse it. Set `DESKTOP_CHECK_IDENTITY` to an existing code-signing
identity before building for a consistent signature across builds.
Ad hoc rebuilds may require reauthorization. The runner never changes
system permissions. Chrome uses a fresh profile and local HTML files.
The editor checks use temporary profiles, a scratch text file, a fixed
Python receiver and the bindings copied at build time. Extensions and
Workspace Trust are disabled only in these disposable profiles to run
the fixture unattended. Keep other files out of the test windows. The
helper closes its own processes when a test ends. Rebuild after editing
the reference bindings. VS Code or VSCodium must be installed
in Applications or your user Applications folder.
The terminal test expects a standalone terminal that accepts dynamic
window titles. Keep it focused, outside SSH and tmux. A unique title
acknowledges each of the 38 checks. If the title does not update, use
the guided check. Remove the app and its Accessibility entry when finished.

## Project structure

| File | Purpose |
|---|---|
| `generate-karabiner` | stable root command for the Python generator |
| `generate-karabiner.sh` | compatibility wrapper for the former command |
| `install-karabiner-config.sh` | list profiles, verify, and merge all managed configuration |
| `config/karabiner.json` | generated Karabiner configuration |
| `config/vscode-keybindings.json` | reference VS Code/VSCodium configuration |
| `config/zshrc-snippet.zsh` | zsh prompt bindings |
| `config/bashrc-snippet.bash` | interactive Bash bindings |
| `config/inputrc-snippet` | optional Readline bindings |
| `scripts/explain-shortcut` | trace a key combination and diagnose possible conflicts |
| `scripts/diagnose-bindings` | check shell bindings in fresh sessions |
| `scripts/manage-macos-shortcuts` | preview, apply and restore macOS shortcut changes |
| `scripts/manage-recovery` | save and restore the last full installer change |
| `scripts/manage-shell-bindings` | manage standalone shell files and check source lines |
| `scripts/check-terminal` | guided and automatic terminal byte checks |
| `scripts/install-macos-helper` | build an optional Finder Cut or Spotlight clipboard app |
| `scripts/check-desktop` | build or run optional macOS GUI checks |
| `tests/desktop.swift` and `tests/editor_probe.py` | foreground fixtures and isolated terminal receiver |
| `scripts/check-terminal-sessions` | automatic shell and Vim checks locally, over SSH and inside tmux |
| `scripts/check-compatibility` | Markdown report for repository, installation and selected checks |
| `scripts/check-karabiner-engine` | build and run the upstream macOS engine tests |
| `tests/karabiner_engine.py` | physical shortcut fixtures and output comparisons |
| `scripts/generate-karabiner` | dependency-free Python source of truth |
| `scripts/manage-karabiner-profile` | safely install/remove and restore the owned Karabiner profiles |
| `scripts/manage-appkit-keybindings` | safely install/remove native editing bindings |
| `scripts/manage-editor-keybindings` | safely install/remove VS Code/VSCodium bindings |
| `tests/` | generator and reversible-manager regression tests |
| `test` | dependency-free repository test runner used locally and in CI |
| `verify-macos-setup.sh` | read-only macOS checks |

`config/karabiner.json` is generated. Edit the tables in
`scripts/generate-karabiner` and re-run the root command after changes.

```sh
./generate-karabiner          # rewrite karabiner.json
./generate-karabiner --check  # fail if karabiner.json is stale
./install-karabiner-config.sh    # apply it
```

Each group in the generator carries a comment explaining its **scoping**, which
is the easy thing to get wrong. A wrong scope fails silently: the key just does
something else.
