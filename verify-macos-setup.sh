#!/usr/bin/env bash
#
# verify-macos-setup.sh [profile-name]
#
# Checks the macOS-side settings this keyboard layout depends on. The Karabiner
# rules live in karabiner.json and are version-controlled, but the macOS
# settings are not -- and "Restore Defaults" in System Settings > Keyboard >
# Keyboard Shortcuts wipes every pane at once. This reports what is wrong and
# which pane to fix it in.
#
# READ-ONLY. The helper it compiles links only the two SkyLight *getter*
# symbols; the setter is deliberately not declared, so it cannot change
# anything.
#
# Key positions (a PC-like layout -- the remapping is done by Karabiner):
#   [1] -> Command    [2] -> Control    [3] -> Option
#   [4] -> Option     [5] -> Control
#
set -uo pipefail

command -v python3 >/dev/null 2>&1 || {
  echo "error: Python 3 is required but not installed" >&2
  exit 1
}

HERE="$(cd "$(dirname "$0")" && pwd)"
LIVE="$HOME/.config/karabiner/karabiner.json"
PROFILE_MANAGER="$HERE/scripts/manage-karabiner-profile"
PROFILE="${1:-Linux}"
if [[ -z "${1:-}" && -x "$PROFILE_MANAGER" ]]; then
  active="$("$PROFILE_MANAGER" active 2>/dev/null || true)"
  if [[ "$active" == Linux || "$active" == "Linux (except UTM)" ]] ||
     { [[ -n "$active" ]] && "$PROFILE_MANAGER" check "$active" >/dev/null 2>&1; }; then
    PROFILE="$active"
  fi
fi
PASS=0; FAIL=0; WARN=0
ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; PASS=$((PASS+1)); }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n        -> %s\n' "$1" "$2"; FAIL=$((FAIL+1)); }
warn() { printf '  \033[33mWARN\033[0m  %s\n        -> %s\n' "$1" "$2"; WARN=$((WARN+1)); }

HELPER_DIR="$(mktemp -d "${TMPDIR:-/tmp}/karabiner-verify.XXXXXXXX")" || exit 1
HELPER="$HELPER_DIR/shk-readonly"
trap 'rm -f "$HELPER" "$HELPER_DIR/shk.c"; rmdir "$HELPER_DIR"' EXIT
build_helper() {
  command -v clang >/dev/null 2>&1 || return 1
  cat > "$HELPER_DIR/shk.c" <<'CEOF'
/* READ-ONLY: only the getters are declared, so this binary cannot write. */
#include <stdio.h>
#include <stdbool.h>
#include <string.h>
#include <Carbon/Carbon.h>
#include <CoreGraphics/CoreGraphics.h>
extern bool    CGSIsSymbolicHotKeyEnabled(int hk);
extern CGError CGSGetSymbolicHotKeyValue(int hk, unsigned short *ke,
                                         unsigned short *vk, unsigned int *mods);
int main(int argc, char **argv) {
  if (argc == 2 && strcmp(argv[1], "--input-source") == 0) {
    TISInputSourceRef source = TISCopyCurrentKeyboardInputSource();
    if (!source) return 1;
    CFStringRef id = TISGetInputSourceProperty(source, kTISPropertyInputSourceID);
    char name[512];
    bool found = id && CFStringGetCString(id, name, sizeof(name), kCFStringEncodingUTF8);
    CFRelease(source);
    if (!found) return 1;
    puts(name);
    return 0;
  }
  for (int i = 0; i < 512; i++) {
    unsigned short ke = 0, vk = 0; unsigned int m = 0;
    if (CGSGetSymbolicHotKeyValue(i, &ke, &vk, &m) != kCGErrorSuccess) continue;
    if (vk == 0xFFFF) continue;                    /* 0xFFFF = no key assigned */
    printf("%d\t%d\t%u\t0x%06x\n", i, CGSIsSymbolicHotKeyEnabled(i) ? 1 : 0, vk, m);
  }
  return 0;
}
CEOF
  clang -O2 -o "$HELPER" "$HELPER_DIR/shk.c" \
        -F/System/Library/PrivateFrameworks \
        -framework SkyLight -framework CoreGraphics -framework Carbon 2>/dev/null
}

if [[ "$PROFILE" == "--dump-shortcuts" ]]; then
  build_helper && "$HELPER"
  exit $?
fi

echo
echo "=== macOS setup check (profile: $PROFILE) ==="
echo
echo "Input source and applications"
layout=""
origin="Active input source"
if build_helper; then
  layout="$("$HELPER" --input-source 2>/dev/null || true)"
fi
if [[ -z "$layout" ]]; then
  origin="Last saved keyboard layout"
  layout="$(defaults read com.apple.HIToolbox AppleCurrentKeyboardLayoutInputSourceID 2>/dev/null || true)"
fi
case "$layout" in
  com.apple.keylayout.US|com.apple.keylayout.ABC)
    ok "$origin $layout supports terminal escape sequences" ;;
  com.apple.keylayout.USInternational-PC)
    ok "$origin $layout supports terminal arrows. Fn+Delete uses native Forward Delete"
    echo "  INFO  Optional GNU nano shortcuts in Apple Terminal require U.S. or ABC." ;;
  "") warn "keyboard input source could not be determined" "check the input menu in the menu bar" ;;
  *) warn "$origin is $layout" "terminal arrows fall back to Control+arrows. Check Mission Control and Windows shortcuts." ;;
esac
APPS=()
for app in "Hyper" "Firefox Nightly" "Terminal" "iTerm" "Ghostty" "Alacritty" "kitty" "WezTerm" "Visual Studio Code" \
           "VSCodium" "IntelliJ IDEA" "PyCharm" "WebStorm" "PhpStorm" "GoLand" "Sublime Text" \
           "Safari" "Google Chrome" "Google Chrome Beta" "Google Chrome Dev" \
           "Google Chrome Canary" "Chromium" "Firefox" "Brave Browser" "UTM" "VMware Fusion" \
           "Windows App" "Parallels Desktop" "Screen Sharing"; do
  for base in "$HOME/Applications" /Applications /System/Applications/Utilities /System/Library/CoreServices/Applications; do
    plist="$base/$app.app/Contents/Info.plist"
    [[ -f "$plist" ]] || continue
    bundle="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$plist" 2>/dev/null || true)"
    printf '  %s (%s)\n' "$app" "$bundle"
    case "$app" in
      Terminal|iTerm|Ghostty|Alacritty|kitty|WezTerm|Hyper) APPS+=("terminal=$bundle") ;;
      Safari|Google*|Chromium|Firefox*|"Brave Browser") APPS+=("browser=$bundle") ;;
    esac
    break
  done
done
echo
echo "[1/6] Keyboard Shortcuts"

if [[ ! -x "$HELPER" ]]; then
  warn "cannot read macOS keyboard shortcuts" \
       "the read-only helper did not compile; ensure Xcode Command Line Tools are installed and compatible with this macOS version"
  DUMP=""
else
  DUMP="$("$HELPER")"
  if [[ -z "$DUMP" ]]; then
    warn "macOS keyboard shortcut query returned no data" \
         "the private SkyLight getter may have changed; shortcut checks were skipped"
  fi
fi

if [[ -n "$DUMP" ]]; then
  # Keep standalone verification strict. During installation distinguish
  # confirmed saved fixes from unresolved conflicts in the current session.
  PENDING=""
  if [[ "$(uname -s)" == Darwin && -x "$HERE/scripts/manage-macos-shortcuts" ]]; then
    if overlaps="$("$HERE/scripts/manage-macos-shortcuts" --audit-stdin <<< "$DUMP" 2>/dev/null)"; then
      while IFS=$'\t' read -r message hint; do
        [[ -z "$message" ]] || warn "$message" "$hint"
      done <<< "$overlaps"
    else
      warn "Could not check additional shortcut conflicts" "review Keyboard Shortcuts and App Shortcuts manually"
    fi
    PENDING="$("$HERE/scripts/manage-macos-shortcuts" --pending <<< "$DUMP" 2>/dev/null)" || PENDING=""
  fi
  pending() { [[ " $PENDING " == *" $1 "* ]]; }
  if [[ -n "$PENDING" ]]; then
    warn "Saved shortcuts awaiting activation ($PENDING)" \
         "Sign out and back in, then run ./verify-macos-setup.sh to check active shortcuts."
  fi
  if [[ "${2:-}" != --after-install ]]; then PENDING=""; fi
  # THE CRITICAL CHECK. Inside terminals Karabiner turns [1]+arrow into
  # Control+arrow. If any macOS shortcut owns a plain Control+arrow, the
  # WindowServer eats Karabiner's own output and terminal word movement and
  # history search stop working. Mask 0x840000 = control + function; arrow keys
  # always set the function bit, so this is how a plain [2]+arrow looks.
  # IDs 192-206 are excluded: that range is modal -- it only matches while a
  # particular macOS UI is on screen, so it never intercepts normal typing. The
  # giveaway is that 192-195 are bound to BARE arrows, which could not possibly
  # be global or you could not type at all. Verified empirically: terminal word
  # movement works with 199/200 enabled.
  BLOCKERS="$(awk -F'\t' '$2==1 && $3>=123 && $3<=126 && $4=="0x840000" \
                          && !($1>=192 && $1<=206) {printf "%s ", $1}' <<< "$DUMP")"
  ACTIVE_BLOCKERS="$BLOCKERS"
  BLOCKERS=""
  for id in $ACTIVE_BLOCKERS; do
    pending "$id" || BLOCKERS+="$id "
  done
  if [[ -z "${ACTIVE_BLOCKERS// /}" ]]; then
    ok "nothing is bound to a plain [2]+arrow (terminal arrows are safe)"
  elif [[ -n "${BLOCKERS// /}" ]]; then
    blocked_keys="$(awk -v ids=" $BLOCKERS" '
      BEGIN {dir[123]="Left"; dir[124]="Right"; dir[125]="Down"; dir[126]="Up"}
      index(ids, " " $1 " ") && !seen[$3]++ {printf "%sControl+%s", sep, dir[$3]; sep=", "}
    ' <<< "$DUMP")"
    bad "macOS shortcuts own $blocked_keys (IDs ${BLOCKERS% }). Terminal word movement or history may be affected." \
        "preview Mission Control and Windows > Halves changes with ./scripts/manage-macos-shortcuts --halves or follow README.md"
  fi

  # Input-source shortcuts can be reassigned. Check the actual chord
  # even if the two rows have been swapped or moved to other keys.
  for mods in 0x040000 0x0c0000; do
    if [[ "$mods" == 0x040000 ]]; then lbl="Control+Space"; else lbl="Control+Option+Space"; fi
    input_ids="$(awk -v flags="$mods" '($1==60 || $1==61) && $2==1 && $3==49 && $4==flags {print $1}' <<< "$DUMP")"
    if [[ -n "$input_ids" ]]; then
      outstanding=0
      for id in $input_ids; do
        pending "$id" || outstanding=1
      done
      if [[ $outstanding == 0 ]]; then continue; fi
      bad "input-source switching is enabled on $lbl" \
          "disable or reassign $lbl in Keyboard Shortcuts > Input Sources"
    elif awk '$1==60 || $1==61 {found=1} END {exit !found}' <<< "$DUMP"; then
      ok "input-source switching does not use $lbl"
    fi
  done

  # Window management is expected on [1]+[3]+arrow (0x980000 = cmd+opt+fn).
  check_wm() {
    local id="$1" label="$2" expected_vk="$3" st vk mods
    pending "$id" && return 0
    st="$(awk -F'\t' -v i="$id" '$1==i {print $2}' <<< "$DUMP")"
    vk="$(awk -F'\t' -v i="$id" '$1==i {print $3}' <<< "$DUMP")"
    mods="$(awk -F'\t' -v i="$id" '$1==i {print $4}' <<< "$DUMP")"
    if [[ -z "$st" ]]; then
      warn "$label not found" "expected on [1]+[3]+arrow"
    elif [[ "$st" == "1" && "$mods" == "0x980000" && "$vk" == "$expected_vk" ]]; then
      ok "$label on [1]+[3]+arrow"
    elif [[ "$st" != "1" ]]; then
      warn "$label is disabled" "re-enable it in Keyboard Shortcuts > Mission Control"
    elif [[ "$mods" == "0x840000" && "$vk" == "$expected_vk" ]]; then
      local direction
      case "$vk" in
        123) direction=Left ;;
        124) direction=Right ;;
        125) direction=Down ;;
        126) direction=Up ;;
      esac
      warn "$label uses Control+$direction" "in Keyboard Shortcuts > Mission Control, set it to Command+Option+$direction"
    else
      warn "$label is on an unexpected combination (key code $vk, modifiers $mods)" \
           "expected key code $expected_vk with [1]+[3]"
    fi
  }
  check_wm 32 "Mission Control" 126
  check_wm 33 "Application windows" 125
  check_wm 79 "Move left a space" 123
  check_wm 81 "Move right a space" 124

  # Super+D and Super+Space rely on these two macOS actions.
  check_desktop_action() {
    local id="$1" key="$2" flags="$3" action="$4" shortcut="$5"
    local enabled actual_key actual_flags reason
    pending "$id" && return 0
    read -r enabled actual_key actual_flags <<< "$(awk -v id="$id" '$1 == id {print $2, $3, $4; exit}' <<< "$DUMP")"
    if [[ -z "$enabled" ]]; then
      reason="shortcut not found"
    elif [[ "$enabled" != 1 ]]; then
      if [[ "$id" == 240 || "$id" == 241 ]]; then
        echo "  INFO  $action is disabled. Option+${action##* } will not tile windows."
        echo "        Leave it off or set $action to $shortcut in Keyboard Shortcuts."
        return
      fi
      reason="is disabled"
    elif [[ "$actual_key" == "$key" && "$actual_flags" == "$flags" ]]; then
      ok "$action is bound to $shortcut"
      return
    elif [[ "$actual_flags" == 0x840000 && "$actual_key" == "$key" && ( "$id" == 240 || "$id" == 241 ) ]]; then
      reason="uses Control+${action##* } (conflicts with terminal arrows)"
    else
      reason="has key code $actual_key and modifiers $actual_flags"
    fi
    warn "$action $reason" "in Keyboard Shortcuts, set $action to $shortcut"
  }
  check_desktop_action 36 103 0x800000 "Mission Control > Show Desktop" "F11"
  check_desktop_action 64 49 0x100000 "Spotlight > Show Spotlight search" "Command+Space"

  check_desktop_action 240 123 0x9c0000 "Windows > Halves > Left" "Control+Option+Command+Left"
  check_desktop_action 241 124 0x9c0000 "Windows > Halves > Right" "Control+Option+Command+Right"
  check_desktop_action 237 3 0x840000 "Windows > Fill" "Fn+Control+F"
  check_desktop_action 239 15 0x840000 "Windows > Return to Previous Size" "Fn+Control+R"
fi

echo
echo "[2/6] Modifier Keys at the macOS level"
# This layout remaps [1] through [5] in Karabiner. A macOS-level remap on
# top of that applies TWICE -- [1] becomes Command (macOS), then Karabiner
# rotates it again to Option -- and both configs look correct in isolation,
# which makes it painful to diagnose.
#
# A custom setup is legitimate: you may deliberately prefer doing the rotation
# in System Settings and stripping it from karabiner.json. So these are
# warnings, not failures. The point is that you know it is there.
#
# Storage varies across macOS versions and keyboard types. The persisted check
# below inspects modifiermapping keys inside every ByHost plist rather than
# assuming the mapping appears in a plist filename.

KARABINER_ROT=0
EXPECTED_ROT=5
# Passthrough distinguishes a physical Right Control from Right Option.
if [[ "$PROFILE" == *" (except UTM)" ]]; then EXPECTED_ROT=6; fi
if [[ -f "$LIVE" ]] && [[ -x "$PROFILE_MANAGER" ]]; then
  KARABINER_ROT="$("$PROFILE_MANAGER" rotation "$PROFILE" 2>/dev/null)"
  KARABINER_ROT="${KARABINER_ROT:-0}"
fi

MACOS_REMAP=0
HID="$(hidutil property --get "UserKeyMapping" 2>/dev/null)"
if [[ -n "$HID" && "$HID" != "(null)" ]]; then
  MACOS_REMAP=1
  warn "a hidutil-level key remapping is active" \
       "clear it with hidutil, or keep it if it is deliberate"
else
  ok "no hidutil-level key remapping"
fi
PERSISTED_REMAPS=""
STALE_REMAPS=""
ACTIVE_HANDLER_IDS="$(ioreg -l -w0 2>/dev/null \
  | awk -F'= ' '/"alt_handler_id" = [0-9]+/ {print $2}' \
  | sort -u)"
while IFS= read -r plist; do
  while IFS= read -r mapping_key; do
    if /usr/libexec/PlistBuddy -c "Print :$mapping_key" "$plist" 2>/dev/null \
       | awk '
           /Dict \{/ {src = dst = ""}
           /HIDKeyboardModifierMappingSrc =/ {src = $3}
           /HIDKeyboardModifierMappingDst =/ {dst = $3}
           /^[[:space:]]*}/ {
             if (src != "" && dst != "" && src != dst) different = 1
           }
           END {exit !different}
         '; then
      # alt_handler_id values are assigned to currently attached HID handlers.
      # System Settings can leave old entries behind after a keyboard is
      # disconnected; those cannot affect input and Restore Defaults cannot
      # remove them because the keyboard no longer appears in the dropdown.
      if [[ "$mapping_key" == *alt_handler_id-* ]] \
         && ! grep -qxF "${mapping_key##*-}" <<< "$ACTIVE_HANDLER_IDS"; then
        STALE_REMAPS+="${STALE_REMAPS:+, }$mapping_key"
      else
        PERSISTED_REMAPS+="${PERSISTED_REMAPS:+, }$mapping_key"
      fi
    fi
  done < <(plutil -p "$plist" 2>/dev/null \
            | sed -n 's/^  "\(com\.apple\.keyboard\.modifiermapping\.[^"]*\)" =>.*/\1/p')
done < <(find "$HOME/Library/Preferences/ByHost" -type f -name '*.plist' 2>/dev/null)

if [[ -n "$PERSISTED_REMAPS" ]]; then
  MACOS_REMAP=1
  warn "per-keyboard Modifier Keys remapping is persisted: $PERSISTED_REMAPS" \
       "Keyboard Shortcuts > Modifier Keys > Restore Defaults, for EVERY keyboard in the dropdown (including disconnected keyboards)"
else
  if [[ -n "$STALE_REMAPS" ]]; then
    ok "no active per-keyboard Modifier Keys remap (ignored stale: $STALE_REMAPS)"
  else
    ok "no per-keyboard Modifier Keys remap detected (best-effort on macOS 26+)"
  fi
fi

if [[ "$MACOS_REMAP" == "1" && "$KARABINER_ROT" != "0" ]]; then
  warn "macOS modifier remapping and Karabiner rotation were both found" \
       "on an affected keyboard they compose, rotating [1] twice. Restore defaults for every keyboard unless this is deliberate"
elif [[ "$MACOS_REMAP" == "1" ]]; then
  warn "the rotation looks like it is done at the macOS level, not in Karabiner" \
       "supported, but not what this repo ships. The rules assume [1]=Command, [2]/[5]=Control, [3]/[4]=Option"
elif [[ "$KARABINER_ROT" == "$EXPECTED_ROT" ]]; then
  ok "the five-position remapping is done in Karabiner only, as intended"
elif [[ "$KARABINER_ROT" == "0" ]]; then
  warn "no modifier rotation found in either place" \
       "without it [1] is still Control and almost nothing in this layout works"
else
  warn "Karabiner has $KARABINER_ROT modifier remappings, expected $EXPECTED_ROT" \
       "a partial rotation behaves unpredictably"
fi
echo
diagnose() {
  local data status message hint
  if ! data="$("$HERE/scripts/diagnose-bindings" "$@" 2>&1)"; then
    warn "Could not complete the $1 diagnostic" "$data"
    return
  fi
  while IFS=$'\t' read -r status message hint; do
    case "$status" in
      PASS) ok "$message" ;;
      WARN) warn "$message" "$hint" ;;
      INFO) printf '  INFO  %s%s\n' "$message" "${hint:+ — $hint}" ;;
    esac
  done <<< "$data"
}
echo "[3/6] Karabiner-Elements"
CLI="/Applications/Karabiner-Elements.app/Contents/Helpers/karabiner_cli"
if [[ ! -x "$CLI" ]]; then
  # Older releases installed the CLI outside the app bundle.
  CLI="/Library/Application Support/org.pqrs/Karabiner-Elements/bin/karabiner_cli"
fi
if [[ ! -x "$CLI" ]]; then
  bad "Karabiner-Elements is not installed" "https://karabiner-elements.pqrs.org"
else
  # Dots are part of the variable name, not a plist key path.
  standard_keys="$("$CLI" --list-system-variables 2>/dev/null |
    python3 -c 'import json, sys; print(json.load(sys.stdin)["system.use_fkeys_as_standard_function_keys"])' 2>/dev/null || true)"
  case "$standard_keys" in
    True) ok "Standard function keys are on. Use F1–F12 without Globe for function shortcuts" ;;
    False) ok "Media keys are on. Hold Globe (Fn) for function shortcuts" ;;
    *) warn "Could not read the function-key setting" "check Karabiner-Elements 15.2.3+ and Keyboard Shortcuts > Function Keys" ;;
  esac
  # Older CLI versions and non-desktop sessions may lack setup guidance.
  setup="$("$CLI" --show-settings-window-guidance 2>/dev/null |
    plutil -extract current_setup raw -o - - 2>/dev/null || true)"
  # The console server can run before macOS allows the virtual keyboard.
  if systemextensionsctl list 2>/dev/null | grep -F 'org.pqrs.Karabiner-DriverKit-VirtualHIDDevice' | grep -Fq 'waiting for user'; then
    bad "Karabiner virtual keyboard driver is waiting for approval" \
        "enable it in System Settings > General > Login Items & Extensions > Driver Extensions"
  elif [[ "$setup" == "accessibility" ]]; then
    bad "Karabiner needs Accessibility permission" \
        "enable Karabiner-Elements in System Settings > Privacy & Security > Accessibility"
  elif pgrep -qf 'karabiner_console_user_server|Karabiner-Console-User-Server'; then
    ok "Karabiner console user server running"
  else
    bad "Karabiner console user server is not running" \
        "grant Input Monitoring and enable the driver extension"
  fi
  cur="$("$CLI" --show-current-profile-name 2>/dev/null)"
  if [[ "$cur" == "$PROFILE" ]]; then
    ok "active profile is '$PROFILE'"
  else
    printf -v select_cmd '%q --select-profile %q' "$CLI" "$PROFILE"
    warn "active profile is '$cur'" "to switch to '$PROFILE', run $select_cmd"
  fi
fi
if [[ -f "$LIVE" ]] && [[ -x "$PROFILE_MANAGER" ]]; then
  diagnose profiles "$PROFILE" ${APPS[@]+"${APPS[@]}"}
  if REPOSITORY_STATUS="$("$PROFILE_MANAGER" repository-check "$PROFILE" 2>&1)"; then
    IFS=$'\t' read -r rot nrules <<< "$REPOSITORY_STATUS"
    ok "profile '$PROFILE' matches the repository and local options ($rot modifier mappings, $nrules rules)"
  else
    printf -v base_name '%q' "${PROFILE% (except UTM)}"
    bad "$REPOSITORY_STATUS" "run ./install-karabiner-config.sh --preview $base_name and review local edits before upgrading"
  fi
else
  warn "could not inspect the live Karabiner config" "is $LIVE valid JSON and is $PROFILE_MANAGER executable?"
fi

if [[ ! -x "$PROFILE_MANAGER" ]]; then
  warn "Karabiner profile ownership manager is missing" \
       "expected executable at $PROFILE_MANAGER"
elif PROFILE_STATUS="$("$PROFILE_MANAGER" check "$PROFILE" 2>&1)"; then
  ok "$PROFILE_STATUS"
else
  warn "$PROFILE_STATUS" "run ./install-karabiner-config.sh to establish safe uninstall ownership"
fi

echo
echo "[4/6] AppKit key bindings"
APPKIT_BINDINGS="$HERE/scripts/manage-appkit-keybindings"
if [[ ! -x "$APPKIT_BINDINGS" ]]; then
  warn "AppKit key-binding manager is missing" \
       "expected executable at $APPKIT_BINDINGS"
elif APPKIT_STATUS="$("$APPKIT_BINDINGS" check 2>&1)"; then
  ok "$APPKIT_STATUS"
else
  warn "$APPKIT_STATUS" "run ./install-karabiner-config.sh"
fi

echo
echo "[5/6] Shell key bindings"
if [[ -f "$HOME/.config/linux-keyboard-for-macos/shell-bindings.json" ]]; then
  if shell_status="$("$HERE/scripts/manage-shell-bindings" check 2>&1)"; then
    ok "$shell_status"
  else
    bad "$shell_status" "review startup overrides and run ./scripts/manage-shell-bindings preview to see which managed files need refreshing"
  fi
fi
diagnose shells

echo
echo "[6/6] VS Code and VSCodium"
# These are apps Karabiner cannot fully handle: it only sees which app is
# frontmost, not whether focus is in the editor or the integrated terminal, and
# those need opposite behaviour for the same keys. So VS Code carries its own
# bindings, scoped with "when" clauses. vscode-keybindings.json in this repo is
# the reference copy.
EDITOR_MANAGER="$HERE/scripts/manage-editor-keybindings"

check_code_bindings() {
  local label="$1" config="$2" audit_output n MISSING leak
  if [[ ! -d "${config%/*}" ]]; then
    echo "  INFO  No $label user directory detected. Skipping editor checks."
    return
  elif [[ ! -f "$config" ]]; then
    warn "no $label keybindings.json" \
         "run ./scripts/manage-editor-keybindings install (skip if you do not use $label)"
    return
  elif [[ ! -x "$EDITOR_MANAGER" ]]; then
    warn "editor key-binding manager is missing" "expected executable at $EDITOR_MANAGER"
    return
  elif ! audit_output="$("$EDITOR_MANAGER" audit "$config" 2>&1)"; then
    bad "$label keybindings.json does not parse" "$audit_output"
    return
  fi

  n="$(awk -F'\t' '$1 == "COUNT" {print $2}' <<< "$audit_output")"
  ok "$label keybindings.json is valid ($n bindings)"

  # Expectations are DERIVED from vscode-keybindings.json rather than duplicated
  # here, so adding a binding to the reference automatically extends this check.
  MISSING="$(awk -F'\t' '$1 == "MISSING" {print $2}' <<< "$audit_output")"
  if [[ -z "$MISSING" ]]; then
    ok "$label has all bindings from the reference config"
  else
    while IFS= read -r line; do
      [[ -n "$line" ]] && printf '        missing: %s\n' "$line"
    done <<< "$MISSING"
    bad "$label is missing some reference bindings (listed above)" \
        "run ./scripts/manage-editor-keybindings install"
  fi

  local conflicts
  conflicts="$(awk -F'\t' '$1 == "CONFLICT" {printf "%s%s", separator, $2; separator=", "}' <<< "$audit_output")"
  if [[ -n "$conflicts" ]]; then
    warn "$label has overlapping custom bindings for $conflicts" \
         "review the order and when clauses in $config"
  fi

  # A binding with no "when" applies in the terminal too, which would break
  # SIGINT and friends.
  leak="$(awk -F'\t' '$1 == "LEAK" {printf "%s%s", separator, $2; separator=", "}' <<< "$audit_output")"
  if [[ -z "$leak" ]]; then
    ok "$label bindings are scoped (none leak into the terminal)"
  else
    bad "unscoped $label bindings: $leak" \
        'add a "when" clause, e.g. "editorTextFocus", or they will also fire in the terminal'
  fi
}

check_code_bindings "VS Code" \
  "$HOME/Library/Application Support/Code/User/keybindings.json"
check_code_bindings "VSCodium" \
  "$HOME/Library/Application Support/VSCodium/User/keybindings.json"

if [[ -x "$EDITOR_MANAGER" ]]; then
  if editor_status="$("$EDITOR_MANAGER" check 2>&1)"; then
    if [[ "$editor_status" == "No VS Code"* ]]; then
      echo "  INFO  No managed editors to check."
    else
      ok "$editor_status"
    fi
  else
    warn "$editor_status" \
         "run ./install-karabiner-config.sh to adopt them safely"
  fi
fi

echo
printf '=== %d passed, %d warnings, %d failures ===\n' "$PASS" "$WARN" "$FAIL"
if [[ $FAIL -gt 0 ]]; then
  cat <<'EOM'

Review each FAIL above before changing settings. Restore Defaults in
Keyboard Shortcuts resets every pane, including unrelated shortcuts.
EOM
fi
echo
exit $(( FAIL > 0 ? 1 : 0 ))
