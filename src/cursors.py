"""Cursor theme generator.

Output: <slug>-Cursors/
    index.theme
    cursors_scalable/<name>/{<name>.svg|<name>-NN.svg, metadata.json}   (Plasma >= 6.2)
    cursors/<name>                                                        (XCursor, built with xcursorgen)
    aliases.txt    "alias target" pairs; the installer creates the symlinks
"""
import json
import math
import os
import shutil
import subprocess
import tempfile

import render
import strokefont
from geom import fmt

N = 32  # design grid / nominal size
XSIZES = (24, 32, 48, 64, 96)

ALIASES = {
    "arrow": "default", "left_ptr": "default", "top_left_arrow": "default", "size-bdiag": "default",
    "size-fdiag": "default", "size-hor": "default", "size-ver": "default", "wayland-cursor": "default",
    "hand1": "pointer", "hand2": "pointer", "pointing_hand": "pointer",
    "9d800788f1b08800ae810202380a0822": "pointer", "e29285e634086352946a0e7090d73106": "pointer",
    "ibeam": "text", "xterm": "text",
    "cross": "crosshair", "tcross": "crosshair",
    "watch": "wait",
    "half-busy": "progress", "left_ptr_watch": "progress", "00000000000000020006000e7e9ffc3f": "progress",
    "08e8e1c95fe2fc01f976f1e063a24ccd": "progress", "3ecb610c1bf2410f44200f48c40d3599": "progress",
    "help": "help", "left_ptr_help": "help", "question_arrow": "help", "whats_this": "help",
    "5c6cd98b3f3ebcb1f9c7f1c204630408": "help", "d9ce0ab605698f320427677b458ad60b": "help",
    "circle": "not-allowed", "crossed_circle": "not-allowed", "03b6e0fcb3499374a867c041f52298f0": "not-allowed",
    "forbidden": "no-drop", "dnd-none": "dnd-move",
    "move": "dnd-move", "grabbing": "closedhand", "grab": "openhand",
    "4498f0e0c1937ffe01fd06f973665830": "dnd-move", "9081237383d90e509aa00f00170e968f": "dnd-move",
    "fcf21c00b30f7e3f83fe0dfd12e71cff": "dnd-move",
    "dnd-copy": "copy", "1081e37283d90000800003c07f3ef6bf": "copy", "6407b0e94181790501fd1e167b474872": "copy",
    "b66166c04f8c3109214a4fbd64a50fc8": "copy",
    "link": "alias", "3085a0e285430894940527032f8b26df": "alias", "640fb0e74195791501fd1ed57b41487f": "alias",
    "a2a266d0498c3104214a47bd64ab0fc8": "alias",
    "size_all": "fleur",
    "e-resize": "size_hor", "w-resize": "size_hor", "ew-resize": "size_hor", "h_double_arrow": "size_hor",
    "sb_h_double_arrow": "size_hor",
    "n-resize": "size_ver", "s-resize": "size_ver", "ns-resize": "size_ver", "v_double_arrow": "size_ver",
    "sb_v_double_arrow": "size_ver", "00008160000006810000408080010102": "size_ver",
    "nw-resize": "size_fdiag", "se-resize": "size_fdiag", "nwse-resize": "size_fdiag",
    "ne-resize": "size_bdiag", "sw-resize": "size_bdiag", "nesw-resize": "size_bdiag",
    "split_h": "col-resize", "split_v": "row-resize", "plus": "cell",
}


class Pal:
    def __init__(self, p):
        self.fill = p["void"]
        self.edge = p["primary"]
        self.acc = p["secondary"]
        self.white = p["text"]
        self.neg = p["negative"]


def _outline_path(d, k, width=1.6, fill=None):
    f = fill if fill else k.fill
    return ('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="miter" '
            'stroke-miterlimit="6"/>' % (d, f, k.edge, fmt(width)))


def _line(d, k, w=2.2, col=None):
    """Bright line with dark underlay so it reads on any background."""
    col = col or k.edge
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="square" stroke-linejoin="miter"/>'
            '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="square" stroke-linejoin="miter"/>' % (
                d, k.fill, fmt(w + 2.4), d, col, fmt(w)))


ARROW = "M4,3 L4,26 L10,20.5 L14.5,29 L18.5,27 L14.2,18.8 L22,18.8 Z"


def arrow(k, mirror=False):
    body = _outline_path(ARROW, k) + '<path d="M6.6,9.5 L6.6,18.5" stroke="%s" stroke-width="1.4"/>' % k.acc
    if mirror:
        return '<g transform="translate(%d,0) scale(-1,1)">%s</g>' % (N, body)
    return body


def badge(k, kind):
    x, y = 19, 19
    base = '<rect x="%s" y="%s" width="11" height="11" fill="%s" stroke="%s" stroke-width="1.2"/>' % (
        x, y, k.fill, k.acc)
    if kind == "plus":
        g = '<path d="M21.5,24.5 L27.5,24.5 M24.5,21.5 L24.5,27.5" stroke="%s" stroke-width="1.8"/>' % k.white
    elif kind == "link":
        g = '<path d="M22,27 L27,22 M23.5,22 L27,22 L27,25.5" fill="none" stroke="%s" stroke-width="1.6"/>' % k.white
    elif kind == "menu":
        g = ''.join('<rect x="21.5" y="%s" width="6" height="1.4" fill="%s"/>' % (yy, k.white) for yy in (21.8, 24, 26.2))
    elif kind == "help":
        g = strokefont.text_svg("?", 24.5, 21, 7, k.white, stroke=1.4, anchor="middle")
    elif kind == "no":
        g = ('<circle cx="24.5" cy="24.5" r="3.6" fill="none" stroke="%s" stroke-width="1.5"/>'
             '<path d="M22,27 L27,22" stroke="%s" stroke-width="1.5"/>' % (k.neg, k.neg))
    else:
        g = ""
    return base + g


def spinner(k, cx, cy, r1, r2, phase, n=8):
    out = []
    for i in range(n):
        a0 = math.radians(i * 360.0 / n - 90)
        a1 = a0 + math.radians(360.0 / n * 0.62)
        pts = [(cx + r1 * math.cos(a0), cy + r1 * math.sin(a0)), (cx + r2 * math.cos(a0), cy + r2 * math.sin(a0)),
               (cx + r2 * math.cos(a1), cy + r2 * math.sin(a1)), (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1))]
        d = "M" + " L".join("%s,%s" % (fmt(a), fmt(b)) for a, b in pts) + " Z"
        rel = (i - phase) % n
        op = 1.0 - rel / float(n) * 0.82
        col = k.edge if rel else k.acc
        out.append('<path d="%s" fill="%s" fill-opacity="%s" stroke="%s" stroke-width="0.8"/>' % (d, col, fmt(op), k.fill))
    return "".join(out)


def dbl_arrow(k, angle):
    d = "M6,16 L26,16 M6,16 L11,11 M6,16 L11,21 M26,16 L21,11 M26,16 L21,21"
    return '<g transform="rotate(%s 16 16)">%s</g>' % (fmt(angle), _line(d, k, 2.2))


def side_arrow(k, angle):
    d = "M16,6 L16,24 M16,6 L11,11 M16,6 L21,11 M9,27 L23,27"
    return '<g transform="rotate(%s 16 16)">%s</g>' % (fmt(angle), _line(d, k, 2.2))


def corner_arrow(k, angle):
    d = "M8,8 L22,22 M8,8 L8,15 M8,8 L15,8 M5,5 L5,3 L3,3"
    d = "M9,9 L24,24 M9,9 L9,16 M9,9 L16,9 M4,13 L4,4 L13,4"
    return '<g transform="rotate(%s 16 16)">%s</g>' % (fmt(angle), _line(d, k, 2.2))


def hand(k, kind):
    if kind == "pointer":
        d = ("M11,15 L11,3.5 L12.5,2 L14,2 L15.5,3.5 L15.5,12 L19.5,12 L19.5,13 L23.5,13 L23.5,14 L26,14 "
             "L27.5,15.5 L27.5,24 L24,29 L12.5,29 L9,26 L5,20 L5,17 L7,16 L9,17.5 L11,20 Z")
        extra = _line("M15.5,12.5 L15.5,17 M19.5,13.5 L19.5,17 M23.5,14.5 L23.5,17", k, 1.0, k.acc)
        return _outline_path(d, k) + extra
    if kind == "open":
        d = ("M8,16 L8,9 L9.5,7.5 L11,9 L11,13 L12,13 L12,5.5 L13.5,4 L15,5.5 L15,13 L16,13 L16,5.5 L17.5,4 L19,5.5 "
             "L19,13 L20,13 L20,8 L21.5,6.5 L23,8 L23,16 L25.5,13.5 L27.5,15 L23,23 L21,29 L12,29 L8,24 Z")
        return _outline_path(d, k) + _line("M9,23 L22,23", k, 1.0, k.acc)
    # closed fist
    d = ("M8,17 L8,13 L10,11 L12,12 L12,11 L14,9 L16,10.5 L16,10 L18,8.5 L20,10 L20,11 L22,10 L24,12 L24,20 "
         "L22,27 L12,27 L8,23 Z")
    return _outline_path(d, k) + _line("M12,12.5 L12,16 M16,11 L16,16 M20,11 L20,16", k, 1.0, k.acc)


def build_shapes(p):
    k = Pal(p)
    S = {}

    def add(name, body, hot, frames=None, delay=None):
        S[name] = {"frames": frames or [body], "hot": hot, "delay": delay}

    add("default", arrow(k), (4, 3))
    add("right_ptr", arrow(k, True), (28, 3))
    add("pointer", hand(k, "pointer"), (13, 2))
    add("openhand", hand(k, "open"), (16, 14))
    add("closedhand", hand(k, "closed"), (16, 16))
    add("dnd-move", hand(k, "closed"), (16, 16))
    add("text", _line("M12,4 L20,4 M16,4 L16,28 M12,28 L20,28", k, 2.0), (16, 16))
    add("vertical-text", _line("M4,12 L4,20 M4,16 L28,16 M28,12 L28,20", k, 2.0), (16, 16))
    add("crosshair", _line("M16,3 L16,12 M16,20 L16,29 M3,16 L12,16 M20,16 L29,16", k, 2.0)
        + '<path d="M16,13.5 L18.5,16 L16,18.5 L13.5,16 Z" fill="%s"/>' % k.acc, (16, 16))
    add("cell", _outline_path("M12,4 L20,4 L20,12 L28,12 L28,20 L20,20 L20,28 L12,28 L12,20 L4,20 L4,12 L12,12 Z", k), (16, 16))
    add("color-picker", _outline_path("M6,26 L4,28 L6,28 L16,18 L14,16 Z M14,12 L20,18 L22,16 L20,14 L26,8 L24,6 L18,12 L16,10 Z", k), (4, 28))
    add("pencil", _outline_path("M5,27 L7,21 L22,6 L26,10 L11,25 Z", k) + _line("M19,9 L23,13", k, 1.0, k.acc), (5, 27))
    add("draft", _outline_path("M5,27 L7,21 L22,6 L26,10 L11,25 Z", k) + _line("M19,9 L23,13", k, 1.0, k.acc), (5, 27))
    add("x-cursor", _line("M7,7 L25,25 M25,7 L7,25", k, 3.0), (16, 16))
    add("pirate", _line("M7,7 L25,25 M25,7 L7,25", k, 3.0, k.neg), (16, 16))
    add("not-allowed", '<circle cx="16" cy="16" r="10" fill="%s" fill-opacity="0.6" stroke="%s" stroke-width="5.4"/>'
        '<circle cx="16" cy="16" r="10" fill="none" stroke="%s" stroke-width="3"/>' % (k.fill, k.fill, k.neg)
        + _line("M9,23 L23,9", k, 3.0, k.neg), (16, 16))
    add("no-drop", arrow(k) + badge(k, "no"), (4, 3))
    add("dnd-no-drop", arrow(k) + badge(k, "no"), (4, 3))
    add("copy", arrow(k) + badge(k, "plus"), (4, 3))
    add("alias", arrow(k) + badge(k, "link"), (4, 3))
    add("context-menu", arrow(k) + badge(k, "menu"), (4, 3))
    add("help", arrow(k) + badge(k, "help"), (4, 3))
    add("fleur", _line("M16,4 L16,28 M4,16 L28,16 M16,4 L12,8 M16,4 L20,8 M16,28 L12,24 M16,28 L20,24 "
                       "M4,16 L8,12 M4,16 L8,20 M28,16 L24,12 M28,16 L24,20", k, 2.0), (16, 16))
    add("all-scroll", S["fleur"]["frames"][0], (16, 16))
    add("size_hor", dbl_arrow(k, 0), (16, 16))
    add("size_ver", dbl_arrow(k, 90), (16, 16))
    add("size_fdiag", dbl_arrow(k, 45), (16, 16))
    add("size_bdiag", dbl_arrow(k, -45), (16, 16))
    add("col-resize", _line("M16,6 L16,26", k, 2.0, k.acc) + _line("M4,16 L12,16 M4,16 L8,12 M4,16 L8,20 M28,16 L20,16 M28,16 L24,12 M28,16 L24,20", k, 2.0), (16, 16))
    add("row-resize", _line("M6,16 L26,16", k, 2.0, k.acc) + _line("M16,4 L16,12 M16,4 L12,8 M16,4 L20,8 M16,28 L16,20 M16,28 L12,24 M16,28 L20,24", k, 2.0), (16, 16))
    add("top_side", side_arrow(k, 0), (16, 4))
    add("bottom_side", side_arrow(k, 180), (16, 28))
    add("left_side", side_arrow(k, -90), (4, 16))
    add("right_side", side_arrow(k, 90), (28, 16))
    add("top_left_corner", corner_arrow(k, 0), (4, 4))
    add("top_right_corner", corner_arrow(k, 90), (28, 4))
    add("bottom_right_corner", corner_arrow(k, 180), (28, 28))
    add("bottom_left_corner", corner_arrow(k, 270), (4, 28))
    up = _line("M16,4 L16,28 M16,4 L10,10 M16,4 L22,10", k, 2.4)
    add("up-arrow", up, (16, 4))
    add("center_ptr", up, (16, 4))
    add("down-arrow", '<g transform="rotate(180 16 16)">%s</g>' % up, (16, 28))
    add("left-arrow", '<g transform="rotate(-90 16 16)">%s</g>' % up, (4, 16))
    add("right-arrow", '<g transform="rotate(90 16 16)">%s</g>' % up, (28, 16))
    mag = ('<circle cx="13" cy="13" r="8" fill="%s" stroke="%s" stroke-width="2.2"/>' % (k.fill, k.edge)
           + _line("M19,19 L27,27", k, 3.0))
    add("zoom-in", mag + '<path d="M9.5,13 L16.5,13 M13,9.5 L13,16.5" stroke="%s" stroke-width="1.8"/>' % k.white, (13, 13))
    add("zoom-out", mag + '<path d="M9.5,13 L16.5,13" stroke="%s" stroke-width="1.8"/>' % k.white, (13, 13))
    frames = []
    for i in range(8):
        frames.append(spinner(k, 16, 16, 6, 12, i)
                      + '<path d="M16,13 L19,16 L16,19 L13,16 Z" fill="%s"/>' % k.acc)
    add("wait", None, (16, 16), frames=frames, delay=70)
    pframes = []
    for i in range(8):
        pframes.append(arrow(k) + '<g>%s</g>' % spinner(k, 24, 24, 3.2, 7, i))
    add("progress", None, (4, 3), frames=pframes, delay=70)
    return S


def _svg(body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>\n' % (
        N, N, N, N, body))


def build(p, outdir):
    name = p["slug"] + "-Cursors"
    root = os.path.join(outdir, name)
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(os.path.join(root, "cursors"))
    os.makedirs(os.path.join(root, "cursors_scalable"))
    shapes = build_shapes(p)
    have_xcg = shutil.which("xcursorgen") is not None and render.available()
    tmp = tempfile.mkdtemp(prefix="cdcur-")
    try:
        for cname, spec in shapes.items():
            sdir = os.path.join(root, "cursors_scalable", cname)
            os.makedirs(sdir)
            meta = []
            cfg = []
            nfr = len(spec["frames"])
            for i, body in enumerate(spec["frames"]):
                fname = ("%s.svg" % cname) if nfr == 1 else ("%s-%02d.svg" % (cname, i + 1))
                svg = _svg(body)
                with open(os.path.join(sdir, fname), "w") as fh:
                    fh.write(svg)
                entry = {"filename": fname, "hotspot_x": spec["hot"][0], "hotspot_y": spec["hot"][1],
                         "nominal_size": 24}
                if nfr > 1:
                    entry["delay"] = spec["delay"]
                meta.append(entry)
                if have_xcg:
                    for sz in XSIZES:
                        png = os.path.join(tmp, "%s_%d_%02d.png" % (cname, sz, i))
                        render.svg_to_png(svg, png, sz, sz)
                        hx = int(round(spec["hot"][0] * sz / float(N)))
                        hy = int(round(spec["hot"][1] * sz / float(N)))
                        line = "%d %d %d %s" % (sz, min(hx, sz - 1), min(hy, sz - 1), png)
                        if nfr > 1:
                            line += " %d" % spec["delay"]
                        cfg.append(line)
            with open(os.path.join(sdir, "metadata.json"), "w") as fh:
                json.dump(meta, fh, indent=4)
            if have_xcg:
                cfgf = os.path.join(tmp, cname + ".cfg")
                with open(cfgf, "w") as fh:
                    fh.write("\n".join(cfg) + "\n")
                subprocess.check_call(["xcursorgen", cfgf, os.path.join(root, "cursors", cname)])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(root, "aliases.txt"), "w") as fh:
        for a, t in sorted(ALIASES.items()):
            if t in shapes and a not in shapes:
                fh.write("%s %s\n" % (a, t))
    with open(os.path.join(root, "index.theme"), "w") as fh:
        fh.write("[Icon Theme]\nName=%s Cursors\nComment=Original angular neon cursors (%s)\n"
                 "Inherits=breeze_cursors\n" % (p["name"], p["name"]))
    return root, have_xcg
