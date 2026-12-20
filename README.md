# Linux Keyboard for macOS

[![Test](https://github.com/Th0masL/linux-keyboard-for-macos/actions/workflows/test.yml/badge.svg)](https://github.com/Th0masL/linux-keyboard-for-macos/actions/workflows/test.yml)

Use familiar Linux shortcuts on a Mac. Press the physical Control key with C
to copy in Finder or interrupt a command in a terminal. Control with Left or
Right moves by word. The key next to the space bar (Command on a Mac)
acts as Linux Alt for application switching.

See the [release notes](CHANGELOG.md) for compatibility and upgrade details.

## Quick start

Install [Karabiner-Elements](https://karabiner-elements.pqrs.org) and make sure
`python3` is available. Apple's Command Line Tools include Python 3.
The base setup requires no Homebrew packages or third-party Python modules.

```sh
git clone https://github.com/Th0masL/linux-keyboard-for-macos.git
cd linux-keyboard-for-macos
./install-karabiner-config.sh --preview Linux
```

Review the preview. The installer backs up and replaces an existing profile
named `Linux`. To keep using that profile separately, choose another base
name for both preview and installation.

```sh
./install-karabiner-config.sh Linux
```

1. Press Enter to skip any optional changes. If you accept macOS shortcut
   changes, save the printed restore command and sign out and back in.
2. Restart open native apps such as TextEdit. Review any remaining
   [macOS settings](#manual-macos-settings) flagged by the installer.
3. Run `./verify-macos-setup.sh` to check the result.

Use **Linux** for everyday use. If a macOS guest has its own remapping,
select **Linux (except UTM)** from the host's Karabiner menu.
[See how both profiles work](#using-utm-on-a-mac-host).

### Common tasks

| Goal | Where to start |
|---|---|
| Undo an install or uninstall | [Restore the previous configuration](#undo-the-last-change) |
| Update or remove the layout | [Installation and configuration](#installation-and-configuration) |
| Look up a shortcut | [Key positions](#key-positions-1-2-3-4-5) and [full mapping](#the-full-mapping) |
| Choose a terminal or exclude another VM client | [Local settings](#local-settings-and-additional-vm-clients) |
| Set up Bash or Zsh | [Shell bindings](#shell-bindings) |
| Use GNU nano | [Apple Terminal](#optional-gnu-nano-shortcuts-in-apple-terminal) or [VS Code and VSCodium](#gnu-nano-in-vs-code-and-vscodium) |
| Troubleshoot a shortcut | [Explain a shortcut](#explain-a-shortcut), [verification and tests](#verification-and-tests), [limitations](#limitations) and [compatibility roadmap](ROADMAP.md) |
| Explore the implementation | [How it works](#how-it-works) and [project structure](#project-structure) |

## Key positions: [1] [2] [3] [4] [5]

Once you remap the modifiers, the printed labels are misleading, so the five
modifier keys are referred to by position. The brackets mark a modifier
position, so `[4]+1` means "the fourth modifier plus the 1 key".

```
        [1]       [2]        [3]      spacebar      [4]       [5]
PC:    Ctrl      Super       Alt                     Alt     Super
Mac:  Control    Option    Command                 Command   Option
Here: Command   Control    Option                  Option   Control
```

Left to right, ignoring `fn` and the arrow cluster. **Position 1 is the same key
on both platforms.** What differs is what the OS binds to it: Linux puts
copy/paste/save on position 1, macOS puts them on positions 3 and 4.

### The missing sixth key

The left side has three modifier positions; the right side of an Apple keyboard
has only two. The mappings mirror the positions that exist:

| Position | Printed key | Produces | Linux role |
|---|---|---|---|
| `[1]` | Left Control | Command | Ctrl |
| `[2]` | Left Option | Control | Super / real Control |
| `[3]` | Left Command | Option | Alt |
| `[4]` | Right Command | Option | Alt |
| `[5]` | Right Option | Control | Super / real Control |

Thus `[3]` and `[4]` are interchangeable Alt positions, while `[2]` and `[5]`
are interchangeable Super/Control positions. Apple provides no third modifier
key on the right that could mirror `[1]`. Copy/paste/save therefore remain
left-side shortcuts.

## How it works

Instead of translating dozens of shortcuts app by app, **remap the five
modifier positions once** so the corner key becomes the one macOS treats as
Command and both sides follow the Linux positions:

```
[1]  ->  Command    the "Linux Ctrl" role: copy, paste, save, quit, find
[2]/[5]  ->  Control    real Control / the "Linux Super" position
[3]/[4]  ->  Option     the "Linux Alt" role
```

Five lines of config. Every `Cmd` shortcut in every app immediately lands on
`[1]`, with no per-app rules, including webviews, Electron apps and native
dialogs that per-app remapping cannot reach. As a bonus, `Cmd+Tab` sits exactly
where Linux puts `Alt+Tab`.

Everything after the positional remapping is exception handling:

| Layer | Job |
|---|---|
| Karabiner `simple_modifications` | the five positional mappings |
| Karabiner `complex_modifications` | terminal control characters, windows and navigation |
| macOS Keyboard Shortcuts | workspaces and Mission Control, moved to `[1]+[3]`+arrow |
| AppKit `DefaultKeyBinding.dict` | Linux-style navigation, selection and word deletion in native editors |
| Bash / zsh startup files | optional history, navigation and editing bindings |
| VS Code/VSCodium `keybindings.json` | 51 focus-aware bindings |

**The remapping must live in Karabiner, not in the macOS Modifier Keys pane.**
Set in both places it applies twice, and `[1]` ends up as Option. The Karabiner
version also covers every keyboard at once, and lives in this repo where
"Restore Defaults" cannot reach it. The verifier warns if it finds a macOS-level
remap.

**VS Code needs its own bindings** because Karabiner only knows which app is
frontmost, not whether focus is in the editor or the integrated terminal. Those
need opposite behaviour for the same key: `[1]+C` must copy in the editor and
interrupt in the terminal. Only VS Code can tell them apart, using `when`
clauses.

### Using UTM on a Mac host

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

### Local settings and additional VM clients

Set only the options you need in `~/.config/linux-keyboard-for-macos/options.json`.
For example, Ctrl+Alt+T opens iTerm2 by default. To open Apple Terminal,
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
- `terminal_home_end` sends [xterm Home and End](#optional-terminal-home-and-end) for full-screen terminal programs.
- `linux_terminal_keys` enables [GNU nano shortcuts in Apple Terminal](#optional-gnu-nano-shortcuts-in-apple-terminal).
- `linux_editor_terminal_keys` enables the [same shortcuts in VS Code and VSCodium terminals](#gnu-nano-in-vs-code-and-vscodium).
- `linux_terminal_apps` selects [additional terminals](#other-terminals-ssh-and-tmux) for the four GNU nano shortcuts.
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

## The full mapping

Every combination this repo touches. The Linux and macOS columns show the
**default** shortcut as printed on the keys; the last column is what you press
after installing.

### Clipboard, files, app-level

These need no rules at all. The positional remapping alone puts them on `[1]`.

| Action | Linux | macOS | Here |
|---|---|---|---|
| Copy | `Ctrl+C` | `Cmd+C` | `[1]+C` |
| Cut | `Ctrl+X` | `Cmd+X` | `[1]+X` |
| Paste | `Ctrl+V` | `Cmd+V` | `[1]+V` |
| Select all | `Ctrl+A` | `Cmd+A` | `[1]+A` |
| Undo | `Ctrl+Z` | `Cmd+Z` | `[1]+Z` |
| Redo | `Ctrl+Shift+Z` | `Cmd+Shift+Z` | `[1]+Shift+Z` |
| Save | `Ctrl+S` | `Cmd+S` | `[1]+S` |
| Open | `Ctrl+O` | `Cmd+O` | `[1]+O` |
| New | `Ctrl+N` | `Cmd+N` | `[1]+N` |
| Print | `Ctrl+P` | `Cmd+P` | `[1]+P` |
| Find | `Ctrl+F` | `Cmd+F` | `[1]+F` |
| Close tab | `Ctrl+W` | `Cmd+W` | `[1]+W` |
| Quit app | `Ctrl+Q` | `Cmd+Q` | `[1]+Q` *(outside terminals)* |
| New tab | `Ctrl+T` | `Cmd+T` | `[1]+T` |
| Reload page | `Ctrl+R` | `Cmd+R` | `[1]+R` |
| Address bar | `Ctrl+L` | `Cmd+L` | `[1]+L` |
| Toggle comment | `Ctrl+/` | `Cmd+/` | `[1]+/` |

### Clicks with modifiers

Use the printed Left Control key with a primary click. The Linux profiles
already turn it into Command, so the pointer needs no separate remapping.

| Printed keys | Expected action with default app settings |
|---|---|
| Control+click on a browser link | Open a background tab |
| Control+Shift+click on a browser link | Open a foreground tab |
| Shift+click on a browser link | Open a window |
| Control+click in Finder | Toggle one item in the selection |
| Shift+click in Finder list, column or gallery view | Extend the selection to that item |
| Shift+click in Finder icon view | Add a separate item to the selection |
| Control+click on a symbol in VS Code or VSCodium | Go to definition if the language service supports it |

Custom mouse settings can change these actions. With `Linux (except UTM)`,
the host forwards the physical modifiers while UTM is focused.

### Text navigation

Hold Shift with Home, End, Ctrl+Home or Ctrl+End to extend the selection.
TextEdit also maps Ctrl+Y to redo, Ctrl+Shift+V to Paste and Match Style,
Ctrl+Insert to copy and Shift+Insert to paste. These Insert bindings
require an actual Insert key.

| Action | Linux | macOS | Here |
|---|---|---|---|
| Move by word | `Ctrl+←/→` | `Option+←/→` | `[1]+←/→` |
| Select by word | `Ctrl+Shift+←/→` | `Option+Shift+←/→` | `[1]+Shift+←/→` |
| Delete previous word | `Ctrl+Backspace` | `Option+Delete` (`⌫`) | `[1]+Backspace` (`[1]+⌫` on a Magic Keyboard) |
| Delete next word | `Ctrl+Delete` | `Fn+Option+Delete` (`⌦`) | `[1]+Delete` (`[1]+Fn+⌫` on a compact Magic Keyboard) |
| Next / previous tab | `Ctrl+Tab` / `Ctrl+Shift+Tab` | `Ctrl+Tab` | `[1]+Tab` / `[1]+Shift+Tab` |
| Line start / end | `Home` / `End` | `Cmd+←/→` | `Fn+←/→` |
| Document start / end | `Ctrl+Home` / `Ctrl+End` | `Cmd+↑/↓` | `[1]+Fn+←/→` |
| Paragraph boundaries in TextEdit, Notes text areas and supported browsers | `Ctrl+↑/↓` | `Option+↑/↓` | `[1]+↑/↓`, add Shift to select |

In Chrome, Chromium, Brave, Firefox and Safari, Home and End scroll to the top
and bottom when Karabiner reports page focus (`AXWebArea`). Ctrl+Home and
Ctrl+End do the same there. Safari uses Command+Up/Down for page scrolling.
Chrome, Chromium, Brave and Firefox use native Home/End. In text fields and when
the focus role is unavailable, the table above applies. Shift selection
shortcuts stay the same.

In a wrapped paragraph, Home and End target the visible line. Ctrl+Left
and Ctrl+Right move by word. At a wrap between words, End can include
the separating space while Ctrl+Right stops before it. Ctrl+Up and
Ctrl+Down target paragraph boundaries. Linux browsers differ on those
two shortcuts, so the profiles keep the same paragraph behavior across
supported Mac browsers.

In Notes, the paragraph shortcut applies only
when the note body has focus (`AXTextArea`).

The **Here** column uses Linux key names and behaviour, regardless of the Mac
keycap. On a compact Magic Keyboard, the key printed `delete` (`⌫`) occupies the
PC Backspace position, so `[1]+⌫` deletes the previous word. Hold `Fn` with it
to produce the PC Delete key (`⌦`), so `[1]+Fn+⌫` deletes the next word.

### Terminal

Karabiner handles terminal keystrokes. The optional [shell bindings](#shell-bindings)
interpret those keystrokes at the Bash or zsh prompt.

| Action | Linux | macOS | Here |
|---|---|---|---|
| All terminal control letters | `Ctrl+A`..`Z` | `Ctrl+A`..`Z` | `[1]+A`..`Z` |
| Start/clear Pico selection | `Ctrl+^` | `Ctrl+^` | `[1]+Shift+6` |
| Interrupt | `Ctrl+C` | `Ctrl+C` | `[1]+C` |
| Suspend | `Ctrl+Z` | `Ctrl+Z` | `[1]+Z` |
| Delete character / EOF | `Ctrl+D` | `Ctrl+D` | `[1]+D` |
| Clear screen | `Ctrl+L` | `Ctrl+L` | `[1]+L` |
| Start / end of line | `Ctrl+A` / `Ctrl+E` | `Ctrl+A` / `Ctrl+E` | `[1]+A` / `[1]+E` |
| Kill before / after cursor | `Ctrl+U` / `Ctrl+K` | `Ctrl+U` / `Ctrl+K` | `[1]+U` / `[1]+K` |
| Yank killed text | `Ctrl+Y` | `Ctrl+Y` | `[1]+Y` |
| Cancel current input | `Ctrl+G` | `Ctrl+G` | `[1]+G` |
| Transpose characters | `Ctrl+T` | `Ctrl+T` | `[1]+T` |
| Insert next key literally | `Ctrl+V` | `Ctrl+V` | `[1]+V` |
| Delete previous character | `Ctrl+H` | `Ctrl+H` | `[1]+H` |
| Pause / resume terminal output | `Ctrl+S` / `Ctrl+Q` | `Ctrl+S` / `Ctrl+Q` | `[1]+S` / `[1]+Q` |
| Delete word back | `Ctrl+W` | `Ctrl+W` | `[1]+W` |
| Delete word back | `Ctrl+Backspace` | `Ctrl+W` | `[1]+Backspace` (`[1]+⌫` on a Magic Keyboard) |
| Delete word forward | `Ctrl+Delete` | `Meta+D` | `[1]+Delete` or `[1]+Fn+Backspace` (`[1]+Fn+⌫`) |
| Delete one character forward | `Delete` | `Forward Delete` | `Fn+Backspace` (`Fn+⌫`) |
| Reverse history search | `Ctrl+R` | `Ctrl+R` | `[1]+R` |
| Previous / next history entry | `Ctrl+P` / `Ctrl+N` | `Ctrl+P` / `Ctrl+N` | `[1]+P` / `[1]+N` |
| Execute history entry and load next | `Ctrl+O` | `Ctrl+O` | `[1]+O` |
| History prefix search | *(no default)* | *(no default)* | `[1]+↑/↓` |
| Move one character left / right | `Ctrl+B` / `Ctrl+F` | `Ctrl+B` / `Ctrl+F` | `[1]+B` / `[1]+F` |
| Move by word | `Ctrl+←/→` | xterm modified arrows on U.S. layouts | `[1]+←/→` |
| Move backward / forward by word | `Alt+B` / `Alt+F` | `ESC b` / `ESC f` | Either Command + B/F |
| Start / end of command line | `Home` / `End` | `Ctrl+A` / `Ctrl+E` | `Fn+←/→` |
| Scroll to top / bottom | `Shift+Home` / `Shift+End` | `Cmd+Home` / `Cmd+End` | `Shift+Fn+←/→` |
| Copy | `Ctrl+Shift+C` | `Cmd+C` | `[1]+Shift+C` |
| Paste | `Ctrl+Shift+V` | `Cmd+V` | `[1]+Shift+V` |
| New tab | `Ctrl+Shift+T` | `Cmd+T` | `[1]+Shift+T` |
| Quit terminal application | `Ctrl+Shift+Q` | `Cmd+Q` | `[1]+Shift+Q` |
| Close current tab or window | `Ctrl+Shift+W` | `Cmd+W` | `[1]+Shift+W` |
| Search terminal | `Ctrl+Shift+F` | `Cmd+F` | `[1]+Shift+F` |
| Increase / decrease font | `Ctrl+Shift+=` / `Ctrl+Shift+-` | `Cmd+=` / `Cmd+-` | `[1]+Shift+=` / `[1]+Shift+-` or keypad plus/minus |
| Previous / next tab | `Ctrl+PgUp` / `Ctrl+PgDn` | `Cmd+Shift+[` / `Cmd+Shift+]` | `[1]+Fn+↑/↓` or dedicated page keys |
| Next / previous tab | `Ctrl+Tab` / `Ctrl+Shift+Tab` | `Cmd+Shift+]` / `Cmd+Shift+[` | `[1]+Tab` / `[1]+Shift+Tab` |
| Jump to tab N | `Alt+1`..`9` | `Cmd+1`..`9` | `[3]+1`..`9` or `[4]+1`..`9` |

Tab, font and search actions depend on the terminal’s own bindings. Some
apps assign Command+digits to windows. Closing the last tab can close
the session. Use a disposable shell for testing.

With U.S., ABC or U.S. International PC input, Karabiner sends the xterm
Control+arrow sequences directly in Apple Terminal, iTerm2, Ghostty, WezTerm,
Alacritty, Kitty, Hyper and Rio. Tap once per movement. Holding a key does not
repeat the final letter. Other layouts use native Control+arrow events to
avoid typing the wrong punctuation. The terminal determines the resulting
bytes in that case. VS Code and VSCodium send the same sequences using
their integrated terminal bindings.

On those three U.S. layouts, Alt+B and Alt+F send Escape followed by
B or F in standalone terminals. Other layouts keep native Option+B/F.
The integrated terminal bindings send the same bytes directly. The managed
Bash and zsh snippets use Readline word boundaries for these shortcuts
and Ctrl+Left/Right. Ctrl+U removes text before the cursor and Ctrl+K
removes text after it. Restart the shell after updating the snippets.

Ghostty 1.4 reports Ctrl+I and Ctrl+M as extended CSI-u sequences.
The Ghostty rules use Tab and Return for the traditional bytes 09 and 0d.
WezTerm uses Ctrl+Shift+6 for tab six, so the profile sends Control+6
there for byte 1e. Programs that distinguish those key pairs can observe
this tradeoff. The guided test checks traditional terminal bytes.

Forward Delete uses a separate layout check. On U.S. and ABC, Fn+Backspace
sends `ESC [ 3 ~` directly. U.S. International PC treats Shift+Backtick as
a dead key, so that layout and other input sources receive native Forward
Delete. The terminal determines the resulting bytes.

| Physical shortcut | Bytes in xterm notation | Prompt action |
|---|---|---|
| `[1]+Up/Down` | `ESC [ 1 ; 5 A` / `ESC [ 1 ; 5 B` | Previous / next history match for the prefix |
| `[1]+Right/Left` | `ESC [ 1 ; 5 C` / `ESC [ 1 ; 5 D` | End of next word / start of previous word |
| `[1]+Backspace` | `^W` | Delete back to whitespace |
| `[1]+Delete` | `ESC d` | Delete through the next word |
| `Delete` | `ESC [ 3 ~` | Delete one character forward |
| `Home/End` | `^A` / `^E` | Start / end of line |
| `[1]+L/R` | `^L` / `^R` | Clear display / search history |

### VS Code and VSCodium

| Action | Linux | Printed Mac keys |
|---|---|---|
| Switch adjacent editor tabs | `Ctrl+PageUp/Down` | Left Control + Globe + Up/Down |
| Switch recent editor tabs | `Ctrl+Tab` / `Ctrl+Shift+Tab` | Left Control + Tab, add Shift for reverse |
| Focus the first editor group | `Ctrl+1` | Left Control + 1 |
| Show Explorer | `Ctrl+Shift+E` | Left Control + Shift + E |
| Open selected file in Explorer | `Enter` | Return |
| Rename in Explorer | `F2` | F2 (add Globe if needed) |
| Search workspace or find in the active terminal | `Ctrl+Shift+F` | Left Control + Shift + F |
| Toggle the integrated terminal | `Ctrl+Backtick` | Left Control + Backtick |
| Create a new integrated terminal | `Ctrl+Shift+Backtick` | Left Control + Shift + Backtick |
| Cycle editor windows | `Alt+Backtick` | Either Command + Backtick |

In the Explorer file tree, F2 starts renaming a writable item. Type a
name and press Return to confirm or Escape to cancel. The tree bindings
leave text inputs alone, so Return still confirms a rename and F2 in a
source file still renames a symbol.

In the editor, workspace Search, Find and Settings search, use **printed
Control+Left/Right** to move by word and add Shift to select. Control+Backspace
and Control+Delete remove a word. This requires Karabiner to report
`AXTextArea` for the focused input. Both profiles send native Option shortcuts
there so editing a query leaves the file alone.

If focus information is missing, the editor keybindings still handle word
editing in source files. In a search box, use printed Command+Left/Right
instead. The integrated terminal reports `AXTextField` in the VM and keeps
its terminal bindings. Ctrl+1 returns to the first editor group from Search
or the terminal.

Ctrl+Shift+V pastes plain text in writable editors. Markdown keeps its
preview shortcut. In an integrated terminal, Ctrl+Shift+C copies selected
text, Ctrl+Shift+V pastes and Ctrl+C interrupts the running program.

In an editable buffer, Ctrl+H opens Replace, Ctrl+Y redoes and Ctrl+Space
requests suggestions. In the integrated terminal these keys send Ctrl+H,
Ctrl+Y and NUL. Ctrl+J passes through as native Control+J for a line feed
in the terminal and toggles the panel elsewhere. Ctrl+Shift+F finds terminal text, Ctrl+Shift+T creates a
terminal and **Ctrl+Shift+W kills the active terminal**. Ctrl+PageUp/Down
focuses the previous/next terminal group. In the text editor, those
same keys switch adjacent editor tabs. Ctrl+Tab uses recency order and
completes when you release Control. Ctrl+Space relies on both the
Karabiner rule and the editor block. Use Super+Space for Spotlight.

The usual editor defaults cover Ctrl+P, Ctrl+Shift+P, Ctrl+Shift+F/H,
Ctrl+D, Ctrl+Shift+K, Ctrl+/, Alt+Up/Down and Alt+Shift+Up/Down.
Ctrl+click produces Command+click. Its action depends on the editor's
multi-cursor setting. F2, F5 and F12 stay available for rename, debugging
and navigation. Language support and custom keymaps can change these actions.

On a U.S. keyboard, Backtick is the key above Tab. Karabiner sends
Control+Backtick and Control+Shift+Backtick to these editors. If you have
custom shortcuts, check the editor’s **Toggle Terminal** and **Create New
Terminal** commands. These two shortcuts use the editor defaults.

To check focus, open a text file and press Left Control+Left to move a
word. Press Left Control+Backtick to open the terminal. At a shell prompt,
Left Control+Left now sends the terminal word-movement sequence. Toggle
the terminal again to return to the editor.

### Sublime Text and JetBrains IDEs

These shortcuts use the editors’ bundled macOS keymaps. Press the printed
Left Control key for Ctrl.

| Editor | Linux shortcut | Action | Sent to macOS |
|---|---|---|---|
| Sublime Text | `Ctrl+G` | Go to Line | `Control+G` |
| Sublime Text | `Ctrl+H` | Replace | `Command+Option+F` |
| Sublime Text | `Ctrl+Shift+K` | Delete Line | `Control+Shift+K` |
| Sublime Text | `Ctrl+Shift+D` | Duplicate Line | `Command+Shift+D` |
| Sublime Text | `Ctrl+Shift+/` | Toggle Block Comment | `Command+Option+/` |
| IntelliJ IDEA | `Ctrl+G` | Go to Line | `Command+L` |
| IntelliJ IDEA | `Ctrl+N` | Go to Class | `Command+O` |
| IntelliJ IDEA | `Ctrl+Shift+N` | Go to File | `Command+Shift+O` |

Karabiner applies these rules throughout the matching app, including
dialogs and embedded terminals. In IDEA, Ctrl+N now opens class search
instead of sending Command+N. The same three shortcuts target
PyCharm, WebStorm, PhpStorm and GoLand with the macOS keymap.
IDEA is the only one tested in a live window. Custom keymaps may differ. Ctrl+Y
keeps sending Command+Y because mapping it to Command+Backspace for
Delete Line could delete a selected file in the project tree.

### Finder

| Action | Linux | Printed Mac keys |
|---|---|---|
| Back / forward | `Alt+Left/Right` | Either Command + Left/Right |
| Parent folder | `Alt+Up` | Either Command + Up |
| Home folder | `Alt+Home` | Either Command + Home or Command + Globe + Left |
| Go to Folder (enter a path) | `Ctrl+L` | Left Control + L |
| Get Info | `Alt+Enter` | Either Command + Return or keypad Enter |
| New folder | `Ctrl+Shift+N` | Left Control + Shift + N |
| Show or hide hidden files | `Ctrl+H` | Left Control + H |
| Rename | `F2` | Globe + F2, or F2 in standard mode |
| Open selected item | Enter | Return or keypad Enter |
| Move to Trash | Delete | Forward Delete or Globe + Backspace |
| Request permanent deletion | Shift+Delete | Shift + Forward Delete or Shift + Globe + Backspace |
| Move a copied item here | Ctrl+C then Ctrl+Shift+V | Left Control + C then Left Control + Shift + V |
| Copy, paste a copy, select all, Quick Look | Ctrl+C, Ctrl+V, Ctrl+A, Space | Left Control + C/V/A or Space |

In column view, selecting a folder already shows its contents. Enter
leaves the folder selected. Press Right to select the first item inside.

The open, rename, delete and move shortcuts require a Finder file view. Karabiner
must report [the focused role](https://karabiner-elements.pqrs.org/docs/json/complex-modifications-manipulator-definition/conditions/variable/)
as `AXList` or `AXOutline`. Without it the keys keep their native behavior.
Holding F2 sends Return only once in a file view. In a dialog, F2 keeps
its native behavior. Return still confirms a rename or a path.
Shift+Delete requests Finder’s Delete Immediately dialog. **Confirming bypasses the Trash.** Never use
real files to test it. Move uses Finder’s explicit Move Item Here command.
Ctrl+Shift+T has no dedicated Finder reopen action here.

#### Optional Finder Cut app

For **Ctrl+X then Ctrl+V** on files, build the free companion on your Mac
with the Swift compiler from Apple's Command Line Tools. The normal
Karabiner installer leaves this app alone.

```sh
./scripts/install-finder-cut
open "$HOME/Applications/Linux Keyboard Finder Cut.app"
```

Allow **Linux Keyboard Finder Cut** under System Settings → Privacy &
Security → Accessibility, then reopen it. The scissors menu shows its
status and lets you quit. To start it automatically, add it to Login Items.
Avoid running another Finder cut utility at the same time.

The helper receives keyboard events directed to Finder only. It sees
macOS Command+X and Command+V after Karabiner translates the physical
keys. It also works with native Command shortcuts outside these profiles.
It leaves text editing alone and uses Finder's own Copy and Move Item Here
actions. It keeps selected file paths in memory and checks the clipboard
version and file URLs before moving anything. It does not write a file list
to disk. Copying replaces your clipboard, which a VM may share with its host.

Try a disposable file first. Cut it, open a different folder and paste.
The source stays in place until the move. Escape in Finder cancels the
move. Copying again, changing the clipboard or waiting five minutes also
cancels it. A later paste uses Finder's normal behavior. If Finder cannot
report the selection promptly or a clipboard manager rewrites it, use
Ctrl+C followed by Ctrl+Shift+V. Check the destination before removing
any original.

To uninstall, quit from the scissors menu, remove the app from Login
Items and Accessibility if present, and move it to Trash. Do the same
before rebuilding. The installer refuses to overwrite an existing app.
A rebuild may require granting access again. For a stable signature you
can set `FINDER_CUT_IDENTITY` to an existing code-signing identity.

### Browser navigation and tabs

Google Chrome Stable, Beta, Dev, Canary and Chromium share the same shortcut
rules. The setup verifier lists each app it finds in `/Applications` or
`~/Applications`. When a channel replaces the standard Google Chrome app,
it may appear under the standard name and bundle ID.

| Action | Linux | Printed Mac keys |
|---|---|---|
| Previous tab | `Ctrl+PageUp` | Left Control + Page Up or Left Control + Globe + Up |
| Next tab | `Ctrl+PageDown` | Left Control + Page Down or Left Control + Globe + Down |
| New tab / close tab | Ctrl+T / Ctrl+W | Left Control + T/W |
| Reload / find | Ctrl+R / Ctrl+F | Left Control + R/F |
| Paste without formatting | Ctrl+Shift+V | Left Control + Shift + V |
| Reopen a closed tab | `Ctrl+Shift+T` | Left Control + Shift + T |
| Back / forward | Alt+Left/Right | Either Command + Left/Right |
| Home page | Alt+Home | Either Command + Home or Globe + Left with Command |
| Address bar | F6 or Ctrl+L | Globe + F6 in media mode, F6 in standard mode or Left Control + L |
| History / downloads / source | Ctrl+H/J/U | Left Control + H/J/U |
| Select tab, zoom in/out/reset | Ctrl+1–9, Ctrl+=/−/0 | Left Control + digit, equals or minus |
| Move tab in Chromium or Firefox | Ctrl+Shift+PageUp/PageDown | Left Control + Shift + page key or Globe + Up/Down |
| Reload from origin | Ctrl+Shift+R | Left Control + Shift + R |
| Browsing data dialog in Chromium or Firefox | Ctrl+Shift+Delete | Left Control + Shift + Forward Delete or Globe + Backspace with both modifiers |

In Firefox, Ctrl+H toggles the searchable History sidebar. Safari can
disable Show Downloads until you start a download. The browsing data
shortcut opens the dialog and leaves the decision to you. Press Escape
to dismiss it.
Bookmark bar visibility uses the browser's own Command+Shift+B action
where supported. Safari source viewing can require developer features,
and digit shortcuts depend on tab settings. See the [Chrome](https://support.google.com/chrome/answer/157179?hl=en),
[Firefox](https://support.mozilla.org/en-US/kb/keyboard-shortcuts-perform-firefox-tasks-quickly)
and [Safari](https://support.apple.com/guide/safari/keyboard-and-other-shortcuts-cpsh003/mac) shortcut lists.

The page shortcuts send Control+Page Up/Down in Firefox and Nightly so
Ctrl+Tab can keep its own ordering. Chrome, Brave and Safari receive
Command+Shift+[ or Command+Shift+]. The modifier rotation already produces
Command+Shift+T in browsers and Command+Shift+N in Finder. In standalone
terminal apps, Left Control+Shift+T continues to open a new tab.

### Browser developer tools

| Action | Chrome and Brave | Firefox and Nightly |
|---|---|---|
| Toggle developer tools | `Ctrl+Shift+I` or `F12` | `Ctrl+Shift+I` or `F12` |
| Inspect an element | `Ctrl+Shift+C` | `Ctrl+Shift+C` |
| Open the page console | `Ctrl+Shift+J` | `Ctrl+Shift+K` |

Use the printed Left Control key for Ctrl. On an Apple keyboard, press
Globe+F12 in media mode or F12 in standard mode.
These rules leave Safari unchanged. See the [Chrome shortcuts](https://developer.chrome.com/docs/devtools/shortcuts)
and [Firefox shortcuts](https://source.firefox.dev/docs/devtools-user/keyboard_shortcuts/index.html)
for the native key combinations.

### Windows and desktop

Karabiner rules, except the last three, which are macOS Keyboard Shortcuts you
rebind by hand.

| Action | Linux | macOS | Here |
|---|---|---|---|
| App switcher | `Alt+Tab` | `Cmd+Tab` | `[3]+Tab` or `[4]+Tab` |
| Cycle windows of current app | `Alt+Backtick` | `Cmd+Backtick` | `[3]+Backtick` or `[4]+Backtick` |
| Close browser or editor window | `Alt+F4` | `Cmd+Shift+W` in browsers, dedicated binding in VS Code and VSCodium | `[3]+F4` or `[4]+F4` |
| Show desktop | `Super+D` | `F11` | `[2]+D` or `[5]+D` |
| Spotlight search | `Super+Space` | `Cmd+Space` | `[2]+Space` or `[5]+Space` |
| Activity Monitor | `Ctrl+Shift+Esc` | Open Activity Monitor | `[1]+Shift+Esc` |
| Open home folder in Finder | `Super+E` | `Cmd+Shift+H` in Finder | `[2]+E` or `[5]+E` |
| Tile left / right | `Super+Left/Right` | Rebind Halves below | `[2]` or `[5]` + Left/Right |
| Fill desktop | `Super+Up` | `Fn+Control+F` | `[2]` or `[5]` + Up |
| Restore previous size | `Super+Down` | `Fn+Control+R` | `[2]` or `[5]` + Down |
| Lock screen | `Super+L` | `Ctrl+Cmd+Q` | `[2]+L` or `[5]+L` |
| Open configured terminal | `Ctrl+Alt+T` | *(no default)* | `[1]+[3]+T` or `[1]+[4]+T` |
| Minimize | Super+M | Cmd+M | Either Option + M |
| Fill / toggle full screen | Alt+F10 / Alt+F11 | Fn+Control+F / Control+Cmd+F | Either Command + F10/F11, add Globe in media mode |
| Force Quit dialog | Ctrl+Alt+Delete | Cmd+Option+Esc | Left Control + either Command + Forward Delete (Globe + Backspace on compact keyboards) |
| Full screen / region capture | PrtSc / Shift+PrtSc | Cmd+Shift+3 / 4 | Print Screen or Shift+Print Screen, or `[1]+Shift+3/4` |
| Copy capture to clipboard | Ctrl+PrtSc / Ctrl+Shift+PrtSc | Control+Cmd+Shift+3 / 4 | Left Control + Print Screen, add Shift for region |
| Switch workspace | `Ctrl+Alt+←/→` | `Cmd+Option+←/→` after setup | `[1]+[3]+←/→` or `[1]+[4]+←/→` |
| Overview | `Ctrl+Alt+↑` | `Cmd+Option+↑` after setup | `[1]+[3]+↑` or `[1]+[4]+↑` |
| All windows of current app | `Ctrl+Alt+↓` | `Cmd+Option+↓` after setup | `[1]+[3]+↓` or `[1]+[4]+↓` |

Either printed Option key acts as Super. In a supported terminal use
Left Control+D for EOF. Option+D now shows the desktop. Spotlight remains
available through Left Control+Space outside VS Code and VSCodium. If you use `Linux (except UTM)`,
these new system shortcuts pass through while UTM is frontmost.

On an Apple keyboard, either printed Option key plus E opens your home
folder in Finder. Finder may reuse a window. This takes over the Control+E
shortcut produced by those keys. At a terminal prompt, use `[1]+E` to move
to the end of the line. In `Linux (except UTM)`, UTM receives the original
keys instead.

### Function keys

The profiles follow **System Settings → Keyboard → Keyboard Shortcuts →
Function Keys → Use F1, F2, etc. keys as standard function keys**. With
that setting off, use the Globe (Fn) combinations below. With it on,
omit Globe for these shortcuts and hold Globe for media controls. Run
`./verify-macos-setup.sh` to see which mode Karabiner reports.

[Automatic mode detection](https://karabiner-elements.pqrs.org/docs/help/how-to/function-keys/)
requires Karabiner-Elements 15.2.3 or later. If the setting is unavailable,
the rules assume media mode. Super+D sends Fn+F11 in media mode and F11
in standard mode. For Alt+F4 use either printed Command key plus F4.
Command+Globe+F4 also works in media mode.

**Alt+F4 closes the whole window**, including its tabs, in supported
browsers, VS Code and VSCodium. Ctrl+W still closes a single browser
or editor tab. Brave can ask before closing a window containing multiple
tabs. The shortcut leaves that confirmation up to you. The editors need
the updated keybindings installed.
They route Cmd+Control+Shift+W to Close Window, including during terminal
focus. Ctrl+Shift+W still kills just the active integrated terminal.
Other apps retain Cmd+W, which may close a tab or a document.

| Action | Linux | macOS | Media mode |
|---|---|---|---|
| Help | `F1` | `Cmd+Shift+/` | `Fn+F1` |
| Rename selected item in Finder | `F2` | `Return` | `Fn+F2` (Globe+F2) |
| Find next | `F3` | `Cmd+G` | `Fn+F3` |
| Address bar in browsers | F6 | Cmd+L | Fn+F6 |
| Reload page | `F5` | `Cmd+R` | `Fn+F5` |
| Toggle developer tools in Chrome, Brave and Firefox | `F12` | `Cmd+Option+I` | `Fn+F12` |

## Installation and configuration

### Upgrade an existing installation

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

### Undo the last change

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

### Remove the layout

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

### Keep personal shortcuts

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

### Shell bindings

Shell bindings are optional. The following command creates standalone files
under `~/.config/linux-keyboard-for-macos/` and prints any missing setup lines.
In an interactive terminal, it asks separately before adding a missing line
to each selected shell's startup file. Answer `y` or `yes` to append the
line at the end or create the file. Existing files are backed up alongside
the original. Press Enter to skip. If input or output is redirected, the
installer only prints the instructions. Check and uninstall never edit your
startup files.
Choose `bash`, `zsh` or `both` (the default). This also works on remote Linux
accounts with Bash and Python 3.9+.

```sh
./install-karabiner-config.sh --install-shell-bindings both
```

If adding lines manually, place them after any shell framework. Place personal
bindings that should take precedence **after** the project line.

Install and check warn about possible conflicts in the selected shell's files.
The zsh scan reads `.zshrc` under `$ZDOTDIR` or your home directory. The Bash
scan reads `.bashrc`, `.bash_profile`, `.bash_login`, `.profile`, `.inputrc` and
any exported `$INPUTRC` file. Warnings show file paths, line numbers and
matching terms such as `bindkey`, `bind`, `WORDCHARS` or `^W`. Review the
matches before removing anything. Some may be unrelated or in an inactive
login file. A `zstyle` command alone no longer triggers a warning. The scan
still flags ZLE and word-boundary settings. It does not execute startup code
or follow plugin imports.

For `~/.bashrc` use

```bash
[ -r "$HOME/.config/linux-keyboard-for-macos/bashrc.bash" ] && . "$HOME/.config/linux-keyboard-for-macos/bashrc.bash"
```

For `~/.zshrc` (or `$ZDOTDIR/.zshrc` when exported) use

```zsh
[ -r "$HOME/.config/linux-keyboard-for-macos/zshrc.zsh" ] && . "$HOME/.config/linux-keyboard-for-macos/zshrc.zsh"
```

Bash login shells may also need to load `~/.bashrc`. The installer checks the
first existing login file in Bash's search order (`.bash_profile`, `.bash_login`,
`.profile`). If none exists and `.bashrc` loads the project bindings, the
installer asks separately before creating `~/.bash_profile` to load
`.bashrc` in interactive Bash login shells. Press Enter to decline. If a
login file exists, the installer only suggests a line to add manually when
needed. The installer recognizes common literal `source` and `.` commands.
Indirect or conditional loading can make detection inaccurate.

If upgrading from inline bindings, review and remove the old block marked
`# >>> linux-keyboard-for-macos >>>` through `# <<< linux-keyboard-for-macos <<<`
in each affected file yourself. Keep any personal changes you want.

Open a new shell and check the installation with

```sh
./install-karabiner-config.sh --check-shell-bindings
```

This checks installed file contents and looks for source lines without running
startup files. Later commands can override the bindings. For other Readline
applications, the Bash installation also provides `inputrc`. You can add
`$include /absolute/path/to/.config/linux-keyboard-for-macos/inputrc` to
`~/.inputrc` using your actual home path.

Rerun the install command to update the files. The manager records checksums
in `shell-bindings.json` and refuses to replace edited or unowned files.
To remove the managed files, run the following command and manually remove
the corresponding source or include lines.

```sh
./install-karabiner-config.sh --uninstall-shell-bindings
```

SSH sends the bytes to the remote shell. Install the matching snippet there
if you want the same prompt behavior. Full-screen programs and multiplexers
can interpret the keys independently.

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

Use the table below for any settings you prefer to change manually.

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

The default `Halves` rows display as `⌃🌐←` and look like they need the Globe key. They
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

## Verification and tests

### Explain a shortcut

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

### Short physical check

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

### Guided terminal check

With a Linux profile active, run this inside the terminal you want to test.

```sh
./scripts/check-terminal --report ~/terminal-check.tsv
```

Press the printed keys shown. The first Control+C must pass before continuing.
Escape exits, and Space skips a shortcut or records a mismatch. The report
contains the expected and received bytes for each completed check. Omit
`--report` for screen output only. Use a fresh local terminal and avoid
pasting text during the test.

The 38 checks cover Control+A through Z, selection, deletion, line navigation
and arrow sequences, plus Alt+B and Alt+F. The checker temporarily reads raw bytes, so it tests
terminal output independently of shell bindings. Tab switching and the
effect of those bytes in a particular program need separate checks.

To test copying and pasting, run this separately in a fresh terminal.

```sh
./scripts/check-terminal --clipboard --report ~/clipboard-check.tsv
```

Double-click the generated word, press physical Left Control+Shift+C, then
Left Control+Shift+V. This replaces the clipboard, including a shared VM
clipboard. The checker compares the pasted word with the generated token
and records only the outcome. Escape cancels the check.

### Optional terminal Home and End

For Vim, less and other full-screen programs, set `"terminal_home_end": true`
in [local settings](#local-settings-and-additional-vm-clients), rerun
`./install-karabiner-config.sh Linux` and open a fresh shell. Install the
[shell bindings](#shell-bindings) on each machine where you want prompt
support. They accept xterm sequences and the forms tmux can send instead.

Home and End (also Globe+Left/Right) now send `ESC O H` and `ESC O F` in
Apple Terminal and the apps selected in `linux_terminal_apps` on U.S. and
ABC layouts. VS Code and VSCodium send those bytes directly when the
integrated terminal has focus. This option is independent of the GNU nano
settings. Ctrl+A and Ctrl+E keep working. To revert, set the option to
`false` and reinstall.

```sh
./scripts/check-terminal --home-end
./scripts/check-terminal-sessions --home-end
./scripts/check-terminal-sessions --home-end --tmux
./scripts/check-terminal-sessions --home-end --ssh user@host --tmux
./scripts/check-terminal-sessions --nano-full --home-end
```

The first command checks the two physical shortcuts. The default 38-key
check expects the original Ctrl+A/E bytes. The session checks inject bytes
directly into Bash, zsh, Vim Insert mode and less, or into GNU nano with
`--nano-full`. In less, End shows the last row and Home returns to the first.

### SSH, tmux, Vim and nano checks

Run any of these from the repository. Replace `user@host` with an SSH
destination that already accepts non-interactive logins.

```sh
./scripts/check-terminal-sessions
./scripts/check-terminal-sessions --tmux
./scripts/check-terminal-sessions --nano
./scripts/check-terminal-sessions --nano-only
./scripts/check-terminal-sessions --ssh user@host
./scripts/check-terminal-sessions --ssh user@host --tmux
```

For GNU nano, run the full 23-shortcut check in both Bash and zsh.
Supply `--nano-path` if the target's default editor is Pico. For example,

```sh
./scripts/check-terminal-sessions --nano-full
./scripts/check-terminal-sessions --nano-full --tmux
./scripts/check-terminal-sessions --nano-full --ssh user@host --tmux
./scripts/check-terminal-sessions --nano-full --nano-path /opt/homebrew/bin/nano
```

The check compares saved edits after word movement and deletion, mark,
cut, uncut, Home, End, Delete, search, help, cancel, Ctrl+A/E/D/R,
Ctrl+Home/End, page down/up (Ctrl+V/Y), write and exit. It then verifies
that Ctrl+C interrupts a foreground process and the shell accepts word
deletion and line navigation again. It loads the optional shell bindings
in a scratch session regardless of your installed settings. Ctrl+U tests
nano's own cut buffer. Use `./scripts/check-terminal --clipboard` separately
for system copy and paste.

Use `--nano-only` for an unattended check of the target's `nano` command,
including Apple's Pico. It opens a scratch document in a temporary home,
replays terminal bytes, saves with Ctrl+O and Enter, exits with Ctrl+X and
compares the saved lines. It checks word movement, Delete, Home/End, mark,
cut and paste. The two NOTE lines describe expected limitations. The project's
Ctrl+Backspace sequence opens search and Ctrl+Globe+Backspace leaves the word
intact. These results count as expected behavior for the test. Unexpected
edits fail the check. Test Ctrl+Globe+Left/Right on the physical keyboard.

The checker needs Python 3 on the client. The default suite uses Bash, zsh
and Vim on the target. Add `--nano` to include the editor test. With
`--tmux`, it starts a private server on the target using a temporary socket
and an empty configuration. Supply `--tmux /path/to/tmux` if the executable
is outside the target’s PATH.

The checker sends the expected terminal bytes through a pseudo-terminal.
It sources the repository’s shell snippets in temporary sessions, then
compares the resulting history searches, word edits and line navigation
against expected text. It also checks the saved file after Ctrl+Left,
Ctrl+Right, Ctrl+Backspace and Delete in Vim Insert mode. No dotfiles
are installed. Use the guided check above to test physical keys.

Vim handles keys independently of the shell. For example, Ctrl+Right
moves to the start of the next word in the Vim test and to the end of
the current word in the shell test. The shell mappings for Home, End
and Ctrl+Delete send Ctrl+A, Ctrl+E and Escape followed by d. In Vim,
use Normal mode `0`, `$` and `dw` for line start, line end and word deletion.

#### Optional GNU nano shortcuts in Apple Terminal

Keep this setting off for macOS Pico. On some Macs `/usr/bin/nano` points
to Pico. Pico can insert literal characters such as `5~` for the sequences
below. When the installer detects Apple's Pico on your PATH, it recommends
[GNU nano from Homebrew](https://formulae.brew.sh/formula/nano). Run
`brew install nano` if needed. The installer leaves packages, PATH and
Apple's system editor untouched. Open a new terminal, check `type -a nano`
and make sure GNU nano is first on PATH. Then run `./scripts/check-terminal-sessions --linux-keys`. It saves and
checks a scratch document using all four sequences.

On macOS, the regular installer and `--install-shell-bindings` run this check
automatically when the options are missing and `nano` resolves to an editor
other than Apple's Pico. If the check passes, the installer asks separately
about Apple Terminal and VS Code/VSCodium. Answer `y` to save a setting and
refresh previously managed shell files. Press Enter to leave it unset.
Existing choices, including explicit `false` values, are preserved. The
installer backs up existing options before writing. With redirected input
or output, or a symlinked options file, it only prints suggestions. A
shell-only install still needs the regular installer to apply the profile
and editor bindings.

To configure Apple Terminal manually, add `"linux_terminal_keys": true` to the existing JSON object in
`~/.config/linux-keyboard-for-macos/options.json`. If it doesn't exist, use
`{"linux_terminal_keys": true}`. Run the following in a terminal on the Mac
and open a fresh Apple Terminal window afterward.

```sh
./install-karabiner-config.sh --install-shell-bindings both
./install-karabiner-config.sh Linux
```

| Physical shortcut | Terminal bytes | GNU nano | Bash and zsh prompt |
|---|---|---|---|
| Ctrl+Backspace | ESC DEL | Cut previous word | Delete previous word |
| Ctrl+Globe+Backspace | ESC [ 3 ; 5 ~ | Cut next word | Delete next word |
| Ctrl+Globe+Left | ESC [ 1 ; 5 H | File start | Line start |
| Ctrl+Globe+Right | ESC [ 1 ; 5 F | File end | Line end |

Run `./scripts/check-terminal --linux-keys` for the four physical keys.
The default 38-key check expects the original deletion sequences.
Ctrl+W still sends the search shortcut in nano.

The option applies to **every tab in Apple Terminal** on U.S. and ABC layouts.
Karabiner sees the terminal application. The foreground program interprets
the bytes, so switching tabs needs no shared editor flag. SSH, tmux and other
programs in those tabs receive the new sequences too. Prompt bindings rely
on `TERM_PROGRAM=Apple_Terminal`. This option leaves VS Code, VSCodium and
other terminal apps alone. Remove the setting and repeat both install steps
to restore the defaults.

In stock Pico, use Ctrl+W followed by Ctrl+Y for file start or Ctrl+V for
file end. To cut a word, start with no active mark, press Ctrl+Shift+6,
move by word, **check the selection**, then press Ctrl+K. An existing mark
can turn that sequence into a whole-line cut.

#### GNU nano in VS Code and VSCodium

Set `"linux_editor_terminal_keys": true` in the same options file to enable
the four sequences in both integrated terminals. This option is independent
of `linux_terminal_keys`. To enable both, merge these fields into your existing
`~/.config/linux-keyboard-for-macos/options.json`.

```json
{
  "linux_terminal_keys": true,
  "linux_editor_terminal_keys": true
}
```

Run the two installation commands above. Open a new integrated terminal
and run `./scripts/check-terminal-sessions --linux-keys` to check GNU nano,
then `./scripts/check-terminal --linux-keys` to verify the physical keys.
VS Code and VSCodium send the sequences directly when the terminal has focus.
The editor text area keeps its normal bindings. Bash and zsh select their
matching bindings using `TERM_PROGRAM=vscode`. Check the editor in remote
sessions too. Every program in the integrated terminal receives these keys,
including SSH clients. Leave this option off for Pico.

#### Other terminals, SSH and tmux

To enable the same four shortcuts in additional terminal apps on U.S.
and ABC layouts, merge the relevant names into your options file. For example,

```json
{
  "linux_terminal_apps": ["iterm2", "ghostty", "wezterm", "kitty", "rio"],
  "linux_remote_keys": true
}
```

Keep only the apps you want. Run both installation commands above and
open fresh sessions. This list works independently of the Apple Terminal
and editor settings. Run `./scripts/check-terminal --linux-keys` in each
app to check the actual bytes. Custom terminal shortcuts may intercept them.

SSH clients and tmux receive the bytes sent by the local terminal.
The optional `linux_remote_keys` setting adds prompt bindings when
`SSH_TTY` or `TMUX` is set, even if the original terminal is unknown.
This affects **all** such interactive sessions on that machine. For a remote
prompt, set it on the remote machine and run
`./install-karabiner-config.sh --install-shell-bindings both` there.
No remote changes are made by the local installer. GNU nano handles its
own input independently of Bash and zsh.

### Repository checks

Run the dependency-free repository checks after changing code or mappings:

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

### Compatibility report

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

### Karabiner engine checks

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
the separate checks described in [ROADMAP.md](ROADMAP.md).

### Optional Desktop Check on macOS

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

### Installed configuration

To inspect the currently installed macOS configuration:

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

## Limitations

* No dedicated `Home`, `End`, `Insert` or `PrtSc` keys on compact Apple
  keyboards. Use Fn+arrows for navigation and the number shortcuts for
  screenshots. In terminal apps, `Fn+←/→` maps to
  `Ctrl+A/E` so it works at Bash and Zsh prompts without dotfile changes. That
  mapping can behave differently in Vim, less or tmux. Try the
  [optional terminal setting](#optional-terminal-home-and-end) for these programs.
* Alt+Tab uses the macOS app switcher. Alt+backtick switches windows
  within the current app. A single switcher listing every window across
  apps requires a separate utility such as [AltTab](https://github.com/lwouis/alt-tab-macos).
  Configure it for the Command+Tab output of this profile if you use it.
* For moving a window between Spaces, use [Mission Control](https://support.apple.com/guide/mac-help/work-in-multiple-spaces-mh14112/mac).
  Ctrl+Alt+Shift+arrows have no built-in move-window rule.
* Mouse buttons, middle-click selection paste, Linux primary selection
  and Alt+drag window movement stay native. Emulating primary selection
  would require tracking selections independently of the clipboard.
* External PC keyboards can expose different modifier positions. Check
  EventViewer before relying on the Apple key labels. Caps Lock is allowed
  in generated rules. Test terminal character case on your actual layout.
* macOS shortcut settings are not version-controlled, and one "Restore Defaults"
  click wipes them.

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

## Credit

Started as a fork of
[rux616/karabiner-windows-mode](https://github.com/rux616/karabiner-windows-mode),
which takes the opposite approach: it leaves the modifiers alone and translates
`Ctrl+<key>` to `Cmd+<key>` app by app, in 59 rules. That works well, but it can
only reach apps identifiable by bundle ID, never webviews or native dialogs.
This repo trades those rules for one positional remapping plus a few exceptions.

Public domain, as upstream was. See `LICENSE.txt`.
