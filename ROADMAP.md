# Linux keyboard compatibility roadmap

Start with shortcuts used in nearly every application. Keep application-specific
exceptions scoped to the apps that need them. A shortcut can be implemented
and still need a physical test.

## Reading the evidence

- **Mapping** tests check keys, modifiers, application conditions and editor
  focus clauses in the generated configuration.
- **Engine** tests replay physical key events through Karabiner 17.0.0
  with simulated application and input-source changes. The macOS VM passed
  725 cases per profile, including terminal sequences, Finder, navigation,
  window shortcuts and UTM passthrough. These checks end at the output queue.
- **Behavior** tests send events to a real text component or bytes to a
  shell and check the resulting selection, text or command line.
- **Physical** checks start at the keyboard. For VM tests the host uses
  `Linux (except UTM)` and the guest uses `Linux`. These checks include
  host interception, UTM forwarding and guest remapping.

## P0 — Daily editing and terminal use

| Area | Evidence | Remaining work |
|---|---|---|
| Modifiers, editing, word movement, selection and tabs | Physical shortcut check passed 19 of 20 prompts. The host intercepted Globe+F3. | Verify F3 outside UTM under P3. |
| Native Home/End and word operations | 14 AppKit behavior checks with the installed dictionary, including all nine custom bindings | Spot-check wrapped lines and multiline selection in TextEdit. |
| Browser Home/End | Eight WebKit textarea behavior checks. Both profiles map compact and dedicated keys for configured browsers and Sublime. | Check Chrome and Firefox input fields, page scrolling and shortcuts outside text fields. |
| Terminal bytes | Apple Terminal passed 36 physical checks across multiple runs with temporary macOS shortcut changes. iTerm2 3.7.10 and the VS Code 1.151.1 integrated terminal returned identical bytes and passed eight physical checks (interrupt, forward word deletion, Home/End and four arrows). | Repeat the unified arrow checks in Apple Terminal. The other 28 byte checks remain untested in iTerm2 and VS Code. |
| Terminal copy and paste | Physical Ctrl+Shift+C and Ctrl+Shift+V passed in Apple Terminal, iTerm2 and the VS Code integrated terminal on the VM. Automated tests also reject an unexpected paste. | Repeat in VSCodium under P2. |
| Bash, Readline and zsh | Interactive pseudo-terminal tests for history prefix search, word boundaries, deletion and line navigation on Linux and macOS | Check the same behavior through SSH and tmux under P2. |
| VS Code and VSCodium | VS Code 1.151.1 passed eight automated editor command checks for line and document boundaries with and without selection. Both editors have binding and focus-clause tests. | Verify physical editor shortcuts and transitions between editor and terminal focus. VSCodium runtime checks remain pending. |

### How to repeat the checks

1. Run `./test`. macOS runs the AppKit and WebKit checks with Swift in a
   temporary home. They use local views and do not send global keystrokes.
   Linux skips those two tests. Run `./scripts/check-karabiner-engine`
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

1. Validate Finder back, forward, parent folder, hidden files and rename.
2. Test switching apps, cycling windows, closing tabs and reversing direction.
3. Verify window tiling, fill, restore and workspace shortcuts together with
   terminal navigation. The host and guest can each intercept shortcuts.
4. Check Spotlight access without taking away an editing shortcut.

## P2 — Developer workflows

1. Exercise editor and terminal focus transitions in VS Code and VSCodium.
2. Check browser developer tools, Sublime Text and JetBrains shortcuts
   against each application's Linux keymap.
3. Test shell bindings over SSH and through tmux, then check Vim navigation.

## P3 — Compatibility refinements

- Test function keys directly on a Mac and with different media-key settings.
- Check alternate layouts and terminal emulators, particularly combinations
  that generate punctuation or depend on a specific input source.
- Track application-specific exceptions with a reproducible test before
  expanding global rules.
