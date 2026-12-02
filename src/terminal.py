"""Konsole colour scheme + profile, and the Oh-My-Zsh prompt theme.

The prompt reproduces the layout and behaviour of oh-my-zsh's "fino-time"
theme (MIT licensed) - two-line box-drawing prompt with user, host, path,
git status, ruby/virtualenv info, date and time - using the CyberDeck colours.
"""
import os

from palettes import hex_to_rgb, mix, lighten

KONSOLE_PALETTE = {
    "hud": {
        "black": ("#1c2633", "#4e5f6a"), "red": ("#ff4f4a", "#ff8178"), "green": ("#39ff88", "#8affb9"),
        "yellow": ("#f3e600", "#fff36b"), "blue": ("#3d8bff", "#7fb2ff"), "magenta": ("#c77dff", "#ddb0ff"),
        "cyan": ("#3ce8f0", "#9af7fa"), "white": ("#c8d6dc", "#ffffff"),
    },
    "volt": {
        "black": ("#2b1b48", "#5b4a7a"), "red": ("#ff2a6d", "#ff6f9b"), "green": ("#2bff9e", "#86ffc8"),
        "yellow": ("#fcee0a", "#fff57a"), "blue": ("#7b5cff", "#a796ff"), "magenta": ("#b23cff", "#d494ff"),
        "cyan": ("#05d9e8", "#7ef0f7"), "white": ("#d9d0ee", "#ffffff"),
    },
}

PROMPT_COLORS = {
    # fino-time role        HUD                        VOLT
    "frame":   {"hud": "#177a80", "volt": "#5a1f86"},
    "user":    {"hud": "#ff4f4a", "volt": "#ff2a6d"},
    "conn":    {"hud": "#4e5f6a", "volt": "#5b4a7a"},
    "host":    {"hud": "#3ce8f0", "volt": "#05d9e8"},
    "dir":     {"hud": "#f3e600", "volt": "#fcee0a"},
    "branch":  {"hud": "#e6eff2", "volt": "#d494ff"},
    "dirty":   {"hud": "#ff8f3d", "volt": "#ff2a6d"},
    "clean":   {"hud": "#39ff88", "volt": "#2bff9e"},
    "ruby":    {"hud": "#8fa4ae", "volt": "#a798c6"},
    "time":    {"hud": "#8fa4ae", "volt": "#a798c6"},
    "env":     {"hud": "#c77dff", "volt": "#05d9e8"},
    "char":    {"hud": "#ff4f4a", "volt": "#fcee0a"},
}


def _c(h):
    return ",".join(str(v) for v in hex_to_rgb(h))


def colorscheme(p, opacity=None):
    if opacity is None:
        opacity = p.get("konsole_opacity", 0.80)
    k = KONSOLE_PALETTE[p["key"]]
    order = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
    out = ["[Background]", "Color=%s" % _c(p["bg"]), "",
           "[BackgroundFaint]", "Color=%s" % _c(p["bg"]), "",
           "[BackgroundIntense]", "Color=%s" % _c(p["alt"]), ""]
    for i, name in enumerate(order):
        n, intense = k[name]
        out += ["[Color%d]" % i, "Color=%s" % _c(n), "",
                "[Color%dFaint]" % i, "Color=%s" % _c(mix(n, p["bg"], 0.45)), "",
                "[Color%dIntense]" % i, "Color=%s" % _c(intense), ""]
    out += ["[Foreground]", "Color=%s" % _c(p["text"]), "",
            "[ForegroundFaint]", "Color=%s" % _c(p["text_dim"]), "",
            "[ForegroundIntense]", "Color=%s" % _c(lighten(p["text"], 0.5)), "",
            "[General]", "Anchor=0.5,0.5", "Blur=true", "ColorRandomization=false",
            "Description=%s" % p["name"], "FillStyle=Tile", "Opacity=%.2f" % opacity,
            "Wallpaper=", "WallpaperFlipType=NoFlip", "WallpaperOpacity=1", ""]
    return "\n".join(out)


def profile(p, zsh_path="/usr/bin/zsh", font="Hack,11,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"):
    return "\n".join([
        "[Appearance]",
        "ColorScheme=%s" % p["slug"],
        "Font=%s" % font,
        "UseFontLineChararacters=true",
        "",
        "[Cursor Options]",
        "CursorShape=0",
        "CustomCursorColor=%s" % _c(p["primary"]),
        "CustomCursorTextColor=%s" % _c(p["void"]),
        "UseCustomCursorColor=true",
        "",
        "[General]",
        "Command=%s" % zsh_path,
        "Name=%s" % p["name"],
        "Parent=FALLBACK/",
        "TerminalCenter=false",
        "TerminalMargin=10",
        "",
        "[Scrolling]",
        "HistoryMode=1",
        "HistorySize=10000",
        "ScrollBarPosition=2",
        "",
        "[Terminal Features]",
        "BlinkingCursorEnabled=true",
        "",
    ])


ZSH_TEMPLATE = r"""# @@NAME@@ - Oh My Zsh prompt theme (CyberDeck project)
#
# Layout and behaviour reproduce oh-my-zsh's "fino-time" theme (MIT licence,
# https://github.com/ohmyzsh/ohmyzsh/wiki/Themes#fino-time):
#
#   ╭─user at host in ~/path on branch ✘✘✘ using ‹ruby› yy-mm-dd - hh:mm:ss
#   ╰─(venv) ⠠⠵
#
# Colours use the @@NAME@@ palette (24-bit).  On terminals without truecolor
# support zsh/nearcolor maps them to the closest 256-colour entry.
# Set your machine's display name in ~/.box-name if you like.

[[ "$COLORTERM" == (24bit|truecolor) ]] || zmodload zsh/nearcolor 2>/dev/null

typeset -g CYBERDECK_C_FRAME='@@frame@@'
typeset -g CYBERDECK_C_USER='@@user@@'
typeset -g CYBERDECK_C_CONN='@@conn@@'
typeset -g CYBERDECK_C_HOST='@@host@@'
typeset -g CYBERDECK_C_DIR='@@dir@@'
typeset -g CYBERDECK_C_BRANCH='@@branch@@'
typeset -g CYBERDECK_C_DIRTY='@@dirty@@'
typeset -g CYBERDECK_C_CLEAN='@@clean@@'
typeset -g CYBERDECK_C_RUBY='@@ruby@@'
typeset -g CYBERDECK_C_TIME='@@time@@'
typeset -g CYBERDECK_C_ENV='@@env@@'
typeset -g CYBERDECK_C_CHAR='@@char@@'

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
"""


def zsh_theme(p):
    t = ZSH_TEMPLATE.replace("@@NAME@@", p["name"])
    for role, cols in PROMPT_COLORS.items():
        t = t.replace("@@%s@@" % role, cols[p["key"]])
    return t


def build(p, outdir):
    kdir = os.path.join(outdir, "konsole")
    zdir = os.path.join(outdir, "zsh")
    os.makedirs(kdir, exist_ok=True)
    os.makedirs(zdir, exist_ok=True)
    with open(os.path.join(kdir, p["slug"] + ".colorscheme"), "w") as fh:
        fh.write(colorscheme(p))
    with open(os.path.join(kdir, p["slug"] + ".profile"), "w") as fh:
        fh.write(profile(p))
    with open(os.path.join(zdir, p["lower"] + ".zsh-theme"), "w", encoding="utf-8") as fh:
        fh.write(zsh_theme(p))
