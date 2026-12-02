# CyberDeck KDE

**Two complete cyberpunk themes for KDE Plasma 6 on Wayland**

| **CyberDeck HUD** | **CyberDeck Volt** |
|---|---|
| Dark glass, coral-red and cyan, in the style of an in-game tactical heads-up display | Electric yellow and violet, in the style of loud neon key art |
| ![HUD desktop](screenshots/desktop-hud.png) | ![Volt desktop](screenshots/desktop-volt.png) |

Each theme restyles the whole session, from the login screen and boot splash through the window decorations, panels, popups, application widgets, icons, cursors, wallpapers and terminal. One installer handles everything, with a menu, per-component flags, a dry-run mode and a clean uninstall.

> **Fan project / disclaimer.** CyberDeck is an independent, fan-made theme *inspired by* the colour language of cyberpunk video games, including *Cyberpunk 2077*. It is **not affiliated with, endorsed by or connected to CD PROJEKT RED**. *Cyberpunk 2077* is a trademark of CD PROJEKT S.A. The package contains **no game assets, logos, characters, screenshots or fonts**. Every graphic (icons, glyph font, wallpapers, cursors, frames) is original and generated procedurally by the scripts in `src/`.

---

## Contents

- [What's included](#whats-included)
- [Requirements](#requirements)
- [Quick start](#quick-start)
- [Installer reference](#installer-reference)
- [Component details](#component-details)
- [Uninstalling](#uninstalling)
- [Icon coverage and missing apps](#icon-coverage-and-missing-apps)
- [Building from source](#building-from-source)
- [Repository layout](#repository-layout)
- [Troubleshooting](#troubleshooting)
- [Credits and licences](#credits-and-licences)

---

## What's included

| Component | HUD | Volt | Installed to |
|---|---|---|---|
| Colour scheme | `CyberDeckHUD` | `CyberDeckVolt` | `~/.local/share/color-schemes/` |
| Plasma style (panels, popups, tooltips, task manager, controls; normal, translucent, opaque and solid variants) | `cyberdeck-hud` | `cyberdeck-volt` | `~/.local/share/plasma/desktoptheme/` |
| Window decoration (Aurorae SVG: neon top line, title rails, stepped glow shadow, 9 button types). **Close, maximize and minimize sit on the left** of the title bar | `CyberDeck-HUD` | `CyberDeck-Volt` | `~/.local/share/aurorae/themes/` |
| Kvantum application style (translucent, blur-aware, chamfered controls) | `CyberDeck-HUD` | `CyberDeck-Volt` | `~/.config/Kvantum/` |
| Icon theme: 1,170+ icons (926 application icon names, folders, devices, 139 file types) plus auto-generated icons for any other installed app | `CyberDeck-HUD` | `CyberDeck-Volt` | `~/.local/share/icons/` |
| Cursor theme: 47 cursors and 68 aliases, as Plasma 6 scalable SVG and XCursor bitmaps (24–96 px) | `CyberDeck-HUD-Cursors` | `CyberDeck-Volt-Cursors` | `~/.local/share/icons/` |
| Wallpapers: landscape 1080p/1440p/4K and portrait 1080×1920/2160×3840 | ✔ | ✔ | `~/.local/share/wallpapers/` |
| Lock screen background | ✔ | ✔ | `kscreenlockerrc` |
| Global theme with boot splash (animated glitch logo, boot log, progress bar) | `org.cyberdeck.hud.desktop` | `org.cyberdeck.volt.desktop` | `~/.local/share/plasma/look-and-feel/` |
| SDDM login theme (Qt6, pure QtQuick, live clock, portrait aware) | `cyberdeck-hud` | `cyberdeck-volt` | `/usr/share/sddm/themes/` |
| Konsole profile: semi-transparent and blurred, set as the default profile | ✔ | ✔ | `~/.local/share/konsole/` |
| Oh My Zsh prompt with the *fino-time* layout in theme colours | `cyberdeck-hud` | `cyberdeck-volt` | `$ZSH_CUSTOM/themes/` |
| Dr460nized-style KWin effects | ✔ | ✔ | `kwinrc` |
| Optional panel layout: top bar with global menu, plus a floating dock | ✔ | ✔ | Plasma layout script |
| Optional extra effects: Better Blur DX (force blur) and KDE Rounded Corners with a neon outline | ✔ | ✔ | built from source |

### Screenshots

| | HUD | Volt |
|---|---|---|
| Login (SDDM) | ![](screenshots/sddm-hud.png) | ![](screenshots/sddm-volt.png) |
| Login (portrait monitor) | ![](screenshots/sddm-hud-portrait.png) | ![](screenshots/sddm-volt-portrait.png) |
| Boot splash | ![](screenshots/splash-hud.png) | ![](screenshots/splash-volt.png) |

The login and splash screenshots are real renders of the theme QML in the system's Qt6 SDDM greeter, using demo account names. The desktop images are **mock-ups** composed from the real theme SVGs, icons and colours. The menu, terminal contents and notification in them are illustrative. See `tools/dev/render_previews.py`.

---

## Requirements

- **KDE Plasma 6** on Wayland or X11. Developed and tested against Plasma 6.6.6, KWin 6.6.6, SDDM 0.21 (Qt6 greeter), Qt 6.10 and TUXEDO OS 24.04.
- A **Debian/Ubuntu-based** distribution, for the automatic `apt` installation of Kvantum, zsh, git and curl. The theme files themselves work on any Plasma 6 distribution.
- `python3`, which ships with every Debian/Ubuntu desktop. The installer uses it to generate icons for any extra installed apps.
- `sudo` for these steps only: installing packages, the SDDM theme, changing `/etc/shells`, and the optional extra effects.

---

## Quick start

```bash
git clone https://github.com/<you>/CyberDeck-KDE.git
cd CyberDeck-KDE
./install.sh
```

Or from a release archive:

```bash
tar -xzf CyberDeck-KDE-1.0.0.tar.gz
cd CyberDeck-KDE
./install.sh
```

The menu offers **Complete install**, **Choose components**, **Uninstall** and **Status**, then asks for the theme (HUD or Volt).

To install non-interactively:

```bash
./install.sh --all --theme hud          # everything for HUD (asks about the optional extras)
./install.sh --all --theme volt -y      # everything for Volt, no questions (optional extras stay off)
./install.sh --all --theme hud --dry-run   # show every action without changing anything
```

**Log out and back in once** after installing, so that running apps, the splash screen and your new login shell pick everything up.

---

## Installer reference

```
./install.sh [ACTION] [--theme hud|volt] [COMPONENT FLAGS] [OPTIONS]
```

| Action | Meaning |
|---|---|
| *(none)* | Interactive menu |
| `--all` | Every standard component; you are asked about the optional ones |
| `--uninstall` | Remove CyberDeck and restore your previous settings |
| `--status` | Show what is currently applied |
| `--list` | List component names |

| Component flag | What it does |
|---|---|
| `--kvantum` | **Checks for Kvantum and installs it if missing** (`qt-style-kvantum`), installs the theme and sets the application style to Kvantum |
| `--fonts` | Downloads Orbitron, Rajdhani and Share Tech Mono (SIL OFL) to `~/.local/share/fonts/cyberdeck` and sets the window-title font. When `--sddm` runs in the same or a later run, the fonts are also bundled into the login theme |
| `--colors` | Colour scheme |
| `--plasma` | Plasma style |
| `--aurorae` | Window decoration. Moves the titlebar buttons to the **left** (close, maximize, minimize); add `--buttons right` to keep your current button layout |
| `--icons` | Icon theme, then scans installed apps and generates icons for any not yet covered |
| `--cursors` | Cursor theme |
| `--wallpaper` | Desktop and lock-screen wallpaper (Plasma picks the right resolution per screen, portrait included) |
| `--global` | Global theme package and boot splash. The global theme is marked active only when all of its parts (kvantum, colours, Plasma style, decoration, icons, cursors) are installed, because Plasma derives the session defaults from it at every login |
| `--konsole` | Blurred, translucent Konsole profile set as default |
| `--zsh` | **Installs zsh and Oh My Zsh if missing**, installs the prompt theme, sets `ZSH_THEME`, then **switches your login shell from bash to zsh** |
| `--effects` | Dr460nized-style KWin effects |
| `--sddm` | SDDM login theme (sudo) |
| `--layout` | *Optional.* Top bar and floating dock. It applies the **whole global theme** (so it only runs together with the full theme, e.g. `--all --layout`) and **replaces your panels**. The old layout is backed up and restored by `--uninstall` |
| `--effects-extra` | *Optional.* Builds Better Blur DX and KDE Rounded Corners from source |

| Option | |
|---|---|
| `--buttons left\|right` | `left` (default): close, maximize, minimize on the left. `right`: keep whatever layout is currently set. The choice is remembered for later runs. It doesn't undo an earlier left install; `--uninstall` restores your original layout |
| `--no-apply` | Install files only, change no settings |
| `--dry-run` | Print every command, change nothing |
| `-y`, `--yes` | Don't ask questions |
| `-h`, `--help` | Help |

You can switch themes at any time by running the installer again with the other `--theme`. Uninstall still returns you to your **original** pre-CyberDeck settings.

---

## Component details

### Plasma style
Panels, popups, tooltips and desktop widgets use chamfered frames. HUD cuts the top-left and bottom-right corners; Volt mirrors that. Each frame has a neon border, an accent notch in the secondary colour, a thicker "tick" next to the cut, and a soft glow shadow. When blur is available, Plasma automatically uses the `translucent/` variants, which give the glass look over the wallpaper. Task manager items include state indicators for every panel edge (top, bottom, left and right docks). Controls such as buttons, fields, lists, tabs, sliders with octagonal handles, diamond radio buttons, switches, progress bars and the busy spinner are all themed. Anything not provided falls back to Breeze automatically.

### Window decoration
The decoration is an Aurorae SVG theme with a bright top line, full-height title rails (primary colour on the left, secondary on the right), a scanline title bar and a 14 px stepped glow. KWin renders that glow as a real decoration shadow, so it never steals clicks. Inactive windows dim to a neutral outline. The buttons are close, minimise, maximise/restore, keep above/below, all desktops, shade and help, each with hover, pressed and inactive states. The installer places **close, maximize and minimize on the left** side of the title bar (`ButtonsOnLeft=XAI`), mirroring the usual right-hand order. `--uninstall` restores your previous layout, and `--buttons right` leaves it untouched. The left side then holds only these three buttons; KDE's optional window-menu button isn't shown, but the window menu is still on **Alt+F3** and on right-click of the title bar. The button position is set by the installer: choosing the global theme in System Settings alone does not move the buttons.

### Kvantum
A full SVG engine theme with chamfered buttons, fields, tabs (the active tab gets a neon top band), menus, tooltips, item views, diamond radio buttons, octagonal slider handles, thin auto-hiding scrollbars and a gradient window background. Translucency and blur are enabled, and video and graphics apps are excluded from translucency. `transparent_dolphin_view` lets Dolphin's file view show the blurred background, as in Garuda's Dr460nized.

### Konsole + Zsh
- The Konsole colour scheme uses the theme palette with `Opacity` 0.80 for HUD and 0.88 for Volt, and `Blur=true`. The profile runs `zsh`, hides the scrollbar, and uses a block cursor in the primary colour.
- The prompt reproduces the two-line layout and behaviour of Oh My Zsh's **fino-time** theme: user *at* host *in* path *on* branch with ✘✘✘ / ✔ git status, Ruby, virtualenv/conda, and the date and time. It is coloured with the theme palette in 24-bit colour, falling back to the nearest 256 colours via `zsh/nearcolor`:

  ```
  ╭─operator at netdeck in ~/projects/cyberdeck on main✘✘✘ 26-12-02 - 22:47:13
  ╰─⠠⠵
  ```
- If `~/.zshrc` already uses Oh My Zsh, only the `ZSH_THEME=` line is changed. If it doesn't, a small marked block is appended. An existing `~/.zshrc` is moved aside by the official Oh My Zsh installer, and the installer tells you so.
- Because a zsh login shell does not read the POSIX profile files, a marked block is added to `~/.zprofile` that sources `/etc/profile` and `~/.profile`. That keeps your `PATH` and environment intact, including the `/etc/profile.d` scripts. `--uninstall` removes the block, and deletes `~/.zprofile` if CyberDeck created it and nothing else is in it.

### Desktop effects (Dr460nized-style)
These effects are enabled: blur (strength 12, with noise), wobbly windows, magic lamp minimise, glide open/close, translucency while moving, sliding popups, dim screen for admin prompts, sheet dialogs, overview, shake-to-find-cursor and desktop cube. Effects that conflict with these (squash, scale, fade, fall apart) are disabled. With `--effects-extra`, **Better Blur DX** replaces the stock blur and blurs every translucent window, as Garuda does, and **KDE Rounded Corners** adds a neon window outline. Both are third-party KWin plugins and must be rebuilt after KWin upgrades.

### SDDM login
This is a pure QtQuick theme (no Plasma imports) for the Qt6 greeter. It includes a live clock, user selector with avatar, passphrase field, session and keyboard-layout selectors, caps-lock warning, suspend/hibernate/reboot/shutdown buttons, and a shake-and-retry animation on a failed login. It adapts to portrait screens. Colours, corner style and fonts live in `theme.conf`. You can try it safely with:

```bash
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/cyberdeck-hud
```

> If SDDM **autologin** is enabled (it is on many TUXEDO installs), the login screen only appears after you log out. The installer warns you about this.

---

## Uninstalling

```bash
./install.sh --uninstall
```

- Every configuration key CyberDeck wrote is put back to its **original value**, or deleted if your own config file didn't define it. Original values are recorded per key the first time the installer changes them, in `~/.local/share/cyberdeck/saved-keys.tsv`. The global-theme defaults in `~/.config/kdedefaults` and your previous desktop wallpaper (or the distro default) are restored too. If zsh had to be added to `/etc/shells`, that entry is removed once you are back on your old shell.
- Only files listed in CyberDeck's manifest are removed, including the SDDM theme and the per-user `.desktop` icon overrides, each of which is verified by its marker key.
- Your previous panel layout comes back if `--layout` was used. The marked blocks in `~/.zshrc` and `~/.zprofile` are removed, and you are offered to switch your login shell back.
- These are left in place, with removal instructions printed when CyberDeck installed them: Oh My Zsh (`uninstall_oh_my_zsh`), the Kvantum package, and source-built extra effects.
- Some changes only show up fully after you **log out and back in**, such as running apps' widget style and the session defaults.
- Full snapshots of every config file the installer changed are kept in `~/.local/share/cyberdeck/backup/<timestamp>/`.

---

## Icon coverage and missing apps

The curated set covers **295 applications under 926 icon names**. That includes every application installed on the reference machine and the popular desktop applications on Debian/Ubuntu: browsers, office suites, graphics, audio and video, chat, development tools, terminals, file managers, security, system tools, virtualisation and games. Distro, Flatpak (reverse-DNS) and Snap icon names are all included. Each icon is an original stylised glyph on a chamfered plate, with a short HUD tag such as `FFX`, `VLC` or `TTY`. **No vendor logos are reproduced.**

During installation, `tools/scan_apps.py` reads every visible `.desktop` file (system, user, Flatpak and Snap) and does the following:

1. **Generates a matching icon** for any app whose icon name is not covered. The glyph comes from the app's categories and the tag from its name.
2. For apps whose `Icon=` is an **absolute path**, or a generic action, status or category icon (for example `tools-report-bug` or anything Breeze uses outside its *apps* folder), icon themes cannot restyle them safely. For those it writes a **per-user override** in `~/.local/share/applications/` pointing at a generated icon. It never touches files you created yourself, and `--uninstall` removes exactly these overrides.

**Install new apps later?** Re-run `./install.sh --icons --theme hud` and they get icons too.

A per-user override is a copy of the app's `.desktop` file, so while it exists it also hides later changes that a package update makes to that file. Re-running `--icons` doesn't refresh existing overrides; delete the file in `~/.local/share/applications/` (or run `--uninstall`) to pick up the packaged version again.

**Want a hand-picked glyph for an app?** Add a line to `src/appdb.py`:

```python
(["icon-name", "org.example.App"], "terminal", "ABC"),   # icon names, glyph, 1-3 letter tag
```

Then rebuild with `python3 src/build.py`. Glyphs are listed in `src/glyphs.py`.

---

## Building from source

The repository ships the built themes in `themes/`, so users never need to build anything. To change colours or artwork:

```bash
sudo apt install python3-pil x11-apps   # Pillow; xcursorgen (cursor bitmaps). librsvg + cairo are already on KDE systems
python3 src/build.py                    # rebuild everything into themes/   (~20-40 s)
python3 src/build.py --only volt --skip-wallpapers
python3 tools/dev/render_previews.py    # optional: regenerate screenshots/ (needs sddm-greeter-qt6)
python3 tools/dev/validate.py           # structural checks of everything in themes/
```

All colours live in `src/palettes.py`. Change a hex value and rebuild, and every SVG, the Kvantum theme, the Konsole scheme, the prompt, the cursors, the wallpapers and the SDDM `theme.conf` follow.

---

## Repository layout

```
install.sh                  installer / uninstaller
src/                        generators (pure Python + librsvg via ctypes)
  palettes.py               the two palettes
  geom.py                   chamfered 9-slice frame engine (shared by Plasma/Aurorae/Kvantum)
  plasma_style.py  aurorae.py  kvantum.py  colors.py
  icons.py  glyphs.py  strokefont.py  appdb.py
  cursors.py  wallpapers.py  lnf.py  terminal.py
  templates/sddm/*.qml      login theme
  templates/splash/*.qml    boot splash
themes/                     built output (what the installer copies)
tools/scan_apps.py          install-time icon generator for extra apps
tools/dev/render_previews.py  offscreen screenshot renderer
tools/dev/validate.py         structural checks (SVG ids, frames, Kvantum elements, cursors, syntax)
screenshots/
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Konsole isn't transparent or blurred | The Konsole blur needs the KWin **Blur** effect (`--effects`). Check *Settings → Edit Current Profile → Appearance → Blur background*. |
| Apps still look like Breeze | Make sure Kvantum is installed (`--kvantum`), then restart the app. KDE apps that were already running only switch style after a restart. |
| GTK apps (Firefox, GIMP …) | They follow the colours via Plasma's GTK settings sync. Apps that draw their own UI keep it. |
| An app icon still isn't themed | Run `./install.sh --icons --theme <t>` again, then log out and back in. If it's still wrong, open an issue with the app's `.desktop` name. |
| Splash doesn't show | It shows at login, not at boot (that's Plymouth). It's skipped if *System Settings → Colors & Themes → Splash Screen* is set to *None*. |
| Login theme doesn't show | Autologin is on: log out to see it, or disable autologin under *System Settings → Login Screen*. |
| Extra effects stopped after an update | Rebuild them with `./install.sh --effects-extra`. |
| Prompt symbols look wrong | Use a font with box-drawing and Braille glyphs. Hack and DejaVu Sans Mono both work. |

---

## Credits and licences

- **CyberDeck code** (installer, generators, QML): GPL-3.0-or-later, as declared in the package metadata. **Artwork** (icons, wallpapers, cursors, SVG frames): CC-BY-SA-4.0. *Add `LICENSE` files that match before publishing.*
- **Prompt layout**: modelled on the *fino-time* theme from [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh) (MIT licence, © Oh My Zsh contributors). The CyberDeck prompt is a re-implementation with its own colours.
- **Fonts** (optional, downloaded at install time, not redistributed in this repo): Orbitron, Rajdhani and Share Tech Mono from Google Fonts, under the SIL Open Font License 1.1. The licence texts are installed next to the fonts.
- **Optional third-party effects** (fetched and built by the user's own installer run): [Better Blur DX](https://github.com/xarblu/kwin-effects-better-blur-dx) and [KDE Rounded Corners](https://github.com/matinlotfali/KDE-Rounded-Corners). See their repositories for licences.
- **Inspiration**: Garuda Linux *Dr460nized* (effects and layout concept), and the cyberpunk genre in general.
