
# Optional xterm sequences for the selected terminal applications.
if [[ -o interactive ]]; then
  bindkey '^[^?' linux-keyboard-backward-kill-word
  bindkey '^[[3;5~' linux-keyboard-kill-word
  bindkey '^[[1;5H' beginning-of-line
  bindkey '^[[1;5F' end-of-line
fi
