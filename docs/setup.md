[Home](../README.md) · [Shortcuts](shortcuts.md) · [Setup](setup.md) · [Terminal](terminal.md) · [Testing](testing.md)

# Installation and configuration

Start with the [quick start](../README.md#quick-start). Run all commands from
the repository root. Replace `Linux` with your base profile name if you chose another.

[Upgrade](#upgrade-an-existing-installation) · [Recovery](#undo-the-last-change) · [Uninstall](#remove-the-layout) · [UTM](#using-utm-on-a-mac-host) · [Options](#local-settings-and-additional-vm-clients) · [macOS settings](#manual-macos-settings)

## Upgrade an existing installation

From your checkout, use the same base profile name as before, even if the
UTM companion is active. The installer keeps that selection.

```sh
git pull --ff-only
./install-karabiner-config.sh --preview Linux
./install-karabiner-config.sh Linux
```

The preview checks for edits to managed files and shows eligible macOS
shortcut changes. Installation also checks that the generated configuration
is current, backs up the Karabiner configuration and refreshes any previously
installed shell snippets. Open a new terminal if a snippet changed.

The installer merges native shortcuts into
`~/Library/KeyBindings/DefaultKeyBinding.dict` and adds a block to VS Code
and VSCodium when their user configuration directories exist. Restart open
native apps. If Home and End still scroll while renaming files in Finder,
wait for file transfers to finish before relaunching Finder.

If final verification fails, the changes are already installed. Address the
reported settings and rerun `./verify-macos-setup.sh`.

## Undo the last change

Each full installation, upgrade or uninstall that changes managed files
saves one undo point. You can inspect it before restoring.

```sh
./install-karabiner-config.sh --preview-restore
./install-karabiner-config.sh --restore-last
```

The backup at `~/.config/linux-keyboard-for-macos/backups/last-installation.json`
contains local configuration. Keep it private. Restore checks all tracked
files for later changes and stops if any differ. It restores changed file
contents and ownership records, removes files created by the operation
and consumes the undo point. A repeat install with no changes keeps it.

This covers the two profiles and their configuration file, AppKit, editor
bindings, shell snippets and options changed during a full operation.
Standalone component commands and older installations have no such snapshot.
Keep the separate macOS shortcut restore command. Shell startup files and
system shortcuts stay as they are. Restart native apps, open a fresh terminal
and check the active profile in Karabiner after restoring.

## Remove the layout

The first command checks all four components without writing files.
The second repeats those checks before making changes. Resolve any
reported conflicts before retrying.

```sh
./install-karabiner-config.sh --preview-uninstall
./install-karabiner-config.sh --uninstall
```

For a custom base name, append it after `--uninstall`. This removes both
managed profiles, native and editor bindings, and managed shell files.
It restores a replaced profile and the previous selection. Follow the
printed reminders to remove shell startup lines and restore macOS shortcuts
using the restore command saved during installation.

| To remove only | Run |
|---|---|
| Native bindings | `./install-karabiner-config.sh --uninstall-keybindings` |
| VS Code and VSCodium bindings | `./install-karabiner-config.sh --uninstall-editor-keybindings` |
| Shell snippets | `./install-karabiner-config.sh --uninstall-shell-bindings` |

## Keep personal shortcuts

- **Native apps** — Uninstall restores previous values and preserves newer
  edits. If reinstall detects a changed or missing managed binding, remove
  the native bindings first to keep your changes as the new baseline.
- **VS Code and VSCodium** — The installer backs up the file and preserves
  comments, unrelated bindings and the position of its block. Custom shortcuts
  below it retain priority. Older copies of the complete reference file are
  adopted without duplicating entries. Review warnings about conflicting
  shortcuts in Keyboard Shortcuts. Different `when` expressions can overlap.
- **Profiles and editor blocks** — If an edit prevents removal, back up your
  edits and restore the managed content from a known good copy before retrying.

## Using UTM on a Mac host

The installer creates two profiles on the host. Switch between them from
the Karabiner-Elements menu bar icon whenever you change guests.

| Profile | With UTM focused | In other apps |
|---|---|---|
| `Linux` (selected on first install) | Full host remapping | Full remapping |
| `Linux (except UTM)` | Pass physical modifiers through | Full remapping |

Use the second profile when a guest already remaps its own keyboard. It
reverses the five positional mappings. It also distinguishes a physical
Right Control on extended keyboards from a remapped Right Option. Both
keys reach the guest with their original identities. This applies to all
UTM windows (`com.utmapp.UTM`), including settings. Release
held keys before switching. macOS and UTM can still intercept shortcuts.

To upgrade, rerun `./install-karabiner-config.sh` with the original base
profile name. A custom name such as `Work` creates `Work` and
`Work (except UTM)`. If an unrelated profile already uses the companion
name, rename it before installing. Upgrades keep the companion selected
if it was active. Reinstall and uninstall both check the two profiles for
edits before making changes. A mismatch stops the operation. Back up
any edits and restore the installed profile from a known good copy before
trying again. The installer stores the first pre-installation profile
for restoration on uninstall.

## Local settings and additional VM clients

See the [example options file](../README.md#local-settings-and-additional-vm-clients).
Keep only the fields you need. Use Karabiner-EventViewer’s *Frontmost
Application* tab to find bundle IDs.

- `exclude` extends **only** the companion profile. Use exact, case-sensitive
  bundle IDs from EventViewer's Frontmost Application tab, especially for
  Fusion, Parallels, Windows App and VNC viewers with separate guest processes.
  The example includes Screen Sharing. UTM always stays on this list.
- `pinned` maps Super+1 through Super+9 to apps you specify. These numbers
  are independent of Dock order. `terminal` sets the Ctrl+Alt+T target.
- `tap_super` opens Spotlight when you tap and release Left Option by itself
  within 250 ms. Holding it for another shortcut keeps its Super role.
- `workspace_page_keys` adds Super+PageUp/PageDown for adjacent Spaces.
  Set the two Mission Control shortcuts described below first.
- `spotlight_clipboard` assigns Left Super+V to the [optional clipboard helper](#spotlight-clipboard-history).
- `rectangle_displays` uses [Rectangle's URL actions](https://github.com/rxhanson/Rectangle#url-actions)
  for Super+Shift+Left/Right to move to the previous/next display.
  Enable this only if you already use Rectangle.
- `terminal_home_end` sends [xterm Home and End](terminal.md#optional-terminal-home-and-end) for full-screen terminal programs.
- `linux_terminal_keys` enables [GNU nano shortcuts in Apple Terminal](terminal.md#optional-gnu-nano-shortcuts-in-apple-terminal).
- `linux_editor_terminal_keys` enables the [same shortcuts in VS Code and VSCodium terminals](terminal.md#gnu-nano-in-vs-code-and-vscodium).
- `linux_terminal_apps` selects [additional terminals](terminal.md#other-terminals-ssh-and-tmux) for the four GNU nano shortcuts.
- `linux_remote_keys` enables matching prompt bindings in SSH and tmux sessions on the machine where the shell files are installed.
- `disable_groups` removes groups of Karabiner rules from both profiles.
  Names are `browser`, `finder`, `terminal`, `window`, `editing`, `fkeys`,
  `Sublime Text`, `JetBrains macOS keymap` and `VS Code and VSCodium`.
  Modifier rotation, overlapping general rules, optional local actions,
  editor bindings and AppKit settings are independent of those switches.

Run `./install-karabiner-config.sh --preview Linux` to check Karabiner, AppKit,
detected editor bindings and previously managed shell files without changing
them. The preview uses your current options and lists eligible macOS shortcut
changes. It skips confirmation prompts and the post-install system checks. Then
run `./install-karabiner-config.sh Linux` to apply them. Substitute your
original base name if needed. Remove an option and reinstall to go back
to its default. Local settings leave the generated repository file alone.

## Manual macOS settings

The installer checks for conflicting shortcuts after installing the profiles
and editor bindings. It lists proposed changes and asks separately about
Mission Control and Spaces, Windows > Halves, and Input Sources. Only groups
with eligible changes appear. Type `y` or `yes` to approve a group. If you
use Control+Space to switch keyboard layouts, decline the Input Sources
prompt. These settings affect all profiles for the current macOS account.

The installer saves one backup for the approved groups and prints the
[restore command](#preview-macos-shortcut-changes). With redirected input
or output it only previews shortcut changes. It never signs you out.
The installation report marks saved fixes awaiting a new login and still
flags unresolved conflicts. Running `./verify-macos-setup.sh` separately
always checks the active shortcuts.

To change settings manually, open **System Settings → Keyboard → Keyboard Shortcuts**. In the table, `[1]+[3]` means physical Left Control + Left Command with the Linux profile active. macOS receives Command + Option.

| Pane | Setting |
|---|---|
| Keyboard Shortcuts > Modifier Keys | Restore Defaults on *every* keyboard in the dropdown |
| Keyboard Shortcuts > Mission Control | rebind *Mission Control*, *Application windows*, *Move left/right a space* to `[1]+[3]`+arrow |
| Keyboard Shortcuts > Mission Control > Show Desktop | Keep F11 enabled. |
| Keyboard Shortcuts > Spotlight > Show Spotlight search | Keep Command+Space enabled. |
| Keyboard Shortcuts > Windows > Halves | Set Left and Right to Control+Option+Command+Left/Right. Disable Top and Bottom. |
| Keyboard Shortcuts > Windows | Keep Fill and Return to Previous Size at their defaults. |
| Keyboard Shortcuts > Input Sources | untick both rows |

Window tiling requires macOS 15 or newer. To record each new shortcut,
hold Control, Option and Command and press the corresponding arrow.
Run `./verify-macos-setup.sh` and check that both Halves rows pass.
With a Finder window active, press either printed Option key with Left,
then Right. The window should move to the corresponding half each time.
If you previously disabled the entire Halves group, enable just Left and
Right and replace both shortcuts. For hosts without tiling, leave Halves off.
Fill stays on the current desktop. Restore returns to the previous size
instead of minimizing the window.

The default `Halves` rows can appear as `⌃🌐←` and look like they need the Globe key. They
do not. Every arrow key carries the function bit, so `Ctrl+↑` and `fn+Ctrl+↑`
are indistinguishable to macOS. Left enabled, they silently swallow the
`Control`+arrow events Karabiner sends to your terminal, breaking word movement
and history search with no visible cause.

### Preview macOS shortcut changes

Run `./scripts/manage-macos-shortcuts` without arguments for a read-only
preview. It needs the Xcode Command Line Tools. The tool looks for the four
enabled Mission Control actions on their original Control+arrows and proposes
Command+Option+arrows. It also proposes turning off input switching on
Control+Space or Control+Option+Space. Keep those shortcuts if you rely on
them to change keyboard layouts.

Add `--halves` to include Windows > Halves on macOS 15 or newer. This moves
Left and Right to Control+Option+Command+Left/Right and disables Top and
Bottom when they use Control+Up/Down. Fill and Return to Previous Size
stay unchanged. Without this flag the tool leaves all four Halves alone,
so they may still intercept Control+arrows.

Close System Settings first. Use the same user account for both steps.

```sh
# Preview and apply all eligible changes, including Halves
./scripts/manage-macos-shortcuts --halves
./scripts/manage-macos-shortcuts --halves --apply
# To undo, substitute the backup path printed when applying
./scripts/manage-macos-shortcuts --restore "/path/to/shortcuts-example.plist"
```

The tool skips disabled and customized shortcuts, mismatched saved and live
values, and destinations already assigned to another enabled system shortcut
in the current session or saved preferences. It backs up
only affected entries in `~/.config/linux-keyboard-for-macos/backups/`.
Restore refuses to overwrite a later edit to an affected entry. Sign out and
back in after applying or restoring and run `./verify-macos-setup.sh`.
Uninstalling the Karabiner profiles leaves these separate settings in place.
If you applied changes in separate runs, restore the relevant backups in
reverse order.

### Switching Spaces

With a Linux profile active, set **Move left a space** and **Move right
a space** in Keyboard Shortcuts → Mission Control. Record physical Left
Control + Command + Left/Right. The entries should show Command + Option
+ Left/Right. Run `./verify-macos-setup.sh` to check both. These settings
also free Control+arrows for terminal apps.

With `workspace_page_keys` enabled, either printed Option + Page Up/Down
sends the same shortcuts. On compact keyboards use Option + Globe +
Up/Down. This also takes over Right Control + Page Up/Down because Right
Control and Right Option both produce the same modifier after rotation.
Create a second desktop or use a full-screen window to try both directions.

### Spotlight clipboard history

On macOS 26, press either Option + Space, release both, then press Left
Control + 4. Spotlight may offer to enable [clipboard history](https://support.apple.com/guide/mac-help/mchl40d5b86b/mac).
That decision is yours. History can include sensitive copied text.

For single-shortcut access with **Left Option + V** (Super+V), install this
optional helper with Apple's Command Line Tools.

```sh
./scripts/install-macos-helper spotlight-clipboard
open -g "$HOME/Applications/Linux Keyboard Clipboard.app"
```

Grant Accessibility to Linux Keyboard Clipboard and try the open command
again. Then add `"spotlight_clipboard": true` to your existing options
and rerun `./install-karabiner-config.sh Linux`. The shortcut leaves
Left Control + V and Right Control + V alone.

The helper opens Spotlight's Apps view and directs Command+4 only to
Spotlight. It exits after each invocation and does not read or enable
clipboard history. It depends on the macOS 26 Spotlight interface. If the
panel changes or Spotlight is unavailable, use the two-step shortcut.
To remove it, turn the option off, reinstall the profiles, remove the
Accessibility entry and move the helper to Trash.
