#!/usr/bin/env python3
"""Developer tool: structural checks of the built themes/ tree.

  * every SVG / SVGZ parses as XML, no duplicate element ids
  * Plasma frames: every prefix that exists has all nine pieces
  * Kvantum: every element named in the kvconfig exists in the SVG
  * Aurorae: decoration + every button has the required state prefixes
  * cursors: every alias points at a real cursor, every cursor has XCursor data
  * icon themes: index.theme directories exist
  * install.sh passes `bash -n`, all Python sources compile

Exit status is non-zero when a problem is found.
"""
import configparser
import glob
import gzip
import os
import re
import subprocess
import sys
import xml.dom.minidom

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
T = os.path.join(ROOT, "themes")
PIECES = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")
problems = []


def bad(msg):
    problems.append(msg)


def svg_ids(path):
    data = gzip.open(path).read() if path.endswith(".svgz") else open(path, "rb").read()
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:  # noqa: BLE001
        bad("XML error %s: %s" % (os.path.relpath(path, ROOT), e))
        return []
    return re.findall(r'\bid="([^"]+)"', data.decode("utf-8", "replace"))


def check_svgs():
    n = 0
    for path in glob.glob(os.path.join(T, "**", "*.svg*"), recursive=True):
        ids = svg_ids(path)
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            bad("duplicate ids in %s: %s" % (os.path.relpath(path, ROOT), sorted(dup)[:5]))
        n += 1
    return n


def check_plasma():
    for theme in glob.glob(os.path.join(T, "plasma", "desktoptheme", "*")):
        for path in glob.glob(os.path.join(theme, "**", "*.svg"), recursive=True):
            ids = set(svg_ids(path))
            prefixes = set()
            for i in ids:
                m = re.match(r"^(.*?)-?(topleft|topright|bottomleft|bottomright|top|bottom|left|right|center)$", i)
                if m and not i.startswith(("hint-", "shadow-hint")) and "-hint-" not in i:
                    prefixes.add(m.group(1))
            for pre in prefixes:
                names = [(pre + "-" + p) if pre else p for p in PIECES]
                if any(n in ids for n in names) and not all(n in ids for n in names):
                    missing = [n for n in names if n not in ids]
                    # single elements such as "horizontal-slider-handle" are not frames
                    if len(missing) < 9 and not pre.endswith(("slider", "line")):
                        bad("%s: frame '%s' incomplete, missing %s" % (os.path.relpath(path, ROOT), pre, missing))
        for req in ("metadata.json", "colors", "plasmarc", "dialogs/background.svg", "widgets/panel-background.svg"):
            if not os.path.exists(os.path.join(theme, req)):
                bad("%s missing %s" % (theme, req))


def check_kvantum():
    for d in glob.glob(os.path.join(T, "kvantum", "*")):
        name = os.path.basename(d)
        cfg_path = os.path.join(d, name + ".kvconfig")
        ids = set(svg_ids(os.path.join(d, name + ".svg")))
        cp = configparser.RawConfigParser(strict=False, interpolation=None)
        cp.optionxform = str
        cp.read(cfg_path)
        for sec in cp.sections():
            items = dict(cp.items(sec))
            # resolve inheritance one level for frame/interior flags
            parent = dict(cp.items(items["inherits"])) if "inherits" in items and cp.has_section(items["inherits"]) else {}
            merged = dict(parent, **items)
            if merged.get("interior", "false") == "true" and merged.get("interior.element"):
                el = merged["interior.element"]
                if el + "-normal" not in ids and el not in ("checkbox", "radio", "slidercursor"):
                    bad("kvantum %s [%s]: interior element '%s-normal' missing" % (name, sec, el))
                if el == "checkbox" and "checkbox-checked-normal" not in ids:
                    bad("kvantum %s: checkbox elements missing" % name)
            if merged.get("frame", "false") == "true" and merged.get("frame.element"):
                el = merged["frame.element"]
                if el + "-normal-top" not in ids:
                    bad("kvantum %s [%s]: frame element '%s-normal-*' missing" % (name, sec, el))
        for d_ in ("up", "down", "left", "right"):
            if "arrow-%s-normal" % d_ not in ids:
                bad("kvantum %s: arrow-%s-normal missing" % (name, d_))


def check_aurorae():
    for d in glob.glob(os.path.join(T, "aurorae", "*")):
        name = os.path.basename(d)
        ids = set(svg_ids(os.path.join(d, "decoration.svg")))
        for pre in ("decoration", "decoration-inactive"):
            for p in PIECES:
                if "%s-%s" % (pre, p) not in ids:
                    bad("aurorae %s: %s-%s missing" % (name, pre, p))
        for pre in ("decoration-maximized", "decoration-maximized-inactive"):
            if pre + "-center" not in ids:
                bad("aurorae %s: %s-center missing" % (name, pre))
        for btn in ("close", "minimize", "maximize", "restore", "alldesktops", "keepabove", "keepbelow", "shade", "help"):
            bids = set(svg_ids(os.path.join(d, btn + ".svg")))
            for st in ("active", "hover", "pressed", "inactive", "deactivated"):
                if st + "-center" not in bids:
                    bad("aurorae %s: %s.svg lacks %s-center" % (name, btn, st))
        if not os.path.exists(os.path.join(d, name + "rc")):
            bad("aurorae %s: rc file missing" % name)


def check_cursors():
    for d in glob.glob(os.path.join(T, "cursors", "*")):
        real = set(os.listdir(os.path.join(d, "cursors")))
        scal = set(os.listdir(os.path.join(d, "cursors_scalable")))
        if real != scal:
            bad("cursors %s: xcursor/scalable sets differ: %s" % (d, sorted(real ^ scal)[:6]))
        with open(os.path.join(d, "aliases.txt")) as fh:
            for line in fh:
                a, t = line.split()
                if t not in real:
                    bad("cursors %s: alias %s -> missing %s" % (os.path.basename(d), a, t))
        for c in scal:
            if not os.path.exists(os.path.join(d, "cursors_scalable", c, "metadata.json")):
                bad("cursors %s: %s/metadata.json missing" % (os.path.basename(d), c))


def check_icons():
    for d in glob.glob(os.path.join(T, "icons", "*")):
        cp = configparser.RawConfigParser(strict=False, interpolation=None)
        cp.read(os.path.join(d, "index.theme"))
        for sub in cp.get("Icon Theme", "Directories").split(","):
            if not os.path.isdir(os.path.join(d, sub)):
                bad("icons %s: directory %s missing" % (d, sub))


def check_code():
    r = subprocess.run(["bash", "-n", os.path.join(ROOT, "install.sh")], capture_output=True, text=True)
    if r.returncode:
        bad("install.sh syntax: " + r.stderr.strip())
    for f in glob.glob(os.path.join(ROOT, "src", "*.py")) + glob.glob(os.path.join(ROOT, "tools", "**", "*.py"), recursive=True):
        try:
            with open(f, encoding="utf-8") as fh:
                compile(fh.read(), f, "exec")
        except SyntaxError as e:
            bad("python: %s" % e)


def main():
    n = check_svgs()
    check_plasma()
    check_kvantum()
    check_aurorae()
    check_cursors()
    check_icons()
    check_code()
    print("checked %d SVG files" % n)
    if problems:
        for p in problems:
            print("PROBLEM:", p)
        print("%d problem(s)" % len(problems))
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
