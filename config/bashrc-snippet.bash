# Shell-only bindings. The guard also works in a shared login profile.
if [ -n "${BASH_VERSION:-}" ]; then
  case $- in
    *i*)
      bind '"\e[1;5A": history-search-backward'
      bind '"\e[1;5B": history-search-forward'
      bind '"\e[1;5C": forward-word'
      bind '"\e[1;5D": backward-word'
      bind '"\eb": backward-word'
      bind '"\ef": forward-word'
      bind '"\C-u": unix-line-discard'
      bind '"\C-k": kill-line'
      bind '"\C-w": unix-word-rubout'
      bind '"\ed": kill-word'
      bind '"\e[3~": delete-char'
      bind '"\C-a": beginning-of-line'
      bind '"\eOH": beginning-of-line'
      bind '"\e[H": beginning-of-line'
      bind '"\e[1~": beginning-of-line'
      bind '"\C-e": end-of-line'
      bind '"\eOF": end-of-line'
      bind '"\e[F": end-of-line'
      bind '"\e[4~": end-of-line'
      bind '"\C-l": clear-screen'
      bind '"\C-r": reverse-search-history'
      ;;
  esac
fi
