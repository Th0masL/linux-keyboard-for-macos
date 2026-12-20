# shellcheck shell=bash

# Optional xterm sequences for Apple Terminal.
if [ -n "${BASH_VERSION:-}" ] && [ "${TERM_PROGRAM:-}" = Apple_Terminal ]; then
  case $- in
    *i*)
      bind '"\e\C-?": unix-word-rubout'
      bind '"\e[3;5~": kill-word'
      bind '"\e[1;5H": beginning-of-line'
      bind '"\e[1;5F": end-of-line'
      ;;
  esac
fi
