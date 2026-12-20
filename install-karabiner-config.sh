#!/usr/bin/env bash
#
# install-karabiner-config.sh [profile-name]
# install-karabiner-config.sh --{install,check,uninstall}-shell-bindings [bash|zsh|both]
# install-karabiner-config.sh --uninstall [profile-name]
# install-karabiner-config.sh --uninstall-keybindings
# install-karabiner-config.sh --uninstall-editor-keybindings
#
# Installs this repo's Linux-style keyboard layout into Karabiner-Elements.
#
#   1. refuses to install if karabiner.json is stale
#   2. lists your existing Karabiner profiles and asks which to install into
#   3. merges the profile into your existing Karabiner config
#   4. installs Linux-style native macOS text-editing bindings
#   5. safely merges focus-aware VS Code/VSCodium keybindings when detected
#   6. offers optional macOS shortcut fixes with a backup
#   7. verifies the complete installed setup
#
# The profile is MERGED, not overwritten: any other profiles you already have
# are left untouched. The companion profile adds UTM passthrough.
#
# A symlink is deliberately not used for karabiner.json -- Karabiner-Elements
# saves it atomically (write temp file, then rename), which replaces a symlink
# with a regular file. Re-run this script after editing the repo copy.
#
# Requires: Python 3 and Karabiner-Elements.
#
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_CFG="$HERE/config/karabiner.json"
GENERATOR="$HERE/generate-karabiner"
VERIFY="$HERE/verify-macos-setup.sh"
PROFILE_MANAGER="$HERE/scripts/manage-karabiner-profile"
APPKIT_BINDINGS="$HERE/scripts/manage-appkit-keybindings"
EDITOR_BINDINGS="$HERE/scripts/manage-editor-keybindings"
LIVE_CFG="$HOME/.config/karabiner/karabiner.json"
CLI="/Applications/Karabiner-Elements.app/Contents/Helpers/karabiner_cli"
if [[ ! -x "$CLI" ]]; then
  # Older releases installed the CLI outside the app bundle.
  CLI="/Library/Application Support/org.pqrs/Karabiner-Elements/bin/karabiner_cli"
fi
DEFAULT_PROFILE="Linux"
SHELL_MANAGER="$HERE/scripts/manage-shell-bindings"

SHORTCUTS="$HERE/scripts/manage-macos-shortcuts"
RECOVERY="$HERE/scripts/manage-recovery"

begin_recovery() {
  pending="$("$RECOVERY" begin)"
  trap 'finish_recovery' EXIT
}

finish_recovery() {
  trap - EXIT
  "$RECOVERY" finish "$pending"
}

macos_shortcuts() {
  [[ "$(uname -s)" == Darwin ]] || return 0
  echo "Optional macOS keyboard shortcut changes"
  "$SHORTCUTS" --halves "$@"
}

suggest_nano_options() {
  # Pico can open the editor even with --version. Compare executables instead.
  local editor
  [[ "$(uname -s)" == Darwin ]] || return 0
  editor="$(type -P nano)" || return 0
  if [[ ! "$editor" -ef /usr/bin/pico ]]; then
    "$SHELL_MANAGER" suggest "$@"
    return
  fi
  echo
  echo "Optional GNU nano support"
  echo "$editor currently opens Apple's Pico. GNU nano supports Linux word deletion and file navigation in Apple Terminal."
  echo "To install GNU nano with Homebrew, run 'brew install nano' (https://formulae.brew.sh/formula/nano)."
  if [[ -x /opt/homebrew/bin/nano || -x /usr/local/bin/nano ]]; then
    echo "Another nano is already present. Check 'type -a nano' and put GNU nano's directory before /usr/bin in PATH."
  fi
  echo "Open a new terminal and run ./scripts/check-terminal-sessions --linux-keys from this repository."
  echo "Keep linux_terminal_keys and linux_editor_terminal_keys off until the test passes."
}

preview_install() {
  "$PROFILE_MANAGER" preview "$1"
  "$APPKIT_BINDINGS" preview
  "$EDITOR_BINDINGS" preview
  if [[ -f "$HOME/.config/linux-keyboard-for-macos/shell-bindings.json" ]]; then
    "$SHELL_MANAGER" preview
  fi
}

case "${1:-}" in
  --version)
    echo "linux-keyboard-for-macos 1.0.0-rc.1"
    exit 0
    ;;
  --help|-h)
    cat <<'HELP'
./install-karabiner-config.sh [--preview] [PROFILE]
./install-karabiner-config.sh --preview-uninstall | --uninstall [PROFILE]
./install-karabiner-config.sh --preview-restore | --restore-last
./install-karabiner-config.sh --{install,check,uninstall}-shell-bindings [bash|zsh|both]
./install-karabiner-config.sh --uninstall-keybindings | --uninstall-editor-keybindings
HELP
    exit 0
    ;;
  --preview-restore|--restore-last)
    [[ $# == 1 ]] || { echo "Unexpected restore argument" >&2; exit 2; }
    if [[ "$1" == --preview-restore ]]; then
      exec "$RECOVERY" preview
    fi
    exec "$RECOVERY" restore
    ;;
  --preview)
    "$GENERATOR" --check
    preview_install "${2:-Linux}"
    macos_shortcuts || echo "Warning: macOS shortcut preview unavailable." >&2
    exit 0
    ;;
  --install-shell-bindings|--check-shell-bindings|--uninstall-shell-bindings)
    action="${1#--}"
    shift
    "$SHELL_MANAGER" "${action%-shell-bindings}" "$@"
    if [[ "$action" == install-shell-bindings ]]; then
      suggest_nano_options --shell-only
    fi
    exit 0
    ;;
esac

if [[ "${1:-}" == "--uninstall-keybindings" ]]; then
  exec "$APPKIT_BINDINGS" uninstall
fi
if [[ "${1:-}" == "--uninstall-editor-keybindings" ]]; then
  exec "$EDITOR_BINDINGS" uninstall
fi
if [[ "${1:-}" == "--uninstall" || "${1:-}" == "--preview-uninstall" ]]; then
  if (( $# > 2 )); then
    echo "usage: $0 --uninstall [profile-name]" >&2
    exit 2
  fi
  [[ -x "$PROFILE_MANAGER" ]] || { echo "error: $PROFILE_MANAGER not found or not executable" >&2; exit 1; }
  [[ -x "$APPKIT_BINDINGS" ]] || { echo "error: $APPKIT_BINDINGS not found or not executable" >&2; exit 1; }
  [[ -x "$EDITOR_BINDINGS" ]] || { echo "error: $EDITOR_BINDINGS not found or not executable" >&2; exit 1; }
  # Exercise the actual removal logic without writing any files.
  "$PROFILE_MANAGER" preview-uninstall "${@:2}"
  "$APPKIT_BINDINGS" preview-uninstall
  "$EDITOR_BINDINGS" preview-uninstall
  "$SHELL_MANAGER" preview-uninstall
  echo "Uninstall checks passed."
  if [[ "$1" == --preview-uninstall ]]; then
    exit 0
  fi
  begin_recovery
  if [[ -n "${2:-}" ]]; then
    "$PROFILE_MANAGER" uninstall "$2"
  else
    "$PROFILE_MANAGER" uninstall
  fi

  if [[ -f "$LIVE_CFG" ]] && [[ -x "$CLI" ]]; then
    ACTIVE_PROFILE="$("$PROFILE_MANAGER" active)"
    if [[ -n "$ACTIVE_PROFILE" ]]; then
      if "$CLI" --select-profile "$ACTIVE_PROFILE"; then
        echo "Active profile: $ACTIVE_PROFILE"
      else
        echo "warning: profile was removed, but Karabiner could not activate $ACTIVE_PROFILE" >&2
      fi
    fi
  fi

  UNINSTALL_RC=0
  "$APPKIT_BINDINGS" uninstall || UNINSTALL_RC=$?
  "$EDITOR_BINDINGS" uninstall || UNINSTALL_RC=$?
  "$SHELL_MANAGER" uninstall || UNINSTALL_RC=$?

  cat <<'EOM'

Manual cleanup reminders:
  - If you added shell source lines or snippets to ~/.zshrc or
    ~/.bashrc, delete those lines manually.
  - To undo saved shortcut fixes, run ./scripts/manage-macos-shortcuts --restore
    with the backup path printed during installation, then sign out and back in.
    Backups are in ~/.config/linux-keyboard-for-macos/backups/.
  - Restore any macOS Keyboard Shortcuts you changed manually if you want the
    original macOS shortcuts back.
EOM
  exit "$UNINSTALL_RC"
fi

if [[ "${1:-}" == -* || $# -gt 1 ]]; then
  echo "Unexpected installer arguments. Run ./install-karabiner-config.sh --help" >&2
  exit 2
fi

#-----------------------------------------------------------------------------#
# prerequisites
#-----------------------------------------------------------------------------#
command -v python3 >/dev/null 2>&1 || {
  echo "error: Python 3 is required but not installed" >&2
  exit 1
}

[[ -f "$REPO_CFG" ]] || { echo "error: $REPO_CFG not found" >&2; exit 1; }
[[ -x "$GENERATOR" ]] || { echo "error: $GENERATOR not found or not executable" >&2; exit 1; }
[[ -x "$VERIFY" ]] || { echo "error: $VERIFY not found or not executable" >&2; exit 1; }
[[ -x "$PROFILE_MANAGER" ]] || { echo "error: $PROFILE_MANAGER not found or not executable" >&2; exit 1; }
[[ -x "$APPKIT_BINDINGS" ]] || { echo "error: $APPKIT_BINDINGS not found or not executable" >&2; exit 1; }
[[ -x "$EDITOR_BINDINGS" ]] || { echo "error: $EDITOR_BINDINGS not found or not executable" >&2; exit 1; }
"$GENERATOR" --check

if [[ ! -x "$CLI" ]]; then
  echo "error: karabiner_cli not found. Install Karabiner-Elements first:" >&2
  echo "       https://karabiner-elements.pqrs.org" >&2
  exit 1
fi

#-----------------------------------------------------------------------------#
# 2. list profiles and choose one
#-----------------------------------------------------------------------------#
if [[ -f "$LIVE_CFG" ]]; then
  LIST="$("$PROFILE_MANAGER" list)"
else
  LIST=""
fi

NAMES=()
if [[ -n "$LIST" ]]; then
  echo "Karabiner profiles found:"
  while IFS=$'\t' read -r n r s; do
    [[ -z "$n" ]] && continue
    NAMES+=("$n")
    printf '  %d) %-22s %3s rules%s\n' "${#NAMES[@]}" "$n" "$r" \
           "$([[ -n "$s" ]] && echo '   (active)')"
  done <<< "$LIST"
else
  echo "No existing Karabiner profiles found."
fi
echo

if [[ -n "${1:-}" ]]; then
  PROFILE="$1"
elif [[ -t 0 ]]; then
  echo "Choose the base profile to replace, or type a new name."
  echo "The installer also manages a second profile with the suffix (except UTM)."
  printf 'Profile to install into [%s]: ' "$DEFAULT_PROFILE"
  read -r answer
  if [[ -z "$answer" ]]; then
    PROFILE="$DEFAULT_PROFILE"
  elif [[ "$answer" =~ ^[0-9]+$ ]] && (( answer >= 1 && answer <= ${#NAMES[@]} )); then
    PROFILE="${NAMES[$((answer-1))]}"
  else
    PROFILE="$answer"
  fi
else
  PROFILE="$DEFAULT_PROFILE"
fi

if [[ ${#NAMES[@]} -gt 0 ]] && printf '%s\n' "${NAMES[@]}" | grep -qxF "$PROFILE"; then
  echo "Using existing profile: $PROFILE  (its rules will be replaced)"
else
  echo "Creating new profile: $PROFILE"
fi
echo

#-----------------------------------------------------------------------------#
# 3. merge the profile into the live config
#-----------------------------------------------------------------------------#
# Check every managed component before writing the first file.
preview_install "$PROFILE" >/dev/null
begin_recovery
suggest_nano_options
if [[ -f "$HOME/.config/linux-keyboard-for-macos/shell-bindings.json" ]]; then
  "$SHELL_MANAGER" refresh
fi
"$PROFILE_MANAGER" install "$PROFILE"

PROFILE="$("$PROFILE_MANAGER" active)"
if [[ "$("$CLI" --show-current-profile-name)" != "$PROFILE" ]]; then
  sleep 2
  "$CLI" --select-profile "$PROFILE"
fi
echo "Active profile: $("$CLI" --show-current-profile-name)"
echo
"$APPKIT_BINDINGS" install
echo
"$EDITOR_BINDINGS" install
finish_recovery
echo
SHORTCUT_RC=0
macos_shortcuts --suggest || SHORTCUT_RC=$?
echo "Verifying the installed configuration..."
VERIFY_RC=0
"$VERIFY" "$PROFILE" --after-install || VERIFY_RC=$?
if [[ $SHORTCUT_RC -ne 0 ]]; then
  echo "Karabiner installed, but the macOS shortcut step failed. Review the error above." >&2
  exit "$SHORTCUT_RC"
fi
if [[ $VERIFY_RC -ne 0 ]]; then
  echo "Installation completed, but verification found settings that still need attention." >&2
  exit "$VERIFY_RC"
fi

echo "Done. Karabiner and editors need no restart; restart native apps for AppKit changes."
