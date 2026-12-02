# CyberDeck Volt - Oh My Zsh prompt theme (CyberDeck project)
#
# Layout and behaviour reproduce oh-my-zsh's "fino-time" theme (MIT licence,
# https://github.com/ohmyzsh/ohmyzsh/wiki/Themes#fino-time):
#
#   ╭─user at host in ~/path on branch ✘✘✘ using ‹ruby› yy-mm-dd - hh:mm:ss
#   ╰─(venv) ⠠⠵
#
# Colours use the CyberDeck Volt palette (24-bit).  On terminals without truecolor
# support zsh/nearcolor maps them to the closest 256-colour entry.
# Set your machine's display name in ~/.box-name if you like.

[[ "$COLORTERM" == (24bit|truecolor) ]] || zmodload zsh/nearcolor 2>/dev/null

typeset -g CYBERDECK_C_FRAME='#5a1f86'
typeset -g CYBERDECK_C_USER='#ff2a6d'
typeset -g CYBERDECK_C_CONN='#5b4a7a'
typeset -g CYBERDECK_C_HOST='#05d9e8'
typeset -g CYBERDECK_C_DIR='#fcee0a'
typeset -g CYBERDECK_C_BRANCH='#d494ff'
typeset -g CYBERDECK_C_DIRTY='#ff2a6d'
typeset -g CYBERDECK_C_CLEAN='#2bff9e'
typeset -g CYBERDECK_C_RUBY='#a798c6'
typeset -g CYBERDECK_C_TIME='#a798c6'
typeset -g CYBERDECK_C_ENV='#05d9e8'
typeset -g CYBERDECK_C_CHAR='#fcee0a'

function cyberdeck_virtualenv_info {
  [[ -n "$CONDA_DEFAULT_ENV" ]] && echo "($CONDA_DEFAULT_ENV) "
  [[ -n "$VIRTUAL_ENV" ]] && echo "(${VIRTUAL_ENV:t}) "
}

function cyberdeck_prompt_char {
  git branch >/dev/null 2>/dev/null && echo '⠠⠵' && return
  echo '○'
}

function cyberdeck_box_name {
  local box="${SHORT_HOST:-$HOST}"
  [[ -f ~/.box-name ]] && box="$(< ~/.box-name)"
  echo "${box:gs/%/%%}"
}

PROMPT="%F{$CYBERDECK_C_FRAME}╭─%f%F{$CYBERDECK_C_USER}%n%f %F{$CYBERDECK_C_CONN}at%f %F{$CYBERDECK_C_HOST}$(cyberdeck_box_name)%f %F{$CYBERDECK_C_CONN}in%f %B%F{$CYBERDECK_C_DIR}%~%f%b\$(git_prompt_info)\$(ruby_prompt_info) %F{$CYBERDECK_C_TIME}%D - %*%f
%F{$CYBERDECK_C_FRAME}╰─%f%F{$CYBERDECK_C_ENV}\$(cyberdeck_virtualenv_info)%f%F{$CYBERDECK_C_CHAR}\$(cyberdeck_prompt_char)%f "

ZSH_THEME_GIT_PROMPT_PREFIX=" %F{$CYBERDECK_C_CONN}on%f %F{$CYBERDECK_C_BRANCH}"
ZSH_THEME_GIT_PROMPT_SUFFIX="%f"
ZSH_THEME_GIT_PROMPT_DIRTY="%F{$CYBERDECK_C_DIRTY}✘✘✘%f"
ZSH_THEME_GIT_PROMPT_CLEAN="%F{$CYBERDECK_C_CLEAN}✔%f"
ZSH_THEME_RUBY_PROMPT_PREFIX=" %F{$CYBERDECK_C_CONN}using%f%F{$CYBERDECK_C_RUBY} ‹"
ZSH_THEME_RUBY_PROMPT_SUFFIX="›%f"
