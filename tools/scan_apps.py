#!/usr/bin/env python3
"""Generate CyberDeck icons for every installed application that the curated
icon set does not already cover.

* Scans all XDG application directories (system, user, Flatpak, Snap).
* For each desktop entry whose Icon= is a theme name not present in the
  installed icon theme, writes a matching icon (glyph chosen from the entry's
  Categories=, tag derived from its Name=).
* For entries whose Icon= is an absolute file path (icon themes cannot
  override those) it can optionally create a per-user override .desktop file
  in ~/.local/share/applications that points at a generated icon.  Existing
  user files are never touched.  Every created override is listed in the
  manifest so the uninstaller can remove exactly those files.

Usage:
  scan_apps.py --palette hud|volt --theme-dir ~/.local/share/icons/CyberDeck-HUD
               [--override-abs] [--manifest FILE] [--dry-run] [--quiet]
"""
import argparse
import configparser
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from palettes import PALETTES  # noqa: E402
import icons  # noqa: E402
from appdb import DENY_PREFIXES  # noqa: E402

MARK = "X-CyberDeck-IconOverride"


def app_dirs():
    home = os.path.expanduser("~")
    dirs = []
    xdg_data_home = os.environ.get("XDG_DATA_HOME", os.path.join(home, ".local", "share"))
    xdg_data_dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    for base in [xdg_data_home] + xdg_data_dirs + [
            "/var/lib/flatpak/exports/share", os.path.join(home, ".local/share/flatpak/exports/share"),
            "/var/lib/snapd/desktop"]:
        d = os.path.join(base, "applications")
        if base and os.path.isdir(d) and d not in dirs:
            dirs.append(d)
    return dirs


def read_entry(path):
    cp = configparser.RawConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            cp.read_file(fh)
    except (configparser.Error, OSError, UnicodeDecodeError):
        return None
    if not cp.has_section("Desktop Entry"):
        return None
    e = dict(cp.items("Desktop Entry"))
    if e.get("Type", "Application") != "Application" or e.get("Hidden", "false").lower() == "true":
        return None
    # only applications that appear in menus/launchers (skips KCM modules,
    # helpers, mime handlers ...)
    if e.get("NoDisplay", "false").lower() == "true":
        return None
    return e


def generic_icon_names():
    """Names Breeze uses for actions, status, places, devices, categories ...
    A plate icon under such a name would replace that icon everywhere
    (toolbars, dialogs), so apps using them get a per-app override instead."""
    names = set()
    contexts = ("actions", "status", "places", "devices", "mimetypes", "emblems", "emotes",
                "animations", "preferences", "categories", "applets")
    for theme in ("breeze-dark", "breeze"):
        for base in ("/usr/share/icons", os.path.expanduser("~/.local/share/icons")):
            for ctx in contexts:
                for f in glob.glob(os.path.join(base, theme, ctx, "*", "*")):
                    names.add(os.path.splitext(os.path.basename(f))[0])
    return names


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-") or "app"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--palette", required=True, choices=list(PALETTES))
    ap.add_argument("--theme-dir", required=True)
    ap.add_argument("--override-desktop", "--override-abs", dest="override", action="store_true",
                    help="create ~/.local/share/applications overrides for apps whose Icon= is an "
                         "absolute path or a generic action icon (theme lookups cannot restyle those)")
    ap.add_argument("--manifest", help="append created override files to this file")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    p = PALETTES[a.palette]
    curated = icons.icon_index()
    generic_names = generic_icon_names()
    apps_dir = os.path.join(os.path.expanduser(a.theme_dir), "scalable", "apps")
    if not os.path.isdir(apps_dir) and not a.dry_run:
        sys.exit("icon theme not installed at %s" % a.theme_dir)
    existing = set()
    if os.path.isdir(os.path.expanduser(a.theme_dir)):
        for f in glob.glob(os.path.join(os.path.expanduser(a.theme_dir), "scalable", "*", "*.svg")):
            existing.add(os.path.splitext(os.path.basename(f))[0])
    user_apps = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")), "applications")
    seen_ids = set()
    generated, overrides, skipped = [], [], []
    for d in app_dirs():
        for path in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            did = os.path.basename(path)
            if did in seen_ids:      # first directory in XDG order wins
                continue
            seen_ids.add(did)
            e = read_entry(path)
            if not e:
                continue
            icon = e.get("Icon", "").strip()
            name = e.get("Name", did[:-8])
            cats = e.get("Categories", "")
            if not icon:
                continue
            if did[:-8] in curated:
                glyph, tag = curated[did[:-8]]
            else:
                glyph = icons.glyph_from_categories(cats)
                tag = icons.tag_from_name(name)
            icon_name = icon[:-4] if icon.endswith((".png", ".svg", ".xpm")) else icon
            if not os.path.isabs(icon) and ("/" in icon_name or icon_name in (".", "..")):
                skipped.append((did, "invalid icon name '%s'" % icon))
                continue
            generic = ((not os.path.isabs(icon)) and icon_name not in existing
                       and (icon_name.startswith(DENY_PREFIXES) or icon_name in generic_names))
            if os.path.isabs(icon) or generic:
                why = "absolute icon path" if os.path.isabs(icon) else "generic system icon '%s'" % icon_name
                if not a.override:
                    skipped.append((did, why))
                    continue
                if os.path.dirname(path) == user_apps:
                    skipped.append((did, "user-owned desktop file"))
                    continue
                target = os.path.join(user_apps, did)
                if os.path.exists(target):
                    skipped.append((did, "user override already exists"))
                    continue
                new_icon = "cyberdeck-" + safe_name(did[:-8])
                if not a.dry_run:
                    with open(os.path.join(apps_dir, new_icon + ".svg"), "w") as fh:
                        fh.write(icons.app_icon_svg(p, glyph, tag))
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        lines = fh.read().splitlines()
                    out, in_main = [], False
                    for ln in lines:
                        s = ln.strip()
                        if s.startswith("[") and s.endswith("]"):
                            if in_main:
                                out.append("%s=true" % MARK)
                            in_main = (s == "[Desktop Entry]")
                        if in_main and re.match(r"^Icon(\[[^\]]*\])?\s*=", ln):
                            # localized Icon[xx]= keys must point at the themed icon too
                            ln = re.sub(r"=.*$", "=" + new_icon, ln, count=1)
                        out.append(ln)
                    if in_main:
                        out.append("%s=true" % MARK)
                    os.makedirs(user_apps, exist_ok=True)
                    with open(target, "w", encoding="utf-8") as fh:
                        fh.write("\n".join(out) + "\n")
                    if a.manifest:
                        with open(a.manifest, "a") as mf:
                            mf.write(target + "\n")
                overrides.append((did, new_icon))
                continue
            if icon_name in existing:
                continue
            if not a.dry_run:
                with open(os.path.join(apps_dir, icon_name + ".svg"), "w") as fh:
                    fh.write(icons.app_icon_svg(p, glyph, tag))
            existing.add(icon_name)
            generated.append((icon_name, glyph, tag))
    if not a.quiet:
        for n, g, t in generated:
            print("  + icon   %-40s [%s/%s]" % (n, g, t))
        for did, n in overrides:
            print("  + override %-38s -> %s" % (did, n))
        for did, why in skipped:
            print("  - skip   %-40s (%s)" % (did, why))
    print("generated %d icon(s), %d override(s), skipped %d" % (len(generated), len(overrides), len(skipped)))


if __name__ == "__main__":
    main()
