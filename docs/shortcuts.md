[Home](../README.md) · [Shortcuts](shortcuts.md) · [Setup](setup.md) · [Terminal](terminal.md) · [Testing](testing.md)

# Keyboard shortcuts

[Editing](#text-navigation) · [Terminal](#terminal) · [VS Code and VSCodium](#vs-code-and-vscodium) · [Other IDEs](#sublime-text-and-jetbrains-ides) · [Finder](#finder) · [Browsers](#browser-navigation-and-tabs) · [Desktop](#windows-and-desktop) · [Function keys](#function-keys)

## Reading the tables

![Apple key positions and their Linux roles](keyboard.svg)

The **Here** column numbers the five physical modifiers from left to right.
For example, `[1]+[3]+T` means Left Control + Left Command + T.
Some tables spell out the printed Apple keys instead.

| Position | Printed key | Produces | Linux role |
|---|---|---|---|
| `[1]` | Left Control | Command | Ctrl |
| `[2]` | Left Option | Control | Super / real Control |
| `[3]` | Left Command | Option | Alt |
| `[4]` | Right Command | Option | Alt |
| `[5]` | Right Option | Control | Super / real Control |

The **Produces** column describes the base remap. Rules can change it depending
on the app, key combination and focused control. The Linux and macOS columns
give common defaults. Desktop environments and individual apps vary.

## How it works

The base Karabiner profile swaps five modifier positions. This makes standard
Mac Command shortcuts available on Left Control. For example, Left Control+S
sends Command+S to save a file. Additional rules account for context.

| Layer | What it handles |
|---|---|
| Karabiner app rules | Terminal control characters, app switching, Finder and browsers |
| [macOS keyboard shortcuts](setup.md#manual-macos-settings) | Spaces, Mission Control and window tiling |
| AppKit text bindings | Line navigation, selection and word deletion in native editors |
| [Optional shell bindings](terminal.md#shell-bindings) | History search and word movement in Bash and zsh |
| VS Code and VSCodium | Editor and terminal commands selected by the focused control |

The editor can tell whether a text buffer or an integrated terminal has
focus. Its [keybindings](../config/vscode-keybindings.json) use that distinction
to decide whether Control+C copies a selection or interrupts a program.

## The full mapping

### Clipboard, files, app-level

In apps that use standard Command shortcuts, press Left Control for these actions. See the [terminal](#terminal) and [Finder](#finder) sections for exceptions.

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

On a compact Magic Keyboard, the key printed `delete` (`⌫`) occupies the
PC Backspace position, so `[1]+⌫` deletes the previous word. Hold `Fn` with it
to produce the PC Delete key (`⌦`), so `[1]+Fn+⌫` deletes the next word.

### Terminal

Karabiner handles terminal keystrokes. The optional [shell bindings](terminal.md#shell-bindings)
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

For tiling, workspace switching and Mission Control, review the installer’s
[macOS shortcut changes](setup.md#manual-macos-settings).

| Action | Linux | macOS | Here |
|---|---|---|---|
| App switcher | `Alt+Tab` | `Cmd+Tab` | `[3]+Tab` or `[4]+Tab` |
| Cycle windows of current app | `Alt+Backtick` | `Cmd+Backtick` | `[3]+Backtick` or `[4]+Backtick` |
| Close browser or editor window | `Alt+F4` | `Cmd+Shift+W` in browsers, dedicated binding in VS Code and VSCodium | `[3]+F4` or `[4]+F4` |
| Show desktop | `Super+D` | `F11` | `[2]+D` or `[5]+D` |
| Spotlight search | `Super+Space` | `Cmd+Space` | `[2]+Space` or `[5]+Space` |
| Activity Monitor | `Ctrl+Shift+Esc` | Open Activity Monitor | `[1]+Shift+Esc` |
| Open home folder in Finder | `Super+E` | `Cmd+Shift+H` in Finder | `[2]+E` or `[5]+E` |
| Tile left / right | `Super+Left/Right` | [Configure Halves](setup.md#manual-macos-settings) | `[2]` or `[5]` + Left/Right |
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

## Limitations

* No dedicated `Home`, `End`, `Insert` or `PrtSc` keys on compact Apple
  keyboards. Use Fn+arrows for navigation and the number shortcuts for
  screenshots. In terminal apps, `Fn+←/→` maps to
  `Ctrl+A/E` so it works at Bash and Zsh prompts without dotfile changes. That
  mapping can behave differently in Vim, less or tmux. Try the
  [optional terminal setting](terminal.md#optional-terminal-home-and-end) for these programs.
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
