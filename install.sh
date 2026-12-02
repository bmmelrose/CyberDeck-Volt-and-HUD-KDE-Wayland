#!/usr/bin/env bash
# ============================================================================
#  CyberDeck KDE  -  installer / uninstaller
#  Two cyberpunk themes for KDE Plasma 6 (Wayland):  HUD  and  VOLT
#
#  Run ./install.sh            for the interactive menu
#      ./install.sh --help     for all options
# ============================================================================
set -Eeuo pipefail

VERSION="1.0.0"
USER="${USER:-$(id -un)}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
T="$REPO/themes"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
STATE_DIR="$DATA/cyberdeck"
STATE="$STATE_DIR/state.env"
KEYS="$STATE_DIR/saved-keys.tsv"
MANIFEST="$STATE_DIR/manifest.txt"
OVERRIDES="$STATE_DIR/desktop-overrides.txt"
BACKUP_ROOT="$STATE_DIR/backup"
BUILD_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/cyberdeck/build"
SDDM_THEMES="/usr/share/sddm/themes"
SDDM_CONF="/etc/sddm.conf.d/kde_settings.conf"
UNSET="__CYBERDECK_UNSET__"
SEP=$'\x1f'      # field separator of the saved-keys file (never appears in values)
FONT_BASE="https://raw.githubusercontent.com/google/fonts/main/ofl"
OMZ_INSTALLER="https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh"

THEME=""            # hud | volt
DRY_RUN=0
ASSUME_YES=0
APPLY=1
BUTTONS=""          # titlebar buttons: left (close, maximize, minimize) | right (keep yours); remembered
COMPONENTS=()
ACTION=""
RUN_STAMP="$(date +%Y%m%d-%H%M%S)"

ALL_COMPONENTS=(kvantum fonts colors plasma aurorae icons cursors wallpaper global konsole zsh effects sddm)
OPTIONAL_COMPONENTS=(layout effects-extra)

# ---------------------------------------------------------------- output ----
if [[ -t 1 ]]; then
    C_R=$'\e[38;2;255;79;74m'; C_C=$'\e[38;2;60;232;240m'; C_Y=$'\e[38;2;243;230;0m'
    C_D=$'\e[38;2;143;164;174m'; C_B=$'\e[1m'; C_0=$'\e[0m'
else
    C_R=""; C_C=""; C_Y=""; C_D=""; C_B=""; C_0=""
fi
info() { printf '%s::%s %s\n' "$C_C" "$C_0" "$*"; }
ok()   { printf '%s[ OK ]%s %s\n' "$C_C" "$C_0" "$*"; }
warn() { printf '%s[WARN]%s %s\n' "$C_Y" "$C_0" "$*" >&2; }
err()  { printf '%s[FAIL]%s %s\n' "$C_R" "$C_0" "$*" >&2; }
step() { printf '\n%s%s// %s%s\n' "$C_B" "$C_R" "$*" "$C_0"; }
die()  { err "$*"; exit 1; }

trap 'err "unexpected error on line $LINENO (command: $BASH_COMMAND)"' ERR

banner() {
    printf '%s' "$C_R"
    cat <<'EOF'
   ______      __              ____            __
  / ____/_  __/ /_  ___  _____/ __ \___  _____/ /__
 / /   / / / / __ \/ _ \/ ___/ / / / _ \/ ___/ //_/
/ /___/ /_/ / /_/ /  __/ /  / /_/ /  __/ /__/ ,<
\____/\__, /_.___/\___/_/  /_____/\___/\___/_/|_|
     /____/
EOF
    printf '%s  KDE Plasma 6 cyberpunk themes  //  HUD + VOLT  //  v%s%s\n\n' "$C_C" "$VERSION" "$C_0"
}

usage() {
    cat <<EOF
Usage: ./install.sh [ACTION] [--theme hud|volt] [COMPONENT FLAGS] [OPTIONS]

Actions
  (none)               interactive menu
  --all                complete install (every component below except the
                       optional ones; you are asked about those)
  --uninstall          remove CyberDeck and restore your previous settings
  --status             show what is installed / applied
  --list               list components

Theme
  --theme hud          HUD   - dark glass, coral-red + cyan (in-game HUD look)
  --theme volt         VOLT  - electric yellow + violet (key-art look)

Components (combine freely)
  --kvantum            check / install Kvantum and apply the Kvantum theme
  --fonts              download open-licence fonts (Orbitron, Rajdhani, Share Tech Mono)
  --colors             KDE colour scheme
  --plasma             Plasma style (panels, popups, widgets)
  --aurorae            window decoration (titlebar buttons go to the LEFT: close, maximize,
                       minimize - use --buttons right to keep your current button layout)
  --icons              icon theme (+ icons generated for any other installed app)
  --cursors            cursor theme
  --wallpaper          wallpapers (desktop + lock screen)
  --global             global theme + boot splash screen
  --konsole            blurred translucent Konsole profile (default profile)
  --zsh                zsh + Oh My Zsh (installed if missing) + fino-time style prompt,
                       sets zsh as your login shell
  --effects            Dr460nized-style KWin effects (blur, wobbly, magic lamp, glide, cube...)
  --sddm               SDDM login theme (needs sudo)
  --layout             OPTIONAL: Dr460nized-style panel layout (top bar + floating dock).
                       Replaces your current panels (they are backed up).
  --effects-extra      OPTIONAL: build + install Better Blur DX and KDE Rounded Corners
                       from source (needs sudo and ~300 MB of build dependencies)

Options
  --buttons left|right titlebar buttons on the left (default) or leave them as they are
  --no-apply           only install files, do not change any setting
  --dry-run            print what would happen, change nothing
  -y, --yes            do not ask questions (optional components stay off
                       unless requested explicitly)
  -h, --help           this help
EOF
}

# --------------------------------------------------------------- helpers ----
run() {
    if (( DRY_RUN )); then
        printf '%s   [dry-run]%s %s\n' "$C_D" "$C_0" "$*"
    else
        "$@"
    fi
}

ask() {  # ask "question" default(y/n)
    local q="$1" def="${2:-n}" a
    if (( ASSUME_YES )); then [[ "$def" == y ]]; return; fi
    local hint="[y/N]"; [[ "$def" == y ]] && hint="[Y/n]"
    read -r -p "$(printf '%s?? %s %s %s' "$C_Y" "$q" "$hint" "$C_0")" a || a=""
    a="${a:-$def}"
    [[ "$a" =~ ^[Yy] ]]
}

have() { command -v "$1" >/dev/null 2>&1; }
# Login shell from the passwd database. Never fails: falls back to $SHELL when
# the account cannot be looked up (getent errors under set -e / pipefail).
login_shell() {
    local s
    s="$(getent passwd "$USER" 2>/dev/null | cut -d: -f7 || true)"
    printf '%s\n' "${s:-${SHELL:-/bin/bash}}"
}

KW="kwriteconfig6"; KR="kreadconfig6"
have kwriteconfig6 || KW="kwriteconfig5"
have kreadconfig6 || KR="kreadconfig5"
QDBUS=""
for q in qdbus6 /usr/lib/qt6/bin/qdbus qdbus; do have "$q" && { QDBUS="$q"; break; }; done

sudo_run() {
    if (( DRY_RUN )); then
        printf '%s   [dry-run]%s sudo %s\n' "$C_D" "$C_0" "$*"
    else
        sudo "$@"
    fi
}

ensure_state() {
    (( DRY_RUN )) && return 0
    mkdir -p "$STATE_DIR" "$BACKUP_ROOT"
    touch "$STATE" "$KEYS" "$MANIFEST" "$OVERRIDES"
}

state_get() { [[ -f "$STATE" ]] && grep -E "^$1=" "$STATE" | tail -n1 | cut -d= -f2- || true; }
state_set() {
    (( DRY_RUN )) && return 0
    local tmp; tmp="$(mktemp)"
    grep -vE "^$1=" "$STATE" > "$tmp" 2>/dev/null || true
    printf '%s=%s\n' "$1" "$2" >> "$tmp"
    mv "$tmp" "$STATE"
}

track() {  # remember a path we created so --uninstall removes exactly that
    (( DRY_RUN )) && return 0
    grep -qxF "$1" "$MANIFEST" 2>/dev/null || printf '%s\n' "$1" >> "$MANIFEST"
}

backup_file() {  # snapshot a config file before the first change of this run
    local f="$1"
    [[ -f "$f" ]] || return 0
    (( DRY_RUN )) && return 0
    local dst="$BACKUP_ROOT/$RUN_STAMP${f}"
    [[ -f "$dst" ]] && return 0
    mkdir -p "$(dirname "$dst")"
    cp -L --preserve=mode,timestamps "$f" "$dst"
}

conf_path() {  # kwriteconfig file argument -> absolute path
    case "$1" in /*) printf '%s' "$1" ;; *) printf '%s/%s' "$CONF" "$1" ;; esac
}

# does the user's *own* file define this key?  kreadconfig6 cannot answer that:
# it always merges system defaults (/etc/xdg, kdedefaults, IncludeGlobals).
# Nested groups are passed as "a>b>c".
key_in_file() {
    local f="$1" hdr="" g
    IFS='>' read -r -a gs <<< "$2"
    for g in "${gs[@]}"; do hdr+="[$g]"; done
    [[ -r "$f" ]] || return 1
    awk -v hdr="$hdr" -v key="$3" '
        /^[[:space:]]*\[/ { h = $0; sub(/[[:space:]\r]+$/, "", h); insec = (h == hdr); next }
        insec {
            i = index($0, "=")
            if (i > 0) {
                k = substr($0, 1, i - 1); sub(/[[:space:]]+$/, "", k); sub(/\[\$[a-z]+\]$/, "", k)
                if (k == key) found = 1
            }
        }
        END { exit !found }' "$f"
}

# original value of a key as the user had it, or $UNSET when the user file
# does not define it.  The value itself is read through kreadconfig6 so KConfig
# escape sequences are decoded (and re-encoded correctly on restore).
read_key() {
    local f; f="$(conf_path "$1")"
    key_in_file "$f" "$2" "$3" || { printf '%s' "$UNSET"; return 0; }
    local args=() g
    IFS='>' read -r -a gs <<< "$2"
    for g in "${gs[@]}"; do args+=(--group "$g"); done
    "$KR" --file "$f" "${args[@]}" --key "$3" 2>/dev/null || true
}

# record the original value of a key once (for --uninstall) and snapshot the file
remember_key() {  # remember_key FILE GROUPS KEY [root]
    local file="$1" groups="$2" key="$3" tag=""
    [[ "${4:-}" == root ]] && tag="ROOT:"
    (( DRY_RUN )) && return 0
    if ! awk -F"$SEP" -v f="$tag$file" -v g="$groups" -v k="$key" '$1==f && $2==g && $3==k {found=1} END {exit !found}' "$KEYS" 2>/dev/null; then
        local old; old="$(read_key "$file" "$groups" "$key")"
        local existed=1; [[ "$old" == "$UNSET" ]] && { existed=0; old=""; }
        printf '%s\n' "$tag$file$SEP$groups$SEP$key$SEP$existed$SEP$old" >> "$KEYS"
    fi
    if [[ -n "$tag" ]]; then
        if [[ -f "$file" && ! -f "$BACKUP_ROOT/$RUN_STAMP$file" ]]; then
            mkdir -p "$BACKUP_ROOT/$RUN_STAMP$(dirname "$file")"
            sudo cat "$file" > "$BACKUP_ROOT/$RUN_STAMP$file"
        fi
    else
        backup_file "$(conf_path "$file")"
    fi
    return 0
}

group_args() {  # "a>b" -> --group a --group b   (prints one arg per line)
    local g
    IFS='>' read -r -a gs <<< "$1"
    for g in "${gs[@]}"; do printf -- '--group\n%s\n' "$g"; done
}

# write a key, saving the original value (once) for --uninstall
set_key() {
    local file="$1" groups="$2" key="$3" value="$4" args=()
    mapfile -t args < <(group_args "$groups")
    remember_key "$file" "$groups" "$key"
    run "$KW" --notify --file "$file" "${args[@]}" --key "$key" "$value"
}

# same for root-owned files (sddm)
set_key_root() {
    local file="$1" groups="$2" key="$3" value="$4" args=()
    mapfile -t args < <(group_args "$groups")
    remember_key "$file" "$groups" "$key" root
    sudo_run "$KW" --file "$file" "${args[@]}" --key "$key" "$value"
}

# Apply an appearance setting through Plasma's own tool so running apps are
# notified live (the tools skip the notification when the key already holds
# the value, so the key must NOT be written first).  Outside Plasma, or when
# the tool fails, the key is written directly.
apply_with_tool() {  # apply_with_tool FILE GROUPS KEY VALUE TOOL [TOOL ARGS...]
    local file="$1" groups="$2" key="$3" value="$4" args=(); shift 4
    mapfile -t args < <(group_args "$groups")
    remember_key "$file" "$groups" "$key"
    if in_plasma && [[ -n "${1:-}" ]] && { [[ -x "$1" ]] || have "$1"; }; then
        run "$@" >/dev/null 2>&1 || warn "$(basename "$1") failed - writing the setting directly"
    fi
    if (( DRY_RUN )) || [[ "$(read_key "$file" "$groups" "$key")" != "$value" ]]; then
        run "$KW" --notify --file "$file" "${args[@]}" --key "$key" "$value"
    fi
    return 0
}

changeicons_tool() {
    local c
    for c in /usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons /usr/libexec/plasma-changeicons /usr/lib/*/libexec/plasma-changeicons; do
        [[ -x "$c" ]] && { printf '%s' "$c"; return 0; }
    done
    return 0
}

# kdedefaults holds the defaults of the active global theme; startplasma
# rewrites it at login from LookAndFeelPackage.  Snapshot it once per install
# cycle so --uninstall can put the previous one back.
backup_kdedefaults() {
    (( DRY_RUN )) && return 0
    [[ -n "$(state_get KDEDEFAULTS_BACKUP)" ]] && return 0
    local b="$BACKUP_ROOT/$RUN_STAMP/kdedefaults"
    mkdir -p "$b"
    if [[ -d "$CONF/kdedefaults" ]]; then cp -a "$CONF/kdedefaults/." "$b/"; fi
    state_set KDEDEFAULTS_BACKUP "$b"
}

# panel layout + wallpaper live in these files; snapshot once per install cycle
backup_layout() {
    (( DRY_RUN )) && return 0
    [[ -n "$(state_get LAYOUT_BACKUP)" ]] && return 0
    local b="$BACKUP_ROOT/$RUN_STAMP/layout"
    mkdir -p "$b"
    cp -a "$CONF/plasma-org.kde.plasma.desktop-appletsrc" "$b/" 2>/dev/null || true
    cp -a "$CONF/plasmashellrc" "$b/" 2>/dev/null || true
    state_set LAYOUT_BACKUP "$b"
}

wait_for_plasmashell() {
    (( DRY_RUN )) && return 0
    local i
    for (( i = 0; i < 40; i++ )); do
        if pgrep -u "$USER" -x plasmashell >/dev/null 2>&1 && { [[ -z "$QDBUS" ]] || "$QDBUS" org.kde.plasmashell /PlasmaShell >/dev/null 2>&1; }; then
            sleep 1; return 0
        fi
        sleep 0.5
    done
    return 0
}

# all Image= values of image wallpapers in the desktop containments
appletsrc_images() {
    local f="$CONF/plasma-org.kde.plasma.desktop-appletsrc"
    [[ -r "$f" ]] || return 0
    awk '/^\[/ { insec = ($0 ~ /^\[Containments\]\[[0-9]+\]\[Wallpaper\]\[org\.kde\.image\]\[General\][[:space:]]*$/); next }
         insec && /^Image=/ { sub(/^Image=/, ""); print }' "$f"
}

install_dir() {  # install_dir SRC DST  (replaces DST, tracks it)
    local src="$1" dst="$2"
    [[ -d "$src" ]] || die "missing theme data: $src (run python3 src/build.py)"
    run mkdir -p "$(dirname "$dst")"
    [[ -e "$dst" ]] && run rm -rf "$dst"
    run cp -r "$src" "$dst"
    track "$dst"
}

install_file() {
    local src="$1" dst="$2"
    [[ -f "$src" ]] || die "missing theme data: $src"
    run mkdir -p "$(dirname "$dst")"
    run cp "$src" "$dst"
    track "$dst"
}

in_plasma() { [[ "${XDG_CURRENT_DESKTOP:-}" == *KDE* ]] && pgrep -u "$USER" -x plasmashell >/dev/null 2>&1; }

kwin_reconfigure() {
    (( APPLY )) || return 0
    if [[ -n "$QDBUS" ]]; then
        run "$QDBUS" org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
    else
        run dbus-send --session --type=method_call --dest=org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
    fi
}

apt_install() {  # apt_install pkg...
    local missing=() p
    for p in "$@"; do dpkg -s "$p" >/dev/null 2>&1 || missing+=("$p"); done
    (( ${#missing[@]} == 0 )) && return 0
    info "installing packages: ${missing[*]}"
    sudo_run apt-get update -qq
    sudo_run apt-get install -y "${missing[@]}"
}

pkg_available() { apt-cache policy "$1" 2>/dev/null | grep 'Candidate: [0-9]'>/dev/null; }

plasmashell_stop() {
    if systemctl --user is-active -q plasma-plasmashell.service 2>/dev/null; then
        run systemctl --user stop plasma-plasmashell.service || true
    else
        run kquitapp6 plasmashell >/dev/null 2>&1 || true
    fi
    (( DRY_RUN )) || sleep 2
    return 0
}

plasmashell_start() {
    if (( DRY_RUN )); then
        info "[dry-run] would restart plasmashell"
    elif systemctl --user cat plasma-plasmashell.service >/dev/null 2>&1; then
        systemctl --user start plasma-plasmashell.service || true
    else
        (setsid plasmashell >/dev/null 2>&1 &)
    fi
    return 0
}

# --------------------------------------------------------- theme variables ----
set_theme_vars() {
    case "$THEME" in
        hud)  NAME="CyberDeck HUD";  SLUG="CyberDeck-HUD";  LOWER="cyberdeck-hud";  LNF="org.cyberdeck.hud.desktop";  SCHEME="CyberDeckHUD";  PRIMARY="#ff4f4a" ;;
        volt) NAME="CyberDeck Volt"; SLUG="CyberDeck-Volt"; LOWER="cyberdeck-volt"; LNF="org.cyberdeck.volt.desktop"; SCHEME="CyberDeckVolt"; PRIMARY="#fcee0a" ;;
        *) die "unknown theme '$THEME' (use hud or volt)" ;;
    esac
}

choose_theme() {
    [[ -n "$THEME" ]] && return 0
    if (( ASSUME_YES )); then THEME="hud"; return 0; fi
    printf '\n  %s1)%s CyberDeck %sHUD%s   - dark glass, coral-red + cyan\n' "$C_C" "$C_0" "$C_R" "$C_0"
    printf '  %s2)%s CyberDeck %sVOLT%s  - electric yellow + violet\n\n' "$C_C" "$C_0" "$C_Y" "$C_0"
    local a; read -r -p "Select theme [1]: " a || a=1
    case "${a:-1}" in 2|v|volt) THEME="volt" ;; *) THEME="hud" ;; esac
}

# are all parts the global theme refers to installed (earlier runs + this run)?
lnf_parts_complete() {
    local c done_list=" $(state_get COMPONENTS) ${COMPONENTS[*]} "
    for c in kvantum colors plasma aurorae icons cursors; do
        [[ "$done_list" == *" $c "* ]] || return 1
    done
    return 0
}

# ============================================================ components ====
comp_kvantum() {
    step "Kvantum"
    if have kvantummanager || dpkg -s qt-style-kvantum >/dev/null 2>&1 || dpkg -s qt6-style-kvantum >/dev/null 2>&1; then
        ok "Kvantum is installed"
    else
        info "Kvantum not found - installing"
        if pkg_available qt-style-kvantum; then
            apt_install qt-style-kvantum
        else
            apt_install qt6-style-kvantum qt5-style-kvantum
        fi
        state_set KVANTUM_INSTALLED_BY_CYBERDECK 1
    fi
    install_dir "$T/kvantum/$SLUG" "$CONF/Kvantum/$SLUG"
    if (( APPLY )); then
        set_key "Kvantum/kvantum.kvconfig" "General" "theme" "$SLUG"
        set_key "kdeglobals" "KDE" "widgetStyle" "kvantum"
        ok "application style -> Kvantum ($SLUG). Already running apps pick it up after a restart."
    fi
}

comp_fonts() {
    step "Fonts (SIL Open Font License)"
    local fdir="$DATA/fonts/cyberdeck"
    local files=("orbitron/Orbitron%5Bwght%5D.ttf:Orbitron.ttf" "orbitron/OFL.txt:OFL-Orbitron.txt"
                 "rajdhani/Rajdhani-Regular.ttf:Rajdhani-Regular.ttf" "rajdhani/Rajdhani-Medium.ttf:Rajdhani-Medium.ttf"
                 "rajdhani/Rajdhani-SemiBold.ttf:Rajdhani-SemiBold.ttf" "rajdhani/Rajdhani-Bold.ttf:Rajdhani-Bold.ttf"
                 "rajdhani/OFL.txt:OFL-Rajdhani.txt"
                 "sharetechmono/ShareTechMono-Regular.ttf:ShareTechMono-Regular.ttf" "sharetechmono/OFL.txt:OFL-ShareTechMono.txt")
    have curl || apt_install curl
    run mkdir -p "$fdir"
    local spec src dst failed=0
    for spec in "${files[@]}"; do
        src="${spec%%:*}"; dst="${spec##*:}"
        if [[ -s "$fdir/$dst" ]]; then continue; fi
        if ! run curl -fsSL --retry 2 -m 60 -o "$fdir/$dst" "$FONT_BASE/$src"; then
            warn "could not download $src"; failed=1
        fi
    done
    track "$fdir"
    have fc-cache && run fc-cache -f "$fdir" >/dev/null 2>&1 || true
    (( failed )) && warn "some fonts are missing - themes fall back to Noto Sans / Hack" || ok "fonts installed in $fdir"
    if (( APPLY )) && (( ! failed )) && fc-list 2>/dev/null | grep -i rajdhani >/dev/null; then
        # window titles in the angular face (Aurorae uses the WM title font)
        set_key "kdeglobals" "WM" "activeFont" "Rajdhani SemiBold,12,-1,5,600,0,0,0,0,0,0,0,0,0,0,1"
        ok "window title font -> Rajdhani SemiBold"
    fi
}

comp_colors() {
    step "Colour scheme"
    install_file "$T/color-schemes/$SCHEME.colors" "$DATA/color-schemes/$SCHEME.colors"
    if (( APPLY )); then
        apply_with_tool "kdeglobals" "General" "ColorScheme" "$SCHEME" plasma-apply-colorscheme "$SCHEME"
        ok "colour scheme -> $SCHEME"
    fi
}

comp_plasma() {
    step "Plasma style"
    install_dir "$T/plasma/desktoptheme/$LOWER" "$DATA/plasma/desktoptheme/$LOWER"
    if (( APPLY )); then
        apply_with_tool "plasmarc" "Theme" "name" "$LOWER" plasma-apply-desktoptheme "$LOWER"
        ok "Plasma style -> $LOWER"
    fi
}

comp_aurorae() {
    step "Window decoration (Aurorae)"
    install_dir "$T/aurorae/$SLUG" "$DATA/aurorae/themes/$SLUG"
    if (( APPLY )); then
        set_key "kwinrc" "org.kde.kdecoration2" "library" "org.kde.kwin.aurorae"
        set_key "kwinrc" "org.kde.kdecoration2" "theme" "__aurorae__svg__$SLUG"
        state_set BUTTONS "$BUTTONS"
        if [[ "$BUTTONS" == left ]]; then
            # X = close, A = maximize, I = minimize (mirror of the usual right-hand IAX)
            set_key "kwinrc" "org.kde.kdecoration2" "ButtonsOnLeft" "XAI"
            set_key "kwinrc" "org.kde.kdecoration2" "ButtonsOnRight" ""
            ok "titlebar buttons -> left: close, maximize, minimize"
        fi
        kwin_reconfigure
        ok "window decoration -> $SLUG"
    fi
}

comp_icons() {
    step "Icon theme"
    local dst="$DATA/icons/$SLUG"
    install_dir "$T/icons/$SLUG" "$dst"
    info "scanning installed applications for icons not covered yet"
    if have python3; then
        if (( DRY_RUN )); then
            python3 "$REPO/tools/scan_apps.py" --palette "$THEME" --theme-dir "$T/icons/$SLUG" --override-desktop --dry-run --quiet || warn "icon scan failed"
        else
            python3 "$REPO/tools/scan_apps.py" --palette "$THEME" --theme-dir "$dst" --override-desktop \
                --manifest "$OVERRIDES" --quiet || warn "icon scan failed"
        fi
    else
        warn "python3 missing - skipped icon generation for extra apps"
    fi
    have gtk-update-icon-cache && run gtk-update-icon-cache -q -f -t "$dst" >/dev/null 2>&1 || true
    if (( APPLY )); then
        run rm -f "${XDG_CACHE_HOME:-$HOME/.cache}/icon-cache.kcache"
        apply_with_tool "kdeglobals" "Icons" "Theme" "$SLUG" "$(changeicons_tool)" "$SLUG"
        run rm -f "${XDG_CACHE_HOME:-$HOME/.cache}/icon-cache.kcache"
        have kbuildsycoca6 && run kbuildsycoca6 >/dev/null 2>&1 || true
        ok "icon theme -> $SLUG"
    fi
}

comp_cursors() {
    step "Cursor theme"
    local dst="$DATA/icons/$SLUG-Cursors"
    install_dir "$T/cursors/$SLUG-Cursors" "$dst"
    # aliases are shipped as a list (symlinks do not survive every download method)
    if (( ! DRY_RUN )); then
        local alias target
        while read -r alias target; do
            [[ -z "$alias" ]] && continue
            [[ -e "$dst/cursors/$target" ]] && ln -sfn "$target" "$dst/cursors/$alias"
            [[ -d "$dst/cursors_scalable/$target" ]] && ln -sfn "$target" "$dst/cursors_scalable/$alias"
        done < "$dst/aliases.txt"
    fi
    if (( APPLY )); then
        apply_with_tool "kcminputrc" "Mouse" "cursorTheme" "$SLUG-Cursors" plasma-apply-cursortheme "$SLUG-Cursors"
        ok "cursor theme -> $SLUG-Cursors"
    fi
}

comp_wallpaper() {
    step "Wallpaper + lock screen"
    local dst="$DATA/wallpapers/$SLUG"
    install_dir "$T/wallpapers/$SLUG" "$dst"
    if (( APPLY )); then
        # remember the wallpaper the user had (once per install cycle, never one
        # of ours) so --uninstall can put it back; "__default__" = distro default
        if [[ -z "$(state_get ORIG_WALLPAPER)" ]]; then
            local orig
            orig="$(appletsrc_images | grep -v '/wallpapers/CyberDeck-' | head -n1 || true)"
            (( DRY_RUN )) || state_set ORIG_WALLPAPER "${orig:-__default__}"
        fi
        backup_file "$CONF/plasma-org.kde.plasma.desktop-appletsrc"
        if in_plasma && have plasma-apply-wallpaperimage; then
            # passing the package lets Plasma pick the best size per screen (portrait too)
            run plasma-apply-wallpaperimage "$dst" >/dev/null 2>&1 \
              || run plasma-apply-wallpaperimage "$dst/contents/images/3840x2160.jpg" >/dev/null 2>&1 \
              || warn "could not set the desktop wallpaper"
        else
            warn "no running Plasma session: desktop wallpaper not set - re-run with --wallpaper inside Plasma or pick it in Desktop Settings"
        fi
        set_key "kscreenlockerrc" "Greeter>Wallpaper>org.kde.image>General" "Image" "file://$dst"
        set_key "kscreenlockerrc" "Greeter>Wallpaper>org.kde.image>General" "PreviewImage" "file://$dst"
        ok "wallpaper + lock screen background -> $SLUG"
    fi
    return 0
}


comp_global() {
    step "Global theme + boot splash"
    install_dir "$T/plasma/look-and-feel/$LNF" "$DATA/plasma/look-and-feel/$LNF"
    if (( APPLY )); then
        set_key "ksplashrc" "KSplash" "Engine" "KSplashQML"
        set_key "ksplashrc" "KSplash" "Theme" "$LNF"
        ok "splash screen -> $LNF (shown on next login)"
        # Marking the global theme as active makes startplasma derive the
        # session defaults (style, colours, icons, cursors, decoration ...) from
        # it at every login, so only do that when all of those parts are present.
        # snapshot kdedefaults whenever the package is installed: the user may
        # still pick it later in System Settings, which rewrites kdedefaults
        backup_kdedefaults
        if lnf_parts_complete; then
            set_key "kdeglobals" "KDE" "LookAndFeelPackage" "$LNF"
            ok "global theme -> $LNF"
        else
            info "global theme package installed but not activated (it needs kvantum, colors, plasma, aurorae, icons and cursors) - use --all, or re-run --global after installing those parts"
        fi
    fi
}

comp_konsole() {
    step "Konsole profile (translucent + blur)"
    local kdir="$DATA/konsole"
    install_file "$T/konsole/$SLUG.colorscheme" "$kdir/$SLUG.colorscheme"
    install_file "$T/konsole/$SLUG.profile" "$kdir/$SLUG.profile"
    local zsh_path; zsh_path="$(command -v zsh || true)"
    if (( ! DRY_RUN )); then
        if [[ -n "$zsh_path" ]]; then
            sed -i "s|^Command=.*|Command=$zsh_path|" "$kdir/$SLUG.profile"
        else
            sed -i "s|^Command=.*|Command=${SHELL:-/bin/bash}|" "$kdir/$SLUG.profile"
        fi
    fi
    if (( APPLY )); then
        set_key "konsolerc" "Desktop Entry" "DefaultProfile" "$SLUG.profile"
        ok "Konsole default profile -> $NAME (blur needs the KWin blur effect, enabled by --effects)"
    fi
}

zshrc_block() {
    cat <<EOF
# >>> cyberdeck >>>
export ZSH="\${ZSH:-\$HOME/.oh-my-zsh}"
ZSH_THEME="$LOWER"
plugins=(git)
source "\$ZSH/oh-my-zsh.sh"
# <<< cyberdeck <<<
EOF
}

comp_zsh() {
    step "Zsh + Oh My Zsh + fino-time style prompt"
    have zsh || apt_install zsh
    have git || apt_install git
    have curl || apt_install curl
    local omz="${ZSH:-$HOME/.oh-my-zsh}"
    if [[ -d "$omz" && -f "$omz/oh-my-zsh.sh" ]]; then
        ok "Oh My Zsh already installed at $omz"
    else
        info "installing Oh My Zsh (official unattended installer)"
        if (( DRY_RUN )); then
            run sh -c "\$(curl -fsSL $OMZ_INSTALLER)" "" --unattended
        else
            local tmp; tmp="$(mktemp)"
            curl -fsSL --retry 2 -m 120 -o "$tmp" "$OMZ_INSTALLER" || { rm -f "$tmp"; die "could not download the Oh My Zsh installer (offline?) - nothing was changed"; }
            RUNZSH=no CHSH=no sh "$tmp" --unattended || { rm -f "$tmp"; die "Oh My Zsh installation failed"; }
            rm -f "$tmp"
            [[ -f "$HOME/.oh-my-zsh/oh-my-zsh.sh" ]] || die "Oh My Zsh did not install correctly ($HOME/.oh-my-zsh/oh-my-zsh.sh missing)"
            state_set OMZ_INSTALLED_BY_CYBERDECK 1
        fi
        omz="$HOME/.oh-my-zsh"
    fi
    local custom="${ZSH_CUSTOM:-$omz/custom}"
    install_file "$T/zsh/cyberdeck-hud.zsh-theme" "$custom/themes/cyberdeck-hud.zsh-theme"
    install_file "$T/zsh/cyberdeck-volt.zsh-theme" "$custom/themes/cyberdeck-volt.zsh-theme"
    if (( APPLY )); then
        local rc="$HOME/.zshrc"
        backup_file "$rc"
        if (( DRY_RUN )); then
            info "would set ZSH_THEME=\"$LOWER\" in $rc"
        elif [[ -f "$rc" ]] && grep -q '# >>> cyberdeck >>>' "$rc"; then
            sed -i --follow-symlinks "s|^ZSH_THEME=\"cyberdeck-[a-z]*\"|ZSH_THEME=\"$LOWER\"|" "$rc"
        elif [[ -f "$rc" ]] && grep -qE '^[[:space:]]*ZSH_THEME=' "$rc"; then
            [[ -z "$(state_get ORIG_ZSH_THEME_LINE)" ]] && state_set ORIG_ZSH_THEME_LINE "$(grep -m1 -E '^[[:space:]]*ZSH_THEME=' "$rc")"
            sed -i --follow-symlinks -E "0,/^[[:space:]]*ZSH_THEME=.*/s||ZSH_THEME=\"$LOWER\"|" "$rc"
        else
            # leading newline: a last line without "\n" must not be glued to the marker
            { printf '\n'; zshrc_block; } >> "$rc"
        fi
        ok "prompt theme -> $LOWER (fino-time layout)"
        # keep ~/.profile (PATH etc.) working when zsh becomes the login shell
        local zp="$HOME/.zprofile"
        if ! grep -q '# >>> cyberdeck >>>' "$zp" 2>/dev/null; then
            backup_file "$zp"
            if (( ! DRY_RUN )); then
                printf '\n# >>> cyberdeck >>>\n# zsh login shells do not read the POSIX profile files; keep their environment\n[[ -r /etc/profile ]] && emulate sh -c '"'"'. /etc/profile'"'"'\n[[ -r ~/.profile ]] && emulate sh -c '"'"'. ~/.profile'"'"'\n# <<< cyberdeck <<<\n' >> "$zp"
            fi
            ok "~/.zprofile now sources /etc/profile and ~/.profile (keeps your PATH and environment)"
        fi
        local zsh_path cur
        zsh_path="$(command -v zsh || echo /usr/bin/zsh)"
        cur="$(login_shell)"
        if [[ "$cur" != "$zsh_path" && "$cur" != */zsh ]]; then
            [[ -z "$(state_get ORIG_SHELL)" ]] && state_set ORIG_SHELL "$cur"
            info "changing your login shell: $cur -> $zsh_path (you may be asked for your password)"
            if ! grep -qxF "$zsh_path" /etc/shells; then
                sudo_run sh -c "echo '$zsh_path' >> /etc/shells"
                state_set ETC_SHELLS_ADDED "$zsh_path"
            fi
            if ! run chsh -s "$zsh_path"; then
                warn "chsh failed - trying with sudo"
                sudo_run chsh -s "$zsh_path" "$USER" || warn "could not change the login shell"
            fi
            ok "login shell -> zsh (takes effect at next login)"
        else
            ok "login shell already zsh"
        fi
        # make the Konsole profile use zsh even if konsole ran before zsh existed
        if [[ -f "$DATA/konsole/$SLUG.profile" ]]; then
            run sed -i "s|^Command=.*|Command=$zsh_path|" "$DATA/konsole/$SLUG.profile"
        fi
    fi
    return 0
}

comp_effects() {
    step "Desktop effects (Dr460nized-style)"
    (( APPLY )) || { info "--no-apply: effects are settings only, nothing to install"; return 0; }
    local e
    # enable
    for e in blur wobblywindows magiclamp glide translucency slidingpopups dimscreen sheet overview shakecursor; do
        set_key "kwinrc" "Plugins" "${e}Enabled" "true"
    done
    # disable effects that conflict with the ones above
    for e in squash scale fade fallapart; do
        set_key "kwinrc" "Plugins" "${e}Enabled" "false"
    done
    if [[ -d /usr/share/kwin/effects/cube ]] || ls /usr/lib/*/qt6/plugins/kwin/effects/configs/kwin_cube_config.so >/dev/null 2>&1; then
        set_key "kwinrc" "Plugins" "cubeEnabled" "true"
        set_key "kwinrc" "Effect-cube" "CubeFaceDisplacement" "100"
        info "desktop cube enabled (Meta+C by default) - add a 2nd virtual desktop to use it"
    fi
    set_key "kwinrc" "Effect-blur" "BlurStrength" "12"
    set_key "kwinrc" "Effect-blur" "NoiseStrength" "4"
    set_key "kwinrc" "Effect-wobblywindows" "AdvancedMode" "false"
    set_key "kwinrc" "Effect-wobblywindows" "WobblynessLevel" "1"
    set_key "kwinrc" "Effect-magiclamp" "AnimationDuration" "260"
    set_key "kwinrc" "Effect-glide" "Duration" "220"
    set_key "kwinrc" "Effect-translucency" "MoveResize" "82"
    set_key "kwinrc" "Effect-translucency" "Dialogs" "92"
    kwin_reconfigure
    ok "blur(12) + noise, wobbly windows, magic lamp, glide, translucency while moving, sliding popups, cube"
}

comp_sddm() {
    step "SDDM login theme"
    have sddm || { warn "SDDM is not installed - skipped"; return 0; }
    local dst="$SDDM_THEMES/$LOWER"
    [[ -d "$T/sddm/$LOWER" ]] || die "missing theme data: $T/sddm/$LOWER"
    info "copying to $dst (sudo)"
    sudo_run rm -rf "$dst"
    sudo_run cp -r "$T/sddm/$LOWER" "$dst"
    track "ROOT:$dst"
    local fdir="$DATA/fonts/cyberdeck"
    if [[ -s "$fdir/Orbitron.ttf" && -s "$fdir/Rajdhani-SemiBold.ttf" ]]; then
        local ff
        if sudo_run mkdir -p "$dst/fonts" && sudo_run cp "$fdir/Orbitron.ttf" "$fdir/Rajdhani-SemiBold.ttf" "$dst/fonts/"; then
            for ff in OFL-Orbitron.txt OFL-Rajdhani.txt; do
                [[ -f "$fdir/$ff" ]] && { sudo_run cp "$fdir/$ff" "$dst/fonts/" || true; }
            done
            sudo_run sed -i -e 's|^displayFont=.*|displayFont=fonts/Orbitron.ttf|' -e 's|^uiFont=.*|uiFont=fonts/Rajdhani-SemiBold.ttf|' "$dst/theme.conf" \
                && ok "bundled Orbitron + Rajdhani into the login theme"
        else
            warn "could not bundle the fonts into the login theme (it falls back to Noto Sans)"
        fi
    else
        info "tip: run with --fonts as well to give the login screen its angular display fonts"
    fi
    if (( APPLY )); then
        sudo_run mkdir -p "$(dirname "$SDDM_CONF")"
        set_key_root "$SDDM_CONF" "Theme" "Current" "$LOWER"
        ok "SDDM theme -> $LOWER"
        local auto; auto="$(grep -rhs -A3 '^\[Autologin\]' /etc/sddm.conf /etc/sddm.conf.d/ 2>/dev/null | grep -m1 '^User=' | cut -d= -f2- || true)"
        [[ -n "$auto" ]] && warn "SDDM autologin is enabled for '$auto' - the login screen only shows after you log out"
        info "preview it safely with:  sddm-greeter-qt6 --test-mode --theme $dst"
    fi
}

comp_layout() {
    step "Panel layout (top bar + floating dock)"
    (( APPLY )) || return 0
    in_plasma || { warn "not inside a running Plasma session - skipped"; return 0; }
    if ! lnf_parts_complete; then
        warn "the layout applies the whole global theme, which needs kvantum, colors, plasma, aurorae, icons and cursors - use --all --layout; skipped"
        return 0
    fi
    backup_layout            # normally already taken at the start of this run
    backup_kdedefaults
    # plasma-apply-lookandfeel also writes every global-theme default: record
    # the originals so --uninstall can restore them even if those components
    # were never installed individually
    local spec
    for spec in "kdeglobals|KDE|LookAndFeelPackage" "kdeglobals|KDE|widgetStyle" "kdeglobals|General|ColorScheme" \
                "kdeglobals|Icons|Theme" "plasmarc|Theme|name" "kcminputrc|Mouse|cursorTheme" \
                "kwinrc|org.kde.kdecoration2|library" "kwinrc|org.kde.kdecoration2|theme" \
                "kwinrc|org.kde.kdecoration2|ButtonsOnLeft" "kwinrc|org.kde.kdecoration2|ButtonsOnRight" \
                "ksplashrc|KSplash|Theme" "ksplashrc|KSplash|Engine"; do
        IFS='|' read -r f g k <<< "$spec"
        remember_key "$f" "$g" "$k"
    done
    if [[ -z "$(state_get ORIG_WALLPAPER)" ]] && (( ! DRY_RUN )); then
        local orig; orig="$(appletsrc_images | grep -v '/wallpapers/CyberDeck-' | head -n1 || true)"
        state_set ORIG_WALLPAPER "${orig:-__default__}"
    fi
    if run plasma-apply-lookandfeel --apply "$LNF" --resetLayout >/dev/null 2>&1; then
        state_set LAYOUT_APPLIED 1
        ok "layout applied (your previous panels are saved in $(state_get LAYOUT_BACKUP))"
    else
        warn "layout could not be applied"
    fi
}

comp_effects_extra() {
    step "Extra KWin effects from source: Better Blur DX + KDE Rounded Corners"
    warn "this compiles third-party KWin plugins as root-installed modules; they must be rebuilt after KWin upgrades"
    ask "continue?" y || return 0
    apt_install git cmake g++ extra-cmake-modules qt6-tools-dev kwin-dev gettext \
        libkf6configwidgets-dev libkf6crash-dev libkf6globalaccel-dev libkf6kio-dev libkf6service-dev \
        libkf6notifications-dev libkf6kcmutils-dev libkdecorations3-dev qt6-base-private-dev \
        qt6-base-dev-tools libdrm-dev libxcb-composite0-dev libxcb-randr0-dev libxcb-shm0-dev \
        libxcb-res0-dev libxcb-sync-dev || { warn "build dependencies missing - skipped"; return 0; }
    run mkdir -p "$BUILD_DIR"
    local bb="$BUILD_DIR/kwin-effects-better-blur-dx" rc="$BUILD_DIR/KDE-Rounded-Corners"
    if [[ -d "$bb/.git" ]]; then
        run git -C "$bb" pull --ff-only || { warn "could not update Better Blur DX sources - skipped extra effects"; return 0; }
    else
        run git clone --depth 1 https://github.com/xarblu/kwin-effects-better-blur-dx "$bb" || { warn "could not download Better Blur DX - skipped extra effects"; return 0; }
    fi
    if run cmake -S "$bb" -B "$bb/build" -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_BUILD_TYPE=Release \
        && run cmake --build "$bb/build" -j"$(nproc)" && sudo_run cmake --install "$bb/build"; then
        state_set BETTER_BLUR_BUILT "$bb/build"
        set_key "kwinrc" "Plugins" "blurEnabled" "false"
        set_key "kwinrc" "Plugins" "better_blur_dxEnabled" "true"
        set_key "kwinrc" "Effect-better-blur-dx" "BlurMatching" "false"
        set_key "kwinrc" "Effect-better-blur-dx" "BlurNonMatching" "true"
        set_key "kwinrc" "Effect-better-blur-dx" "BlurDecorations" "true"
        set_key "kwinrc" "Effect-better-blur-dx" "BlurMenus" "true"
        set_key "kwinrc" "Effect-better-blur-dx" "BlurDocks" "true"
        set_key "kwinrc" "Effect-better-blur-dx" "BlurStrength" "10"
        set_key "kwinrc" "Effect-better-blur-dx" "NoiseStrength" "4"
        ok "Better Blur DX installed and replaces the stock blur (blurs every translucent window)"
        warn "Better Blur DX and Wobbly Windows do not mix perfectly - disable one in System Settings if you see artefacts"
    else
        warn "Better Blur DX build failed - stock blur stays active"
    fi
    if pkg_available kwin-effect-roundcorners; then
        apt_install kwin-effect-roundcorners
    else
        if [[ -d "$rc/.git" ]]; then
            run git -C "$rc" pull --ff-only || { warn "could not update Rounded Corners sources - skipped"; kwin_reconfigure; return 0; }
        else
            run git clone --depth 1 https://github.com/matinlotfali/KDE-Rounded-Corners "$rc" || { warn "could not download Rounded Corners - skipped"; kwin_reconfigure; return 0; }
        fi
        if run cmake -S "$rc" -B "$rc/build" -DCMAKE_INSTALL_PREFIX=/usr && run cmake --build "$rc/build" -j"$(nproc)" \
           && sudo_run cmake --install "$rc/build"; then
            state_set ROUNDED_BUILT "$rc/build"
        else
            warn "Rounded Corners build failed"; kwin_reconfigure; return 0
        fi
    fi
    set_key "kwinrc" "Plugins" "kwin4_effect_shapecornersEnabled" "true"
    set_key "kwinrc" "Round-Corners" "Size" "6"
    set_key "kwinrc" "Round-Corners" "OutlineThickness" "1.5"
    set_key "kwinrc" "Round-Corners" "OutlineColor" "$PRIMARY"
    kwin_reconfigure
    ok "KDE Rounded Corners enabled with a neon outline (tune it in System Settings > Desktop Effects)"
}

# ============================================================== actions =====
install_components() {
    set_theme_vars
    ensure_state
    banner
    info "theme: ${C_B}$NAME${C_0}   components: ${COMPONENTS[*]}"
    (( DRY_RUN )) && warn "dry run - nothing will be changed"
    in_plasma || warn "not running inside a Plasma session: files are installed, live changes apply at next login"
    [[ $EUID -eq 0 ]] && die "run as your normal user (sudo is used only where needed)"
    if [[ " ${COMPONENTS[*]} " =~ \ (kvantum|zsh|sddm|effects-extra)\  ]] && (( ! DRY_RUN )); then
        info "some steps need administrator rights"
        sudo -v || die "sudo is required for: kvantum/zsh packages, SDDM theme, extra effects"
    fi
    # snapshot panels + wallpaper before anything changes in this run
    [[ " ${COMPONENTS[*]} " == *" layout "* ]] && backup_layout
    local c
    for c in "${ALL_COMPONENTS[@]}" "${OPTIONAL_COMPONENTS[@]}"; do
        [[ " ${COMPONENTS[*]} " == *" $c "* ]] || continue
        "comp_${c//-/_}"
    done
    state_set THEME "$THEME"
    state_set VERSION "$VERSION"
    if (( ! DRY_RUN )); then
        local all; all="$(state_get COMPONENTS)"
        for c in "${COMPONENTS[@]}"; do [[ " $all " == *" $c "* ]] || all="$all $c"; done
        state_set COMPONENTS "$(echo "$all" | xargs)"
    fi
    step "Done"
    ok "$NAME installed."
    info "settings backup: $BACKUP_ROOT/$RUN_STAMP   (uninstall with ./install.sh --uninstall)"
    info "log out and back in once so every application, the splash screen and zsh pick up the theme."
}

# tool that applies (and announces) an appearance key, if any
appearance_tool() {  # appearance_tool FILE GROUPS KEY
    case "$1|$2|$3" in
        "kdeglobals|General|ColorScheme") have plasma-apply-colorscheme && printf 'plasma-apply-colorscheme' ;;
        "plasmarc|Theme|name") have plasma-apply-desktoptheme && printf 'plasma-apply-desktoptheme' ;;
        "kcminputrc|Mouse|cursorTheme") have plasma-apply-cursortheme && printf 'plasma-apply-cursortheme' ;;
        "kdeglobals|Icons|Theme") changeicons_tool ;;
    esac
    return 0
}

restore_keys() {  # restore_keys [live]   live=1 -> use Plasma's tools for appearance keys
    local live="${1:-0}"
    [[ -s "$KEYS" ]] || return 0
    local lines=() line
    mapfile -t lines < "$KEYS"
    local i
    for (( i=${#lines[@]}-1; i>=0; i-- )); do
        line="${lines[$i]}"
        IFS="$SEP" read -r file groups key existed value <<< "$line"
        local root=0
        [[ "$file" == ROOT:* ]] && { root=1; file="${file#ROOT:}"; }
        local args=() g
        IFS='>' read -r -a gs <<< "$groups"
        for g in "${gs[@]}"; do args+=(--group "$g"); done
        local tool=""
        (( live && ! root )) && tool="$(appearance_tool "$file" "$groups" "$key")"
        if [[ -n "$tool" ]] && (( ! DRY_RUN )); then
            # the tools only announce a change when the stored value differs, so
            # let them write while our value is still in place
            local target="$value" ours; ours="$(read_key "$file" "$groups" "$key")"
            if [[ "$existed" != 1 ]]; then
                "$KW" --file "$file" "${args[@]}" --key "$key" --delete
                target="$("$KR" --file "$file" "${args[@]}" --key "$key" 2>/dev/null || true)"
                [[ "$ours" != "$UNSET" ]] && "$KW" --file "$file" "${args[@]}" --key "$key" "$ours"
            fi
            [[ -n "$target" ]] && { "$tool" "$target" >/dev/null 2>&1 || true; }
            if [[ "$existed" == 1 ]]; then
                "$KW" --notify --file "$file" "${args[@]}" --key "$key" "$value"
            else
                "$KW" --notify --file "$file" "${args[@]}" --key "$key" --delete
            fi
            continue
        fi
        if [[ "$existed" == 1 ]]; then
            if (( root )); then sudo_run "$KW" --file "$file" "${args[@]}" --key "$key" "$value"
            else run "$KW" --notify --file "$file" "${args[@]}" --key "$key" "$value"; fi
        else
            if (( root )); then sudo_run "$KW" --file "$file" "${args[@]}" --key "$key" --delete
            else run "$KW" --notify --file "$file" "${args[@]}" --key "$key" --delete; fi
        fi
    done
    (( DRY_RUN )) || mv "$KEYS" "$KEYS.restored-$RUN_STAMP"
}

# wallpaper of the global theme the user is back on (its contents/defaults
# [Wallpaper] Image=<package>), falling back to Plasma's stock wallpaper
default_wallpaper() {
    local lnf name d
    lnf="$("$KR" --group KDE --key LookAndFeelPackage 2>/dev/null || true)"
    for d in "$DATA/plasma/look-and-feel" /usr/share/plasma/look-and-feel; do
        if [[ -n "$lnf" && -f "$d/$lnf/contents/defaults" ]]; then
            name="$(awk -F= '/^\[Wallpaper\]/{w=1;next} /^\[/{w=0} w && $1=="Image"{print $2; exit}' "$d/$lnf/contents/defaults")"
            break
        fi
    done
    for d in "$DATA/wallpapers" /usr/share/wallpapers; do
        [[ -n "${name:-}" && -d "$d/$name" ]] && { printf '%s' "$d/$name"; return 0; }
    done
    [[ -d /usr/share/wallpapers/Next ]] && printf '%s' /usr/share/wallpapers/Next
    return 0
}

do_uninstall() {
    banner
    [[ -d "$STATE_DIR" ]] || { warn "CyberDeck does not seem to be installed (no $STATE_DIR)"; exit 0; }
    (( DRY_RUN )) && warn "dry run - nothing will be changed"
    ask "Remove CyberDeck and restore your previous settings?" y || exit 0
    if [[ -n "$(grep -h '^ROOT:' "$MANIFEST" "$KEYS" 2>/dev/null || true)$(state_get ETC_SHELLS_ADDED)" ]] && (( ! DRY_RUN )); then
        sudo -v || die "sudo is needed to restore the SDDM / system settings"
    fi
    local was_plasma=0
    in_plasma && was_plasma=1

    step "Restoring settings"
    if [[ "$(state_get LAYOUT_APPLIED)" == 1 ]]; then
        local b; b="$(state_get LAYOUT_BACKUP)"
        if [[ -n "$b" && -f "$b/plasma-org.kde.plasma.desktop-appletsrc" ]]; then
            info "restoring your previous panel layout"
            if (( was_plasma )); then plasmashell_stop; RESTART_SHELL=1; fi
            run cp -a "$b/plasma-org.kde.plasma.desktop-appletsrc" "$CONF/"
            if [[ -f "$b/plasmashellrc" ]]; then run cp -a "$b/plasmashellrc" "$CONF/"; fi
        else
            warn "no panel-layout backup found - your panels stay as they are"
        fi
    fi
    local kd; kd="$(state_get KDEDEFAULTS_BACKUP)"
    if [[ -n "$kd" && -d "$kd" ]]; then
        run rm -rf "$CONF/kdedefaults"
        run mkdir -p "$CONF/kdedefaults"
        run cp -a "$kd/." "$CONF/kdedefaults/"
        ok "global-theme defaults (~/.config/kdedefaults) restored"
    fi
    restore_keys "$was_plasma"
    ok "configuration keys restored"
    # A CyberDeck global theme can still be active if it was chosen in System
    # Settings (not recorded by us).  Point Plasma back at the previous one so
    # startplasma regenerates kdedefaults at the next login.
    local lnf_now kd_pkg=""
    lnf_now="$("$KR" --group KDE --key LookAndFeelPackage 2>/dev/null || true)"
    [[ -f "$CONF/kdedefaults/package" ]] && kd_pkg="$(head -n1 "$CONF/kdedefaults/package" 2>/dev/null || true)"
    if [[ "$lnf_now" == org.cyberdeck.* || "$kd_pkg" == org.cyberdeck.* ]]; then
        local fallback=""
        fallback="$("$KR" --file /etc/xdg/kdeglobals --group KDE --key LookAndFeelPackage 2>/dev/null || true)"
        [[ -z "$fallback" || "$fallback" == org.cyberdeck.* ]] && fallback="org.kde.breeze.desktop"
        run "$KW" --notify --file kdeglobals --group KDE --key LookAndFeelPackage "$fallback"
        if [[ "$kd_pkg" == org.cyberdeck.* ]]; then run rm -f "$CONF/kdedefaults/package"; fi
        warn "the CyberDeck global theme was active - switched back to $fallback (fully applied at next login)"
    fi

    local orig_wall; orig_wall="$(state_get ORIG_WALLPAPER)"

    # zsh
    local rc="$HOME/.zshrc"
    if [[ -f "$rc" ]] && (( ! DRY_RUN )); then
        if grep -q '# >>> cyberdeck >>>' "$rc"; then
            sed -i --follow-symlinks '/# >>> cyberdeck >>>/,/# <<< cyberdeck <<</d' "$rc"
        fi
        local orig_line; orig_line="$(state_get ORIG_ZSH_THEME_LINE)"
        if [[ -n "$orig_line" ]]; then
            local esc; esc="$(printf '%s' "$orig_line" | sed 's/[&|\\]/\\&/g')"
            sed -i --follow-symlinks -E "s|^ZSH_THEME=\"cyberdeck-[a-z]+\"|$esc|" "$rc"
        else
            sed -i --follow-symlinks -E 's|^ZSH_THEME="cyberdeck-[a-z]+"|ZSH_THEME="robbyrussell"|' "$rc"
        fi
        ok "~/.zshrc prompt theme restored"
    fi
    if [[ -f "$HOME/.zprofile" ]] && (( ! DRY_RUN )); then
        sed -i --follow-symlinks '/# >>> cyberdeck >>>/,/# <<< cyberdeck <<</d' "$HOME/.zprofile"
        # drop the file again if CyberDeck created it and nothing else is in it
        if [[ ! -L "$HOME/.zprofile" ]] && ! grep -q '[^[:space:]]' "$HOME/.zprofile"; then rm -f "$HOME/.zprofile"; fi
    fi
    local osh; osh="$(state_get ORIG_SHELL)"
    if [[ -n "$osh" ]]; then
        if ask "Switch your login shell back to $osh?" y; then
            run chsh -s "$osh" || sudo_run chsh -s "$osh" "$USER" || warn "could not change the shell back"
        fi
    fi
    local added; added="$(state_get ETC_SHELLS_ADDED)"
    if [[ -n "$added" && "$(login_shell)" != "$added" ]]; then
        sudo_run sed -i "\\|^${added}\$|d" /etc/shells && ok "removed $added from /etc/shells (CyberDeck had added it)"
    fi

    step "Removing files"
    if (( ! DRY_RUN )) && [[ -f "$OVERRIDES" ]]; then
        local f
        while read -r f; do
            [[ -f "$f" ]] && grep -q '^X-CyberDeck-IconOverride=true' "$f" && rm -f "$f"
        done < "$OVERRIDES"
    fi
    if [[ -f "$MANIFEST" ]]; then
        local p
        while read -r p; do
            [[ -z "$p" ]] && continue
            if [[ "$p" == ROOT:* ]]; then
                p="${p#ROOT:}"
                [[ "$p" == "$SDDM_THEMES"/cyberdeck-* ]] && sudo_run rm -rf "$p"
            else
                case "$p" in
                    "$HOME"/*)
                        run rm -rf "$p"
                        # drop parent folders that are now empty (e.g. aurorae/themes)
                        (( DRY_RUN )) || rmdir --ignore-fail-on-non-empty -p "$(dirname "$p")" 2>/dev/null || true ;;
                    *) warn "refusing to delete $p (outside \$HOME)" ;;
                esac
            fi
        done < "$MANIFEST"
    fi
    ok "theme files removed"

    step "Re-applying your previous look"
    if [[ "${RESTART_SHELL:-0}" == 1 ]]; then
        plasmashell_start
        wait_for_plasmashell
    fi
    if (( was_plasma )); then
        # colours, Plasma style, cursors and icons were re-applied live by restore_keys
        if [[ "$orig_wall" == "__default__" ]]; then
            orig_wall="$(default_wallpaper)"
        fi
        if [[ -n "$orig_wall" ]] && have plasma-apply-wallpaperimage; then
            run plasma-apply-wallpaperimage "${orig_wall#file://}" >/dev/null 2>&1 || warn "could not restore the desktop wallpaper - pick one in Desktop Settings"
        fi
        kwin_reconfigure
    else
        [[ -n "$orig_wall" ]] && warn "not inside Plasma: set your desktop wallpaper again in Desktop Settings after logging in"
    fi
    run rm -f "${XDG_CACHE_HOME:-$HOME/.cache}/icon-cache.kcache"

    if [[ "$(state_get OMZ_INSTALLED_BY_CYBERDECK)" == 1 ]]; then
        info "Oh My Zsh was installed by CyberDeck and has been kept. Remove it with:  uninstall_oh_my_zsh  (inside zsh)"
    fi
    if [[ -n "$(state_get BETTER_BLUR_BUILT)$(state_get ROUNDED_BUILT)" ]]; then
        info "extra effects were built from source. Remove them with:"
        [[ -n "$(state_get BETTER_BLUR_BUILT)" ]] && info "  sudo xargs rm -f < $(state_get BETTER_BLUR_BUILT)/install_manifest.txt"
        [[ -n "$(state_get ROUNDED_BUILT)" ]] && info "  sudo xargs rm -f < $(state_get ROUNDED_BUILT)/install_manifest.txt"
    fi
    if [[ "$(state_get KVANTUM_INSTALLED_BY_CYBERDECK)" == 1 ]]; then
        info "Kvantum was installed by CyberDeck and has been kept: sudo apt remove qt-style-kvantum  (if you no longer want it)"
    fi
    if (( ! DRY_RUN )); then
        mkdir -p "$BACKUP_ROOT"
        mv "$STATE" "$BACKUP_ROOT/state-$RUN_STAMP.env" 2>/dev/null || true
        mv "$MANIFEST" "$BACKUP_ROOT/manifest-$RUN_STAMP.txt" 2>/dev/null || true
        mv "$OVERRIDES" "$BACKUP_ROOT/overrides-$RUN_STAMP.txt" 2>/dev/null || true
    fi
    step "Done"
    ok "CyberDeck removed. Config snapshots remain in $BACKUP_ROOT"
    info "log out and back in to finish."
}

do_status() {
    banner
    printf '  %-12s %s\n' "theme" "$(state_get THEME || true)"
    printf '  %-12s %s\n' "components" "$(state_get COMPONENTS || true)"
    printf '  %-12s %s\n' "colours" "$("$KR" --group General --key ColorScheme 2>/dev/null)"
    printf '  %-12s %s\n' "style" "$("$KR" --group KDE --key widgetStyle 2>/dev/null)"
    printf '  %-12s %s\n' "plasma" "$("$KR" --file plasmarc --group Theme --key name 2>/dev/null)"
    printf '  %-12s %s\n' "icons" "$("$KR" --group Icons --key Theme 2>/dev/null)"
    printf '  %-12s %s\n' "cursors" "$("$KR" --file kcminputrc --group Mouse --key cursorTheme 2>/dev/null)"
    printf '  %-12s %s\n' "decoration" "$("$KR" --file kwinrc --group org.kde.kdecoration2 --key theme 2>/dev/null)"
    printf '  %-12s %s | %s\n' "buttons" "left=$("$KR" --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft 2>/dev/null)" "right=$("$KR" --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight 2>/dev/null)"
    printf '  %-12s %s\n' "splash" "$("$KR" --file ksplashrc --group KSplash --key Theme 2>/dev/null)"
    printf '  %-12s %s\n' "konsole" "$("$KR" --file konsolerc --group 'Desktop Entry' --key DefaultProfile 2>/dev/null)"
    printf '  %-12s %s\n' "sddm" "$("$KR" --file "$SDDM_CONF" --group Theme --key Current 2>/dev/null)"
    printf '  %-12s %s\n' "shell" "$(login_shell)"
    printf '  %-12s %s\n' "oh-my-zsh" "$([[ -d "${ZSH:-$HOME/.oh-my-zsh}" ]] && echo installed || echo missing)"
    printf '  %-12s %s\n' "kvantum" "$(have kvantummanager && echo installed || echo missing)"
}

interactive() {
    banner
    printf '  %s1)%s Complete install\n' "$C_C" "$C_0"
    printf '  %s2)%s Choose components\n' "$C_C" "$C_0"
    printf '  %s3)%s Uninstall\n' "$C_C" "$C_0"
    printf '  %s4)%s Status\n' "$C_C" "$C_0"
    printf '  %sq)%s Quit\n\n' "$C_C" "$C_0"
    local a; read -r -p "Select [1]: " a || a=1
    case "${a:-1}" in
        1) choose_theme; COMPONENTS=("${ALL_COMPONENTS[@]}"); ask_optional; install_components ;;
        2) choose_theme; pick_components; install_components ;;
        3) do_uninstall ;;
        4) do_status ;;
        *) exit 0 ;;
    esac
}

ask_optional() {
    if ask "Also apply the Dr460nized-style panel layout (top bar + floating dock)? This applies the whole global theme and replaces your panels (backed up, restored by --uninstall)." n; then
        COMPONENTS+=(layout)
    fi
    if ask "Also build Better Blur DX + Rounded Corners from source (advanced)?" n; then
        COMPONENTS+=(effects-extra)
    fi
}

pick_components() {
    local all=("${ALL_COMPONENTS[@]}" "${OPTIONAL_COMPONENTS[@]}") i
    echo
    for i in "${!all[@]}"; do printf '  %s%2d)%s %s\n' "$C_C" "$((i+1))" "$C_0" "${all[$i]}"; done
    echo
    local sel; read -r -p "Components (numbers separated by spaces): " sel || sel=""
    for i in $sel; do
        [[ "$i" =~ ^[0-9]+$ ]] && (( i>=1 && i<=${#all[@]} )) && COMPONENTS+=("${all[$((i-1))]}")
    done
    (( ${#COMPONENTS[@]} )) || die "nothing selected"
}

# ================================================================ main ======
[[ -d "$T" ]] || die "theme data not found in $T"
while (( $# )); do
    case "$1" in
        --all) ACTION=install; COMPONENTS+=("${ALL_COMPONENTS[@]}"); ALL_REQUESTED=1 ;;
        --uninstall|--remove) ACTION=uninstall ;;
        --status) ACTION=status ;;
        --list) printf '%s\n' "${ALL_COMPONENTS[@]}" "${OPTIONAL_COMPONENTS[@]}"; exit 0 ;;
        --theme) [[ $# -ge 2 ]] || die "--theme needs a value (hud or volt)"; shift; THEME="$1" ;;
        --theme=*) THEME="${1#*=}" ;;
        --hud) THEME=hud ;;
        --volt) THEME=volt ;;
        --kvantum|--fonts|--colors|--plasma|--aurorae|--icons|--cursors|--wallpaper|--global|--konsole|--zsh|--effects|--sddm|--layout|--effects-extra)
            ACTION=install; COMPONENTS+=("${1#--}") ;;
        --buttons) [[ $# -ge 2 ]] || die "--buttons needs a value (left or right)"; shift; BUTTONS="$1" ;;
        --buttons=*) BUTTONS="${1#*=}" ;;
        --no-apply) APPLY=0 ;;
        --dry-run) DRY_RUN=1 ;;
        -y|--yes) ASSUME_YES=1 ;;
        -h|--help) usage; exit 0 ;;
        *) err "unknown option: $1"; usage; exit 2 ;;
    esac
    shift
done

# the button choice is remembered between runs (default: left)
[[ -n "$BUTTONS" ]] || BUTTONS="$(state_get BUTTONS)"
BUTTONS="${BUTTONS:-left}"
[[ "$BUTTONS" == left || "$BUTTONS" == right ]] || die "--buttons must be left or right"
case "$ACTION" in
    "") interactive ;;
    install)
        choose_theme
        [[ -n "${ALL_REQUESTED:-}" ]] && ask_optional
        # de-duplicate component list
        mapfile -t COMPONENTS < <(printf '%s\n' "${COMPONENTS[@]}" | awk '!seen[$0]++')
        install_components ;;
    uninstall) do_uninstall ;;
    status) do_status ;;
esac
