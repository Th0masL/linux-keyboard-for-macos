# Linux Keyboard for macOS

[![Test](https://github.com/Th0masL/linux-keyboard-for-macos/actions/workflows/test.yml/badge.svg)](https://github.com/Th0masL/linux-keyboard-for-macos/actions/workflows/test.yml)

**Keep your Linux shortcuts when you switch to a Mac.** In VS Code and VSCodium, <kbd>Control</kbd> + <kbd>C</kbd> copies selected text in the editor and interrupts a running command in the terminal. The shortcut follows your focus.

[Quick start](#quick-start) · [Shortcut reference](docs/shortcuts.md) · [Terminal setup](docs/terminal.md) · [Troubleshooting](#troubleshooting) · [Release notes](CHANGELOG.md)

![Mac keys and Linux roles. Left Control acts as Ctrl, Option acts as Super, and Command acts as Alt.](docs/keyboard.svg)

Karabiner-Elements maps the bottom row by **physical position**. Use Left Control for Ctrl, Command for Alt and Option for Super. You still get the native macOS app switcher and Spotlight.

## What you can do

The project ships with **347 mapping entries** across Karabiner, native macOS text editing and VS Code/VSCodium. A single shortcut can have several entries so it works differently in an editor, a terminal or a browser.

<details>
<summary>How the 347 entries are counted</summary>

| Where | Entries | What they cover |
|---|---:|---|
| [Karabiner · Linux profile](config/karabiner.json) | 268 | 5 modifier remaps and 263 mappings grouped into 96 rules |
| [VS Code and VSCodium](config/vscode-keybindings.json) | 68 | One shared set of bindings for the editor, Explorer and integrated terminal |
| [Native macOS text editing](scripts/manage-appkit-keybindings) | 11 | Movement, selection and word deletion in apps that use AppKit text bindings |

The total counts the default `Linux` profile once. It excludes the overlapping UTM profile, optional settings and shell snippets. The installer adds editor bindings only for editors it detects.

</details>

These examples use common Linux shortcuts. Your desktop or app may have different defaults. The last column shows **the keys printed on your Mac**. Use Left Control for Ctrl and Globe for Fn.

### Edit text and work in the terminal

| Action | Linux shortcut | Press on your Mac |
|---|---|---|
| Move one word at a time | `Ctrl+←/→` | `Control+←/→` |
| Select the next word | `Ctrl+Shift+→` | `Control+Shift+→` |
| Delete the previous word | `Ctrl+Backspace` | `Control+⌫` |
| Jump to the start or end of a line | `Home` / `End` | `Globe+←` / `Globe+→` |
| Interrupt a running command | `Ctrl+C` | `Control+C` |
| Copy or paste in a terminal | `Ctrl+Shift+C/V` | `Control+Shift+C/V` |
| Search your shell history | `Ctrl+R` | `Control+R` |

### Write code and browse the web

| Action | Linux shortcut | Press on your Mac |
|---|---|---|
| Search the workspace or the focused terminal in VS Code and VSCodium | `Ctrl+Shift+F` | `Control+Shift+F` |
| Toggle the integrated terminal | `Ctrl+Backtick` | `Control+Backtick` |
| Switch adjacent editor or browser tabs | `Ctrl+PageUp/PageDown` | `Control+Globe+↑/↓` |
| Reopen a closed browser tab | `Ctrl+Shift+T` | `Control+Shift+T` |
| Go back or forward in a browser | `Alt+←/→` | `Command+←/→` |

### Manage files and windows

| Action | Linux shortcut | Press on your Mac |
|---|---|---|
| Enter a folder path in Finder | `Ctrl+L` | `Control+L` |
| Show or hide hidden files | `Ctrl+H` | `Control+H` |
| Go to the parent folder | `Alt+↑` | `Command+↑` |
| Switch applications | `Alt+Tab` | `Command+Tab` |
| Open the app launcher (Spotlight on macOS) | `Super+Space` | `Option+Space` |
| Tile a window to either side [after setup](docs/setup.md#manual-macos-settings) | `Super+←/→` | `Option+←/→` |

The [full shortcut reference](docs/shortcuts.md) covers Chrome and Chrome Beta, Brave, Firefox, Safari, Finder, IDEs and terminal apps.

## Quick start

On your Mac, install and open [Karabiner-Elements](https://karabiner-elements.pqrs.org) and complete its permission prompts. You’ll also need Git and Python 3, available through Apple’s Command Line Tools. The base setup requires no Homebrew packages.

### 1. Preview the changes

```sh
git clone https://github.com/Th0masL/linux-keyboard-for-macos.git
cd linux-keyboard-for-macos
./install-karabiner-config.sh --preview Linux
```

Already have the repository? Start in its directory and [follow the upgrade steps](docs/setup.md#upgrade-an-existing-installation).

> [!IMPORTANT]
> The installer backs up and replaces an existing profile named `Linux`. To keep a personal profile with that name, choose a different base name in both commands. Leave macOS **Modifier Keys** at their defaults so the remapping runs only once.

### 2. Install

```sh
./install-karabiner-config.sh Linux
```

The installer creates two Karabiner profiles, adds native text editing shortcuts and merges bindings into VS Code and VSCodium when it finds their user settings. It checks for conflicts before writing.

Press Enter to skip optional changes. If you accept [macOS shortcut changes](docs/setup.md#manual-macos-settings), save the printed restore command and sign out and back in. These settings affect your whole macOS account.

### 3. Try it

Restart open native apps such as TextEdit. Type a few words, select them with <kbd>Control</kbd> + <kbd>A</kbd>, then copy and paste with <kbd>Control</kbd> + <kbd>C</kbd> and <kbd>Control</kbd> + <kbd>V</kbd>.

The installer runs verification automatically. To check again after a restart or a settings change, run `./verify-macos-setup.sh`. If verification reports an issue, the installed changes stay in place.

## Make it yours

### Using UTM on a Mac host

Choose a profile from the Karabiner menu bar icon. Both work the same outside UTM unless you configure additional exclusions.

| Host profile | When to use it |
|---|---|
| **Linux** | Everyday use, including UTM guests where you want the host mappings. |
| **Linux (except UTM)** | A guest that already remaps its keyboard. The host passes the physical modifiers through to UTM. |

For a Mac guest running this project, use **Linux (except UTM)** on the host and **Linux** in the guest. macOS and UTM can still intercept some keys. [More about profiles](docs/setup.md#using-utm-on-a-mac-host)

### Terminal and shell bindings

For history search and word editing at the prompt, install the optional [Bash and zsh bindings](docs/terminal.md#shell-bindings).

```sh
./install-karabiner-config.sh --install-shell-bindings both
```

Use `bash` or `zsh` in place of `both` for one shell. The installer writes separate files, warns about potential conflicts and asks before appending missing startup lines. Open a new terminal afterward.

Using nano? Check [GNU nano in Apple Terminal](docs/terminal.md#optional-gnu-nano-shortcuts-in-apple-terminal) or [integrated terminals](docs/terminal.md#gnu-nano-in-vs-code-and-vscodium). Apple’s `nano` can open Pico, which handles some shortcuts differently.

### Local settings and additional VM clients

Set only the options you need in `~/.config/linux-keyboard-for-macos/options.json`.
The Linux shortcut Ctrl+Alt+T (Left Control + Command + T on a Mac) opens iTerm2 by default. To open Apple Terminal,
use `{"terminal": "com.apple.Terminal"}` or add that field to your existing
JSON object. For Ghostty use `com.mitchellh.ghostty`. Find other bundle IDs
in Karabiner-EventViewer's *Frontmost Application* tab.

<details>
<summary>Example with every option, including additional VM clients</summary>

```json
{
  "terminal": "com.apple.Terminal",
  "exclude": ["com.vmware.fusion", "com.parallels.desktop.console",
              "com.microsoft.rdc.macos", "com.apple.ScreenSharing"],
  "pinned": {"1": "com.apple.finder", "2": "com.apple.Terminal"},
  "tap_super": false,
  "terminal_home_end": false,
  "linux_terminal_keys": false,
  "linux_editor_terminal_keys": false,
  "linux_terminal_apps": [],
  "linux_remote_keys": false,
  "rectangle_displays": false,
  "workspace_page_keys": false,
  "spotlight_clipboard": false,
  "disable_groups": []
}
```

</details>

After editing the file, preview and reinstall with your original base name. [Explore all options](docs/setup.md#local-settings-and-additional-vm-clients), including app shortcuts, tapping Super for Spotlight and additional VM clients.

## Troubleshooting

**One shortcut behaves differently?** Use the key names printed on the Mac. This example checks word selection in VS Code.

```sh
./scripts/explain-shortcut --diagnose --app vscode Ctrl+Shift+Right
```

The command traces the mapping, checks common macOS shortcuts and flags possible editor overrides. It reads configuration without recording keystrokes. [How to interpret the results](docs/testing.md#explain-a-shortcut)

**Wondering what’s been tested?** The [compatibility roadmap](ROADMAP.md) separates Karabiner engine tests, live app checks and physical keyboard results. See [known limitations](docs/shortcuts.md#limitations) for external keyboards, window switching and mouse behavior.

## Undo the last change

Full installs, upgrades and uninstalls that change managed files save one undo point. Preview it first. Recovery stops if tracked files have changed since that operation.

```sh
./install-karabiner-config.sh --preview-restore
./install-karabiner-config.sh --restore-last
```

### Remove the layout

To remove the managed profiles and bindings, run the preflight check and then uninstall.

```sh
./install-karabiner-config.sh --preview-uninstall
./install-karabiner-config.sh --uninstall
```

Recovery and uninstall leave your shell startup files and macOS shortcuts unchanged. After uninstalling, [remove any shell startup lines](docs/setup.md#remove-the-layout) you added and use the saved shortcut restore command if needed.

## Project guides

- [Shortcut reference](docs/shortcuts.md) explains [how the remapping works](docs/shortcuts.md#how-it-works) and covers editing, browsers, Finder, development tools and the desktop.
- [Setup and recovery](docs/setup.md) covers profiles, options, system conflicts and backups.
- [Terminal guide](docs/terminal.md) covers Bash, zsh, SSH, tmux, Vim and GNU nano.
- [Tests and project structure](docs/testing.md) explains how to verify or change the mappings.

This project started as a fork of [rux616/karabiner-windows-mode](https://github.com/rux616/karabiner-windows-mode). Released into the public domain under [the Unlicense](LICENSE.txt).
