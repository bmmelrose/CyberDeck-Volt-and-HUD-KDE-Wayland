#!/usr/bin/env python3
"""Build every CyberDeck asset into ../themes/.

Usage:  python3 src/build.py [--only hud|volt] [--skip-wallpapers]

Needs: python3, python3-pil (Pillow), librsvg2 + cairo (shared libraries),
       xcursorgen (package x11-apps) for XCursor bitmaps.
The repository ships the built output, so end users never need to run this.
"""
import argparse
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from palettes import PALETTES  # noqa: E402
import aurorae  # noqa: E402
import colors  # noqa: E402
import cursors  # noqa: E402
import icons  # noqa: E402
import kvantum  # noqa: E402
import lnf  # noqa: E402
import plasma_style  # noqa: E402
import terminal  # noqa: E402
import wallpapers  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "themes"))


def fallback_preview(src_jpg, dst, size):
    from PIL import Image
    im = Image.open(src_jpg).convert("RGB")
    im.thumbnail(size)
    im.save(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=list(PALETTES))
    ap.add_argument("--skip-wallpapers", action="store_true",
                    help="reuse wallpapers already present in themes/wallpapers")
    args = ap.parse_args()
    keys = [args.only] if args.only else list(PALETTES)
    for key in keys:
        p = PALETTES[key]
        print("==> %s" % p["name"])
        d = lambda *a: os.path.join(OUT, *a)  # noqa: E731
        os.makedirs(d("color-schemes"), exist_ok=True)
        with open(d("color-schemes", p["scheme"] + ".colors"), "w") as fh:
            fh.write(colors.scheme(p))
        print("    colour scheme")
        target = d("plasma", "desktoptheme", p["lower"])
        if os.path.isdir(target):
            shutil.rmtree(target)
        plasma_style.build(p, d("plasma", "desktoptheme"))
        print("    plasma style")
        target = d("aurorae", p["slug"])
        if os.path.isdir(target):
            shutil.rmtree(target)
        aurorae.build(p, d("aurorae"))
        print("    aurorae decoration")
        kvantum.build(p, d("kvantum"))
        print("    kvantum")
        target = d("icons", p["slug"])
        if os.path.isdir(target):
            shutil.rmtree(target)
        n = icons.build(p, d("icons"))
        print("    icons: %d" % n)
        _, xc = cursors.build(p, d("cursors"))
        print("    cursors (xcursor bitmaps: %s)" % ("yes" if xc else "NO - xcursorgen/librsvg missing"))
        wdir = d("wallpapers", p["slug"])
        if args.skip_wallpapers and os.path.isdir(os.path.join(wdir, "contents", "images")):
            files = [os.path.join(wdir, "contents", "images", f)
                     for f in sorted(os.listdir(os.path.join(wdir, "contents", "images")))]
        else:
            _, files = wallpapers.build(p, d("wallpapers"))
        print("    wallpapers: %d" % len(files))
        lroot = lnf.build_lnf(p, d("plasma", "look-and-feel"), files)
        sroot = lnf.build_sddm(p, d("sddm"), files)
        # previews: real screenshots are produced by tools/dev/render-previews.sh;
        # fall back to the wallpaper so packages are always complete.
        prev_dir = os.path.join(HERE, "..", "screenshots")
        land = [f for f in files if f.endswith("1920x1080.jpg")][0]
        for name, dst, size in (("desktop-%s.png" % key, os.path.join(lroot, "contents", "previews", "preview.png"), (640, 360)),
                                ("desktop-%s.png" % key, os.path.join(lroot, "contents", "previews", "fullscreenpreview.jpg"), (1920, 1080)),
                                ("splash-%s.png" % key, os.path.join(lroot, "contents", "previews", "splash.png"), (640, 360)),
                                ("sddm-%s.png" % key, os.path.join(sroot, "preview.png"), (960, 540))):
            src = os.path.join(prev_dir, name)
            fallback_preview(src if os.path.exists(src) else land, dst, size)
        print("    global theme + splash + sddm")
        terminal.build(p, OUT)
        print("    konsole + zsh")
    print("done -> %s" % OUT)


if __name__ == "__main__":
    main()
