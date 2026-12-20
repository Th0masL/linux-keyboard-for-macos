[Home](../README.md) · [Shortcuts](shortcuts.md) · [Setup](setup.md) · [Terminal](terminal.md) · [Testing](testing.md)

# Terminal and shell setup

Karabiner sends keystrokes to your terminal. Your shell or foreground
program decides what to do with them. Start with the
[terminal shortcut table](shortcuts.md#terminal). Run the commands in
this guide from the repository root.

[Shell bindings](#shell-bindings) · [Test your keys](#guided-terminal-check) · [Home and End](#optional-terminal-home-and-end) · [SSH and tmux](#ssh-tmux-vim-and-nano-checks) · [GNU nano](#optional-gnu-nano-shortcuts-in-apple-terminal) · [Integrated terminals](#gnu-nano-in-vs-code-and-vscodium)

## Shell bindings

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

## Guided terminal check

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

## Optional terminal Home and End

For Vim, less and other full-screen programs, set `"terminal_home_end": true`
in [local settings](setup.md#local-settings-and-additional-vm-clients), rerun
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

## SSH, tmux, Vim and nano checks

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

### Optional GNU nano shortcuts in Apple Terminal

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

### GNU nano in VS Code and VSCodium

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

### Other terminals, SSH and tmux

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
