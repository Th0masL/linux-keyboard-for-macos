# shellcheck shell=bash

# Optional xterm sequences for the selected terminal applications.
if [ -n "${BASH_VERSION:-}" ]; then
  case $- in
    *i*)
      bind '"\e\C-?": unix-word-rubout'
      bind '"\e[3;5~": kill-word'
      bind '"\e[1;5H": beginning-of-line'
      bind '"\e[1;5F": end-of-line'
      ;;
  esac
fi
