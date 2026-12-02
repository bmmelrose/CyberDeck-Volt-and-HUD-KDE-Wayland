"""Aurorae (SVG window decoration) generator."""
import json
import os

from geom import (Layer, chamfer_rect, emit_layers_clipped, frame_svg_pieces, slice_rects,
                  svg_doc, fmt, offset_convex, SQ2)
from palettes import hex_to_rgb
import strokefont

PAD = 14          # glow / shadow padding (rendered as KWin decoration shadow)
BORDER = 2        # visible side / bottom border
TITLE_EDGE_TOP = 4
TITLE_H = 26
TITLE_EDGE_BOTTOM = 4
BTN_W, BTN_H = 30, 24


def _rgba(h, a=255):
    r, g, b = hex_to_rgb(h)
    return "%d,%d,%d,%d" % (r, g, b, a)


def _glow_layers(x0, y0, x1, y1, color, base_alpha, steps=7, step=2.0, dark=0.35):
    """Stepped outer glow: concentric rings outside the window box."""
    layers = []
    for i in range(steps):
        d0, d1 = i * step, (i + 1) * step
        outer = [(x0 - d1, y0 - d1), (x1 + d1, y0 - d1), (x1 + d1, y1 + d1), (x0 - d1, y1 + d1)]
        inner = [(x0 - d0, y0 - d0), (x1 + d0, y0 - d0), (x1 + d0, y1 + d0), (x0 - d0, y1 + d0)]
        f = (1.0 - i / float(steps)) ** 2
        layers.append(Layer([outer, inner], "#000000", dark * f, "evenodd"))
        layers.append(Layer([outer, inner], color, base_alpha * f, "evenodd"))
    return layers


def decoration_layers(p, x0, y0, W, H, active):
    """Layers for the full (non maximised) decoration drawn at nominal size."""
    bx0, by0 = x0 + PAD, y0 + PAD
    bx1, by1 = x0 + W - PAD, y0 + H - PAD
    title_bottom = by0 + TITLE_EDGE_TOP + TITLE_H + TITLE_EDGE_BOTTOM
    accent = p["primary"] if active else p["line"]
    rail2 = p["secondary"] if active else p["line"]
    layers = []
    layers += _glow_layers(bx0, by0, bx1, by1, p["primary"] if active else "#000000",
                           0.20 if active else 0.0, dark=0.45 if active else 0.38)
    # title bar fill
    layers.append(Layer([[(bx0, by0), (bx1, by0), (bx1, title_bottom), (bx0, title_bottom)]],
                        p["void"] if active else p["bg"], 0.96))
    # faint scanline band in the title bar (uniform horizontally)
    for yy in range(int(by0) + 8, int(title_bottom) - 2, 4):
        layers.append(Layer([[(bx0, yy), (bx1, yy), (bx1, yy + 1), (bx0, yy + 1)]], p["text"], 0.025))
    # side + bottom border band
    layers.append(Layer([[(bx0, title_bottom), (bx0 + BORDER, title_bottom), (bx0 + BORDER, by1), (bx0, by1)]],
                        accent, 0.55 if active else 0.9))
    layers.append(Layer([[(bx1 - BORDER, title_bottom), (bx1, title_bottom), (bx1, by1), (bx1 - BORDER, by1)]],
                        accent, 0.55 if active else 0.9))
    layers.append(Layer([[(bx0, by1 - BORDER), (bx1, by1 - BORDER), (bx1, by1), (bx0, by1)]],
                        accent, 0.55 if active else 0.9))
    # neon top line
    layers.append(Layer([[(bx0, by0), (bx1, by0), (bx1, by0 + 2), (bx0, by0 + 2)]], accent, 1.0))
    # title separator
    layers.append(Layer([[(bx0, title_bottom - 1), (bx1, title_bottom - 1), (bx1, title_bottom), (bx0, title_bottom)]],
                        accent, 0.6 if active else 0.5))
    # title rails: full-height bright bars on both sides of the title bar
    layers.append(Layer([[(bx0, by0), (bx0 + BORDER, by0), (bx0 + BORDER, title_bottom), (bx0, title_bottom)]],
                        accent, 1.0))
    layers.append(Layer([[(bx1 - BORDER, by0), (bx1, by0), (bx1, title_bottom), (bx1 - BORDER, title_bottom)]],
                        rail2, 1.0))
    return layers


def _maximized_center(p, ox, oy, w, active, prefix):
    h = TITLE_EDGE_TOP + TITLE_H + TITLE_EDGE_BOTTOM
    accent = p["primary"] if active else p["line"]
    parts = ['<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="0.97"/>' % (
        fmt(ox), fmt(oy), fmt(w), fmt(h), p["void"] if active else p["bg"])]
    for yy in range(8, h - 2, 4):
        parts.append('<rect x="%s" y="%s" width="%s" height="1" fill="%s" fill-opacity="0.025"/>' % (
            fmt(ox), fmt(oy + yy), fmt(w), p["text"]))
    parts.append('<rect x="%s" y="%s" width="%s" height="1" fill="%s" fill-opacity="0.6"/>' % (
        fmt(ox), fmt(oy + h - 1), fmt(w), accent))
    out = ['<g id="%s-center"><rect x="%s" y="%s" width="%s" height="%s" fill="#000" fill-opacity="0"/>%s</g>' % (
        prefix, fmt(ox), fmt(oy), fmt(w), fmt(h), "".join(parts))]
    # tiny transparent border pieces so FrameSvg sees a complete frame
    for i, piece in enumerate(("top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright")):
        out.append('<rect id="%s-%s" x="%s" y="%s" width="1" height="1" fill="#000" fill-opacity="0"/>' % (
            prefix, piece, fmt(ox + w + 4 + i * 3), fmt(oy)))
    return out


def decoration_svg(p):
    cl = cr = cb = PAD + BORDER
    ct = PAD + TITLE_EDGE_TOP + TITLE_H + TITLE_EDGE_BOTTOM
    mid = 24
    body = []
    x = 0
    for prefix, active in (("decoration", True), ("decoration-inactive", False)):
        W, H = cl + mid + cr, ct + mid + cb
        layers = decoration_layers(p, x, 0, W, H, active)
        rects = slice_rects(x, 0, cl, ct, cr, cb, mid, mid)
        body += frame_svg_pieces(prefix, layers, rects)
        x += W + 20
    yb = 160
    body += _maximized_center(p, 0, yb, 60, True, "decoration-maximized")
    body += _maximized_center(p, 120, yb, 60, False, "decoration-maximized-inactive")
    return svg_doc(x + 20, yb + 60, body)


# ------------------------------------------------------------------ buttons
def _glyph(kind, cx, cy, col, w=2.0):
    s = 'fill="none" stroke="%s" stroke-width="%s" stroke-linecap="square" stroke-linejoin="miter"' % (col, fmt(w))
    if kind == "close":
        return '<path d="M%s,%s L%s,%s M%s,%s L%s,%s" %s/>' % (
            fmt(cx - 5), fmt(cy - 5), fmt(cx + 5), fmt(cy + 5), fmt(cx + 5), fmt(cy - 5), fmt(cx - 5), fmt(cy + 5), s)
    if kind == "minimize":
        return '<path d="M%s,%s L%s,%s" %s/>' % (fmt(cx - 6), fmt(cy + 4), fmt(cx + 6), fmt(cy + 4), s)
    if kind == "maximize":
        return ('<path d="M%s,%s L%s,%s L%s,%s L%s,%s Z" %s/>' % (
            fmt(cx - 5), fmt(cy - 5), fmt(cx + 5), fmt(cy - 5), fmt(cx + 5), fmt(cy + 5), fmt(cx - 5), fmt(cy + 5), s)
            + '<rect x="%s" y="%s" width="10" height="2.5" fill="%s"/>' % (fmt(cx - 5), fmt(cy - 5), col))
    if kind == "restore":
        return ('<path d="M%s,%s L%s,%s L%s,%s" %s/>' % (
            fmt(cx - 2), fmt(cy - 6), fmt(cx + 6), fmt(cy - 6), fmt(cx + 6), fmt(cy + 2), s)
            + '<path d="M%s,%s L%s,%s L%s,%s L%s,%s Z" %s/>' % (
                fmt(cx - 6), fmt(cy - 2), fmt(cx + 2), fmt(cy - 2), fmt(cx + 2), fmt(cy + 6), fmt(cx - 6), fmt(cy + 6), s))
    if kind == "alldesktops":
        return ('<path d="M%s,%s L%s,%s L%s,%s L%s,%s Z" %s/>' % (
            fmt(cx), fmt(cy - 6), fmt(cx + 6), fmt(cy), fmt(cx), fmt(cy + 6), fmt(cx - 6), fmt(cy), s)
            + '<rect x="%s" y="%s" width="4" height="4" fill="%s"/>' % (fmt(cx - 2), fmt(cy - 2), col))
    if kind == "keepabove":
        return '<path d="M%s,%s L%s,%s L%s,%s M%s,%s L%s,%s" %s/>' % (
            fmt(cx - 5), fmt(cy + 1), fmt(cx), fmt(cy - 4), fmt(cx + 5), fmt(cy + 1),
            fmt(cx - 6), fmt(cy - 7), fmt(cx + 6), fmt(cy - 7), s)
    if kind == "keepbelow":
        return '<path d="M%s,%s L%s,%s L%s,%s M%s,%s L%s,%s" %s/>' % (
            fmt(cx - 5), fmt(cy - 1), fmt(cx), fmt(cy + 4), fmt(cx + 5), fmt(cy - 1),
            fmt(cx - 6), fmt(cy + 7), fmt(cx + 6), fmt(cy + 7), s)
    if kind == "shade":
        return '<path d="M%s,%s L%s,%s M%s,%s L%s,%s L%s,%s" %s/>' % (
            fmt(cx - 6), fmt(cy - 5), fmt(cx + 6), fmt(cy - 5),
            fmt(cx - 5), fmt(cy + 4), fmt(cx), fmt(cy - 1), fmt(cx + 5), fmt(cy + 4), s)
    if kind == "help":
        return strokefont.text_svg("?", cx, cy - 6, 12, col, stroke=2, anchor="middle")
    raise ValueError(kind)


def _btn_bg(ox, oy, fill, fop, ring, rop):
    cuts = {"tl": 5, "br": 5}
    x0, y0, w, h = ox + 2, oy + 2, BTN_W - 4, BTN_H - 4
    outer = chamfer_rect(x0, y0, w, h, cuts)
    inner = offset_convex(outer, 1.2)
    out = ""
    if fill and fop > 0:
        out += '<path d="M%s Z" fill="%s" fill-opacity="%s"/>' % (
            " L".join("%s,%s" % (fmt(a), fmt(b)) for a, b in inner), fill, fmt(fop))
    if ring and rop > 0:
        out += '<path d="M%s Z M%s Z" fill="%s" fill-opacity="%s" fill-rule="evenodd"/>' % (
            " L".join("%s,%s" % (fmt(a), fmt(b)) for a, b in outer),
            " L".join("%s,%s" % (fmt(a), fmt(b)) for a, b in inner), ring, fmt(rop))
    return out


def button_svg(p, kind):
    states = []
    P = p["primary"]
    neg = p["negative"]
    hover_fill = neg if kind == "close" else P
    hover_glyph = p["void"] if kind == "close" else p["primary_hi"]
    # (prefix, bg_fill, fill_op, ring, ring_op, glyph colour, glyph opacity)
    states = [
        ("active", None, 0, None, 0, p["text"], 1.0),
        ("hover", hover_fill, 0.85 if kind == "close" else 0.22, hover_fill, 1.0, hover_glyph, 1.0),
        ("pressed", hover_fill, 0.55, hover_fill, 1.0, p["void"] if kind == "close" else p["text"], 1.0),
        ("deactivated", None, 0, None, 0, p["text_faint"], 0.6),
        ("inactive", None, 0, None, 0, p["text_dim"], 1.0),
        ("hover-inactive", hover_fill, 0.6 if kind == "close" else 0.18, hover_fill, 0.8, hover_glyph, 1.0),
        ("pressed-inactive", hover_fill, 0.45, hover_fill, 0.8, p["text"], 1.0),
        ("deactivated-inactive", None, 0, None, 0, p["text_faint"], 0.5),
    ]
    body = []
    for i, (pre, fill, fop, ring, rop, gcol, gop) in enumerate(states):
        ox, oy = i * (BTN_W + 6), 0
        g = _glyph(kind, ox + BTN_W / 2.0, oy + BTN_H / 2.0, gcol)
        if gop < 1:
            g = '<g opacity="%s">%s</g>' % (fmt(gop), g)
        body.append('<g id="%s-center"><rect x="%s" y="%s" width="%d" height="%d" fill="#000" fill-opacity="0"/>%s%s</g>' % (
            pre, fmt(ox), fmt(oy), BTN_W, BTN_H, _btn_bg(ox, oy, fill, fop, ring, rop), g))
    return svg_doc(len(states) * (BTN_W + 6), BTN_H, body)


def rc(p):
    return "\n".join([
        "[General]",
        "ActiveTextColor=%s" % _rgba(p["text"]),
        "InactiveTextColor=%s" % _rgba(p["text_dim"]),
        "TitleAlignment=Left",
        "TitleVerticalAlignment=Center",
        "Animation=120",
        "UseTextShadow=false",
        "Shadow=true",
        "HaloActive=false",
        "HaloInactive=false",
        "DecorationPosition=0",
        "",
        "[Layout]",
        "BorderLeft=%d" % BORDER,
        "BorderRight=%d" % BORDER,
        "BorderBottom=%d" % BORDER,
        "TitleEdgeTop=%d" % TITLE_EDGE_TOP,
        "TitleEdgeBottom=%d" % TITLE_EDGE_BOTTOM,
        "TitleEdgeLeft=8",
        "TitleEdgeRight=8",
        "TitleEdgeTopMaximized=%d" % TITLE_EDGE_TOP,
        "TitleEdgeBottomMaximized=%d" % TITLE_EDGE_BOTTOM,
        "TitleEdgeLeftMaximized=8",
        "TitleEdgeRightMaximized=8",
        "TitleBorderLeft=10",
        "TitleBorderRight=10",
        "TitleHeight=%d" % TITLE_H,
        "ButtonWidth=%d" % BTN_W,
        "ButtonHeight=%d" % BTN_H,
        "ButtonSpacing=2",
        "ButtonMarginTop=1",
        "ButtonMarginTopMaximized=1",
        "ExplicitButtonSpacer=10",
        "PaddingTop=%d" % PAD,
        "PaddingBottom=%d" % PAD,
        "PaddingLeft=%d" % PAD,
        "PaddingRight=%d" % PAD,
        "",
    ])


def build(p, outdir):
    root = os.path.join(outdir, p["slug"])
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "decoration.svg"), "w") as fh:
        fh.write(decoration_svg(p))
    for kind in ("close", "minimize", "maximize", "restore", "alldesktops", "keepabove",
                 "keepbelow", "shade", "help"):
        with open(os.path.join(root, kind + ".svg"), "w") as fh:
            fh.write(button_svg(p, kind))
    with open(os.path.join(root, p["slug"] + "rc"), "w") as fh:
        fh.write(rc(p))
    desc = "%s window decoration - neon rails, stepped glow" % p["name"]
    with open(os.path.join(root, "metadata.desktop"), "w") as fh:
        fh.write("[Desktop Entry]\nName=%s\nComment=%s\n"
                 "X-KDE-PluginInfo-Author=CyberDeck Project\n"
                 "X-KDE-PluginInfo-Name=%s\nX-KDE-PluginInfo-Version=1.0.0\n"
                 "X-KDE-PluginInfo-Category=\nX-KDE-PluginInfo-License=GPL-3.0-or-later\n"
                 "X-KDE-PluginInfo-EnabledByDefault=true\n" % (p["name"], desc, p["slug"]))
    with open(os.path.join(root, "metadata.json"), "w") as fh:
        json.dump({"KPackageStructure": "KWin/Aurorae",
                   "KPlugin": {"Authors": [{"Name": "CyberDeck Project"}], "Description": desc,
                               "Id": p["slug"], "License": "GPL-3.0-or-later", "Name": p["name"],
                               "Version": "1.0.0"}}, fh, indent=4)
    return root
