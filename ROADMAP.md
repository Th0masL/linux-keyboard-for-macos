# Linux keyboard compatibility roadmap

Start with shortcuts used in nearly every application. Keep application-specific
exceptions scoped to the apps that need them. A shortcut can be implemented
and still need a physical test.

## Reading the evidence

- **Mapping** tests check keys, modifiers, application conditions and editor
  focus clauses in the generated configuration.
- **Engine** tests replay physical key events through Karabiner 17.0.0
  with simulated application and input-source changes. The macOS VM passed
  3,589 cases per profile, including terminal sequences, Finder, navigation,
  window shortcuts and UTM passthrough. These checks end at the output queue.
- **Behavior** tests send events to a real text component or bytes to a
  shell and check the resulting selection, text or command line.
  On the VM, Desktop Check sends the expected macOS shortcuts to Finder,
  Chrome, Firefox, VS Code, VSCodium, Sublime Text, IntelliJ IDEA and the window server. It bypasses Karabiner and requires
  Accessibility permission. The optional repository helper covers a smaller
  subset and is type-checked on macOS. CI never posts desktop events.
- **Physical** checks start at the keyboard. For VM tests the host uses
  `Linux (except UTM)` and the guest uses `Linux`. These checks include
  host interception, UTM forwarding and guest remapping.

## Latest validation boundary

The VM passed **3,589 default cases and 165 custom cases per profile** in
the Karabiner engine. Local choices include Super taps, app pins,
display actions and VM exclusions. Rectangle actions are verified as commands only.

### Release candidate 1.0.0-rc.1

The macOS 26.6.2 VM passed 36 setup checks. The unchanged keyboard rules
passed 7,508 engine cases and 1,300 desktop checks in the preceding run.
The installer and diagnostic changes add no new shortcut mappings.

- Isolated VS Code and VSCodium profiles loaded Prettier 12.4.0 and
  EditorConfig 0.18.2 with an unrelated user shortcut. Each editor passed
  45 daily checks and 52 focus checks. Extension host logs confirmed activation.
- In separate runs a later user binding for `cmd+shift+right` ran
  `cursorEndSelect` in both editors. The saved text confirmed selection to
  the end of the line. The diagnostic identified the overriding entry.
- With VSCodeVim 1.33.1 active and `vim.startInInsertMode` enabled, both
  editors passed word movement in Insert mode and a Normal-mode `b`
  followed by `i` and text entry. Other Vim commands and remaps are unverified.
- These extension runs used a temporary variant of the VM desktop helper.
  The repository's default desktop fixtures keep extensions disabled.
- Disposable homes covered clean installation, upgrades, repeat installation,
  uninstall conflicts, recovery and a simulated write failure. The installed
  VM passed the read-only removal check. Recovery leaves system shortcuts
  and startup files separate.

### Additional checks

- The macOS VM passed 12 checks in the native Open and Save panels,
  including filename editing, parent navigation, creation of a temporary
  folder and cancellation. The harness checks the panel directly. Host
  applications can intercept shortcuts before a panel receives them.
- Chrome, Chrome Beta, Brave, Firefox and Safari passed local chat checks
  in both multiline text and rich text fields. Shift+Enter inserted a
  newline. Printed Ctrl+Enter maps to the Command+Enter event exercised
  here. Sending a message depends on the website.
- VS Code and VSCodium each passed three cycles through Search, editor,
  terminal and terminal Find. A fixture verified the terminal received
  Ctrl+C, Ctrl+A and Ctrl+B in order after the focus changes.

- The expanded engine suite includes Brave page versus text focus and
  optional terminal Home/End.
- Portable checks compare the shortcut diagnostic with the expected outputs
  for single shortcuts. The VM opened a background tab, foreground tab and
  new window in Chrome, selected separate rows and a range in Finder, and
  navigated to a JavaScript definition in VS Code and VSCodium. These tests
  send the expected macOS modifiers. Physical clicks remain unverified.
- On the VM, Chrome, Firefox and Safari passed 18 checks each on the local
  formatted text fixture, including selection across bold and plain text.
  Linux Chromium, Firefox and WebKit passed eight checks each. Browser-specific
  web apps remain untested.
- Linux passed 21 shell edits per shell, five Vim edits, less navigation
  and the GNU nano suite with xterm Home/End, directly and over localhost
  SSH, both with and without tmux.
- SSH to the macOS VM also passed the same shell, Vim, less and GNU nano
  checks with and without tmux. With the optional Home/End and GNU nano
  bindings together, VS Code and VSCodium both saved the expected edits in
  GNU nano under Bash and zsh.
- The VM activated all four Mission Control changes and disabled both Input
  Sources shortcuts after a new login. After restoring the backup and signing
  in again, all 34 tracked active entries matched the original snapshot.
  The six saved preferences also matched, including inherited defaults.
  Windows > Halves still reserved all four Control+arrows in that run.
- With `--halves`, all ten changes activated after login. Finder tiled left
  and right. Apple Terminal received all four simulated native Control+arrows,
  encoding Up/Down like plain arrows. Replaying the project's U.S. output
  produced the expected modified xterm bytes in all four directions. The
  backup restored all ten saved entries. After the next login, all 34 tracked
  shortcuts matched the pre-test snapshot, including all four Halves entries.

### Everyday shortcut audit

The engine replays Ctrl+C/X/V/A/Z, Ctrl+Shift+Z, Ctrl+S/O/F/W, both tab
directions, word movement, selection and deletion across the configured
GUI application families and a generic app. For the editor and terminal
exceptions, the tests also check compact keyboard inputs and the terminal
control bytes. The engine only checks what reaches an app. A shortcut can
be unassigned or perform a different action in the app, such as Ctrl+H
for browser history, Finder hidden files or editor Replace.

The VM ran these additional checks with disposable data and simulated macOS shortcuts. Window and
clipboard checks used separate VM helpers. The repository's Desktop Check
only replaces clipboard contents with the explicit `--replace-clipboard`
option. It does not read the previous contents.

| Workflow | Verified behavior |
|---|---|
| Browsing | Chrome, Chrome Beta, Brave, Firefox and Safari selected tabs 1–8 and the last of ten with Ctrl+9. All five passed new, close, reopen, both tab directions, reload, Find, address focus, back/forward and zoom/reset. The ten-tab Safari and Firefox checks used separate VM fixtures. All five address bars passed Home, End, word movement, selection and deletion. Firefox reported AXComboBox. |
| Clipboard | Chrome, Chrome Beta, Safari, Firefox, TextEdit, VS Code and VSCodium copied and cut test text, then restored it with regular paste and Ctrl+Shift+V. Markdown keeps preview in both editors. A separate rich-text check verified formatted and plain paste in TextEdit, Chrome, Chrome Beta, Brave, Firefox and Safari. |
| Windows | Switched apps, cycled windows, closed a second Chrome window, toggled Show Desktop, filled, restored and tiled left and right. The VM's original tiling settings were restored and verified. The Alt+F4 output closed two-tab windows in Chrome, Chrome Beta, Safari and Firefox. Brave displayed its Close all confirmation. The checker cancelled it and verified that the original window remained open. It closed VS Code and VSCodium windows from terminal focus. Other apps outside the browser and editor rules keep Cmd+W. |
| Finder | Open, parent, Go to Folder and rename passed. A temporary file was copied, moved, sent to Trash and restored with Undo. The optional Finder Cut helper moved files in all four views, handled multiple files and preserved rename editing. Escape, a new copy and replacing the clipboard cancelled the pending move. |
| Terminals | Apple Terminal opened and closed a tab. Both integrated terminals created a second terminal and closed it with Ctrl+Shift+W. Bash and zsh passed 20 input edits each, including Ctrl+R/L/U/K/W and Alt+B/F, directly and through tmux on Linux and over SSH to macOS. Ctrl+L was checked for preserving the input line. |

### Terminal compatibility

Each automatic byte check sends the mapped macOS output directly to an
isolated foreground test session. This tests the app independently of
Karabiner. It does not show that the host forwarded the physical key.

| Application | Output checks on macOS 26.6.2 | Notes |
|---|---|---|
| Apple Terminal | 38/38 default, 4/4 optional | Earlier physical checks also passed across several runs. |
| iTerm2 3.7.10 | 38/38 default, 4/4 optional | Used a temporary profile with a dynamic title. |
| Alacritty 0.17.0 | 38/38 | The installed app identified itself as `org.alacritty`. |
| Ghostty 1.4.0 | 38/38 default, 4/4 optional | Ctrl+I and Ctrl+M required Tab and Return. |
| WezTerm 20240203 | 38/38 default, 4/4 optional | Used WebGPU on the VM. Control+6 produced 1e without selecting a tab. |
| Kitty 0.51.1 | Engine only | The VM could not create the required OpenGL window. |
| Hyper 3.4.1 | Engine only | The app crashed during startup on the VM before receiving input. |
| Rio 0.5.32 | 38/38 default, 4/4 optional | Reported `com.raphaelamorim.rio` and `TERM_PROGRAM=rio`. |
| VS Code and VSCodium | 38/38 each plus Ctrl+Space | GNU nano 9.4 passed all 23 shortcuts in each editor with Bash and zsh using isolated profiles and the optional terminal bindings. Native Control+J preserves 0a. The normal sendSequence path converts LF to CR. |

### Linux browser comparison

On the same local editing page, headless Linux Chrome 159 and Firefox 155
matched 70 of the 86 expected macOS results each. All 16 differences involved
Ctrl+Up or Ctrl+Down, with or without Shift. In the wrapped example Firefox
moved one visual line and Chrome crossed a paragraph boundary. The Mac
profiles use Option+Up/Down to reach the current paragraph's edges.
Home, End, word movement, word deletion and document navigation matched,
including selection across bold and italic text. These are browser-level
tests with simulated keys. They do not measure host or guest key forwarding.

### Other evidence

| Area | Observed | Still to check |
|---|---|---|
| Finder file actions | Finder exposed AXList in icon, column and gallery views and AXOutline in list view. All four passed rename, navigation, Go to Folder, new folder, hidden file visibility and selection checks. In column view Enter kept the folder selected and Right selected the file inside. | Physical shortcuts and focus reporting from the live Karabiner service. |
| Finder moves and deletion | All four views passed Ctrl+C then Ctrl+Shift+V and the optional Cut helper. Undo restored the trashed test file. Delete Immediately identified the file and Cancel preserved it. The engine tested F2, Return, move and deletion with file views, text fields, combo boxes, buttons, sheets and missing or unknown focus. | Physical modifier and function key delivery. |
| Browser navigation | Chrome, Chrome Beta, Brave and Firefox also passed tab movement, source, downloads and history. Firefox Ctrl+H focused History search in the sidebar. Safari opened History and toggled its Downloads popover after a disposable download request. | Safari source viewing with developer features enabled. |
| Native editing | 30 AppKit checks and 72 WebKit checks passed, including wrapped paragraphs and rich-text selection and deletion. A global Command+Up/Down override broke WebKit document boundaries and was removed. | Editors that intercept shortcuts in JavaScript. |
| Terminal automation | GNU nano 7.2 on Linux and 9.4 on macOS passed the 23-shortcut PTY check in Bash and zsh, locally and via SSH, with and without tmux. Linux SSH used localhost. The checks also verified foreground interrupt and prompt editing after exit. The automatic receiver accepted 38 simulated inputs and rejected a mismatch in a pseudo-terminal. | Physical clipboard checks, Kitty on supported graphics hardware and custom terminal configurations. |
| Desktop | Finder, TextEdit, Chrome and Brave minimized, filled the usable area, restored their previous frames within one point and entered and exited full screen. The engine tested both function-key modes including Terminal, VS Code and VSCodium. Portable checks cover screenshots and Force Quit. | Inspect output safely before using system actions. No screenshots were taken. Test Rectangle with two displays. |
| Installation | A temporary home passed preview, two installs, custom settings, selection checks and uninstall. A live upgrade with Karabiner running preserved the UTM selection, unrelated settings, startup files and options. Two repeat installs left the managed files unchanged. macOS still reported Control+arrow and input-source conflicts on the VM. Failed writes, ownership conflicts and local overrides have regression tests. | Persistent permissions and real VM client bundle IDs. |

### Decisions and remaining gaps

- The default Finder workflow uses copy then **move here**. The optional
  helper checks both clipboard generation and file URLs. The VM tested
  the event handler in an approved test app. Confirm Accessibility for
  the separately installed app and test with your clipboard manager.
- The physical keyboard and UTM layer still need real input. Offline
  HID reports cannot establish how a host handles Globe, how a PC keyboard
  reports its modifiers or whether Caps Lock changes synthesized text.
- The editor mappings use a focus condition for Ctrl+Space, Ctrl+Y,
  Ctrl+H and terminal controls. Recheck with user customizations and extensions.
  Test command-click with user cursor settings and language services.
- Separate-window Alt+Tab, moving windows across Spaces, Alt+drag and
  primary-selection paste need window or selection management outside
  the key table. Global mouse buttons remain untouched.
- The optional Super+V helper targets only Spotlight. On macOS 26.6.2
  four separate launches opened its clipboard setup screen. History
  remained disabled. Check with an enabled history and other OS versions.
- The VM switched from a temporary full-screen Space to the desktop and
  back with Command+Option+arrows. The original bindings were restored
  and verified. The engine tested Ctrl+Alt+arrows, optional Super+Page
  keys, compact equivalents and external Right Control passthrough.
- Keep the system permission screens, manual Mission Control assignments
  and tiling adjustments visible to the user. The verifier reads settings
  and reports conflicts. It does not silently change them.

## P0 — Daily editing and terminal use

| Area | Evidence | Remaining work |
|---|---|---|
| Modifiers, editing, word movement, selection and tabs | Physical shortcut check passed 19 of 20 prompts. The host intercepted Globe+F3. | Verify F3 outside UTM under P3. |
| Native Home/End and word operations | TextEdit and a local Notes scratch note each passed 18 checks, including multiline selection, paragraph movement and word deletion. Finder passed 10 rename checks after relaunch. The Notes check ran separately on the VM. TextEdit also passed 12 wrapped-line checks. The repository helper covers Finder and TextEdit. | Verify physical input. |
| Browser editing | Chrome 159, Chrome Beta 161, Brave 1.101.67, Firefox 162 and Safari 26.6.2 each passed 86 editing checks and two page scroll checks. These cover wrapped and unwrapped plain and rich text, word deletion, movement and selection. The VM reported AXTextField, AXTextArea and AXWebArea. Safari scrolled with Command+Up/Down. Chrome and Firefox scrolled with native Home/End. | Verify physical input and focus delivery in Karabiner, including contenteditable fields. |
| Terminal bytes | Apple Terminal passed 36 physical checks across multiple runs with temporary macOS shortcut changes. iTerm2 3.7.10 and the VS Code 1.151.1 integrated terminal returned identical bytes and passed eight physical checks (interrupt, forward word deletion, Home/End and four arrows). | Repeat the unified arrow checks in Apple Terminal. The other 30 inputs still need a physical run in iTerm2 and VS Code. Alt+B/F also need a physical run in Apple Terminal. |
| Terminal copy and paste | Physical Ctrl+Shift+C and Ctrl+Shift+V passed in Apple Terminal, iTerm2 and the VS Code integrated terminal on the VM. In a separate VM test, both integrated terminals copied a selected token and pasted it byte for byte. Automated tests also reject an unexpected paste. | Repeat physically in VSCodium. |
| Bash, Readline and zsh | Interactive pseudo-terminal tests for history prefix search, word boundaries, deletion and line navigation on Linux and macOS passed with custom bindings loaded first. Oh My Zsh with the git plugin passed 21 edits on the VM. | Test other frameworks and plugins. |
| VS Code and VSCodium | VS Code 1.151.1 passed eight automated editor command checks for line and document boundaries with and without selection. Both editors passed save, select all, undo/redo, word selection and deletion, new and close tab, adjacent tabs (Ctrl+PageUp/Down), recent tabs (Ctrl+Tab and Ctrl+Shift+Tab), Find and Replace. | Verify physical editor shortcuts and repeat the focus checks with a real keyboard. |

### How to repeat the checks

1. Run `./test`. macOS runs the AppKit and WebKit checks with Swift in a
   temporary home. They use local views and do not send global keystrokes.
   Linux skips the macOS-only checks. Run `./scripts/check-karabiner-engine`
   on macOS to validate the remapping stages with the upstream engine.
2. On the Mac, run `./verify-macos-setup.sh` and review any shortcut
   conflicts. Verify the input source and active profile before testing.
3. In a fresh local terminal, run `./scripts/check-terminal`. Run
   `./scripts/check-terminal --clipboard` separately. Copying the generated
   token replaces the clipboard, which may be shared with a VM host.
4. For manual Home/End checks, enter the following three lines. Start just
   after `alpha` on line two.

   ```text
   top
   alpha beta
   end
   ```

   Home and End should reach the two boundaries of line two. With Ctrl
   they should reach the beginning and end of the document. Repeat with
   Shift and check that the selection starts at the original cursor position.
   Try dedicated Home/End and Globe+Left/Right when available.

Record the application, input source, profile, expected result and actual
result for any mismatch. Keep personal clipboard text out of reports.

## P1 — Everyday desktop navigation

| Area | Automated evidence | Physical checks still needed |
|---|---|---|
| Finder | Engine checks cover back/forward, parent, home, Go to Folder, Get Info, new folder, hidden files and rename. Finder passed parent, back, forward, Home, Get Info on a selected folder, new folder creation and opening and dismissing the Go to Folder sheet on the VM. The hidden-file toggle changed the visibility of a temporary dot folder and restored it. Return opened the selected folder’s name for editing and confirmed the rename, verified on disk. | Confirm each action with a selected item and while editing its name. |
| Browser tabs | Page keys, compact equivalents and reopen-tab output tested for Firefox, Chrome, Chrome Beta, Brave and Safari. All five passed VM checks with local pages. | Repeat with physical keys in each browser. |
| Desktop | Engine checks cover Show Desktop, Spotlight, Activity Monitor and UTM passthrough. The VM showed and restored the desktop, opened and closed Spotlight, and launched Activity Monitor using the configured command. | Toggle the desktop, search and launch Activity Monitor on a Mac. |
| Windows | Engine checks cover switching apps, cycling windows, closing tabs, tiling, fill and restore. Finder filled the usable screen and restored its previous frame within one point. Finder tiled left and right twice with the documented Halves bindings. The VM’s original bindings were restored after each run. Two runs also switched between Finder and Chrome, cycled Chrome windows in both directions and closed the second window. | Verify workspace navigation and terminal arrows together. |

## P2 — Developer workflows

1. VS Code 1.151.1 and VSCodium 1.143.17232 passed VM checks with isolated
   profiles and the project keybindings. The checker verified word movement
   and undo on disk before and after toggling the integrated terminal.
   Redo, duplicate line, move up/down and delete line also passed.
   It checked all 38 shortcuts and Ctrl+Space, then created a second
   terminal and checked Ctrl+C there. Ctrl+PageUp and Ctrl+PageDown
   switched between the terminals. Each terminal acknowledged its own
   expected byte after the switch.
   Both editors also passed Quick Open, Command Palette, Search, comment,
   next occurrence, line movement, completion, rename and go to definition
   with a JavaScript scratch file. These checks use the bundled language service.
   Both focus checks verified Ctrl+Shift+F in workspace Search and terminal
   Find, Ctrl+A in Search, Escape followed by terminal Ctrl+C, and Ctrl+1
   back to the editor. Ctrl+Shift+E selected the active file. F2 opened
   rename, Escape cancelled it, Enter opened the file and a second rename
   preserved the extension and contents on disk.

   The editor, Find, workspace Search and Settings search reported
   AXTextArea. Both editors passed word selection and deletion using native
   Option events in those inputs. The integrated terminal reported AXTextField.
   Editor commands remain scoped to editorTextFocus because sending them
   from Search can change the underlying editor selection.
   Physical checks with the new bindings remain pending.
2. In Chrome 158 and Firefox 162, the VM checker observed the local page
   shrink when opening docked developer tools and return to size on close.
   The inspector shortcut also opened the tools. The checker found the page’s
   test message in each console. Selecting a specific element, physical F12
   and live checks in Brave and Nightly remain pending.
3. Compared the bundled Linux and macOS keymaps in Sublime Text 4215
   and IntelliJ IDEA 2026.3.2. Sublime safe mode passed Go to Line,
   Delete Line, Duplicate Line, block comments, undo and Replace on a
   disposable JavaScript file. IDEA opened Go to Line and selected the
   Classes and Files search tabs in a temporary project. Other JetBrains
   IDEs, custom keymaps and physical input remain untested.
4. `scripts/check-terminal-sessions` passed 28 checks per path on Linux,
   Linux with tmux 3.4, SSH to macOS and SSH to macOS with tmux 3.8a.
   Each run checked 12 command lines per shell (Bash and zsh) and four
   saved Vim Insert-mode edits. These tests use clean configurations.
   Custom tmux bindings, Vim plugins and physical keys remain untested.

## P3 — Compatibility refinements

- Both profiles passed engine checks for media and standard function-key
  settings, including the F11 output of Super+D. The engine includes a fixture translation for unhandled F10 to Mute.
  Hardware and macOS can still intervene. Check both modes
  on a physical Mac, particularly F3 outside UTM.
- macOS layout tables confirmed the arrow sequence characters on U.S., ABC
  and U.S. International PC. Shift+Backtick is a dead key on the last layout.
  The engine checks native Forward Delete there and fallback behavior on
  German, French, Dvorak and Estonian. Verify actual terminal bytes on
  alternate layouts, including Ctrl+Shift+6 and Fn+Backspace.
- Track application-specific exceptions with a reproducible test before
  expanding global rules.
