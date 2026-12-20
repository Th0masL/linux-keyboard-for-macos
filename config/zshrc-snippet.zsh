# Source after your interactive shell framework. Keep the existing editing mode.
if [[ -o interactive ]]; then
  # Scope Readline-style word boundaries to these shortcuts only.
  autoload -Uz backward-word-match forward-word-match kill-word-match backward-kill-word-match
  zle -N linux-keyboard-backward-word backward-word-match
  zle -N linux-keyboard-forward-word forward-word-match
  zle -N linux-keyboard-kill-word kill-word-match
  zle -N linux-keyboard-backward-kill-word backward-kill-word-match
  zstyle ':zle:linux-keyboard-backward-kill-word' word-style whitespace
  zstyle ':zle:linux-keyboard-*' word-style standard
  zstyle ':zle:linux-keyboard-*' word-chars ''
  zstyle ':zle:linux-keyboard-*' skip-whitespace-first true

  bindkey '^[[1;5A' history-beginning-search-backward
  bindkey '^[[1;5B' history-beginning-search-forward
  bindkey '^[[1;5C' linux-keyboard-forward-word
  bindkey '^[[1;5D' linux-keyboard-backward-word
  bindkey '^[b' linux-keyboard-backward-word
  bindkey '^[f' linux-keyboard-forward-word
  bindkey '^U' backward-kill-line
  bindkey '^K' kill-line
  bindkey '^W' linux-keyboard-backward-kill-word
  bindkey '^[d' linux-keyboard-kill-word
  bindkey '^[[3~' delete-char
  bindkey '^A' beginning-of-line
  bindkey '^[OH' beginning-of-line
  bindkey '^[[H' beginning-of-line
  bindkey '^[[1~' beginning-of-line
  bindkey '^E' end-of-line
  bindkey '^[OF' end-of-line
  bindkey '^[[F' end-of-line
  bindkey '^[[4~' end-of-line
  bindkey '^L' clear-screen
  bindkey '^R' history-incremental-search-backward
fi
