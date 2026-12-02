"""Plasma Style (desktoptheme) generator.

Produces <outdir>/<lower>/ with metadata.json, plasmarc, colors and the SVGs
used by panels, popups, tooltips, task manager, PlasmaComponents controls,
plus translucent/ (blur available), opaque/ (no compositing) and solid/
variants.  Files that are not provided fall back to Breeze automatically.
"""
import json
import os

from geom import (SQ2, Atlas, GradientBank, Layer, chamfer_frame_layers, chamfer_rect,
                  clip_poly, frame_svg_pieces, hint_rect, shadow_pieces, slice_rects, svg_doc, fmt)
import colors as colormod

ALL = ("top", "right", "bottom", "left")


def _corner_band(corner, x0, y0, x1, y1, k, t):
    r = t * SQ2
    if corner == "tl":
        return [(x0, y0 + k), (x0 + k, y0), (x0 + k + r, y0), (x0, y0 + k + r)]
    if corner == "tr":
        return [(x1 - k, y0), (x1, y0 + k), (x1, y0 + k + r), (x1 - k - r, y0)]
    if corner == "br":
        return [(x1, y1 - k), (x1 - k, y1), (x1 - k - r, y1), (x1, y1 - k - r)]
    return [(x0 + k, y1), (x0, y1 - k), (x0, y1 - k - r), (x0 + k + r, y1)]


def _tick(corner, x0, y0, x1, y1, k, c, th):
    """thick segment on the horizontal edge right after a chamfer"""
    if corner == "tl":
        return [(x0 + k, y0), (x0 + c, y0), (x0 + c, y0 + th), (x0 + k + th, y0 + th)]
    if corner == "tr":
        return [(x1 - c, y0), (x1 - k, y0), (x1 - k - th, y0 + th), (x1 - c, y0 + th)]
    if corner == "br":
        return [(x1 - c, y1 - th), (x1 - k - th, y1 - th), (x1 - k, y1), (x1 - c, y1)]
    return [(x0 + k + th, y1 - th), (x0 + c, y1 - th), (x0 + c, y1), (x0 + k, y1)]


class Frame:
    """Declarative description of one 9-slice frame."""

    def __init__(self, prefix, c, k=0, cuts=None, fill=None, fill_op=0.0, border=None,
                 border_op=0.0, bw=1.0, sides=ALL, band=None, tick=None, indicator=None,
                 margins=None, mid=None, insets=None, extra=None):
        self.prefix = prefix
        self.c = c if isinstance(c, (tuple, list)) else (c, c, c, c)  # l,t,r,b
        self.k = k
        self.cuts = cuts
        self.fill, self.fill_op = fill, fill_op
        self.border, self.border_op, self.bw = border, border_op, bw
        self.sides = sides
        self.band = band          # (colour, thickness)
        self.tick = tick          # (colour, thickness)
        self.indicator = indicator  # (side, colour, opacity, thickness)
        self.margins = margins
        self.insets = insets
        self.mid = mid or max(self.c) or 4
        self.extra = extra or []


def render_frame(p, f, atlas):
    cl, ct, cr, cb = f.c
    W, H = cl + f.mid + cr, ct + f.mid + cb
    ox, oy = atlas.place(W, H + 12)
    x0, y0, x1, y1 = ox, oy, ox + W, oy + H
    cuts = f.cuts if f.cuts is not None else {c: f.k for c in p["cuts"]} if f.k else {}
    layers = chamfer_frame_layers(x0, y0, W, H, cuts, f.fill, f.fill_op, f.border, f.border_op,
                                  f.bw, f.sides)
    outer = chamfer_rect(x0, y0, W, H, cuts)
    if f.indicator:
        side, col, op, th = f.indicator
        r = {"top": (x0, y0, x1, y0 + th), "bottom": (x0, y1 - th, x1, y1),
             "left": (x0, y0, x0 + th, y1), "right": (x1 - th, y0, x1, y1)}[side]
        poly = clip_poly(outer, r)
        if poly:
            layers.append(Layer([poly], col, op))
    if f.band:
        col, t = f.band
        corner = p["accent_corner"]
        if corner in cuts:
            kk = cuts[corner]
            need = kk + t * SQ2
            assert need <= min(f.c) + 1e-6, "band does not fit corner (%s)" % f.prefix
            layers.append(Layer([_corner_band(corner, x0, y0, x1, y1, kk, t)], col, 1.0))
    if f.tick:
        col, th = f.tick
        for corner in cuts:
            if corner == p["accent_corner"]:
                continue
            kk = cuts[corner]
            c_here = cl if corner in ("tl", "bl") else cr
            if c_here > kk + th + 1:
                layers.append(Layer([_tick(corner, x0, y0, x1, y1, kk, c_here, th)], col, 1.0))
    for lay in f.extra:
        layers.append(lay(x0, y0, x1, y1))
    rects = slice_rects(x0, y0, cl, ct, cr, cb, f.mid, f.mid)
    out = frame_svg_pieces(f.prefix, layers, rects)
    pre = (f.prefix + "-") if f.prefix else ""
    if f.margins is not None:
        m = f.margins if isinstance(f.margins, (tuple, list)) else (f.margins,) * 4
        hy = y1 + 4
        out.append(hint_rect(pre + "hint-left-margin", x0, hy, m[0], 4))
        out.append(hint_rect(pre + "hint-top-margin", x0 + 10, hy, 4, m[1]))
        out.append(hint_rect(pre + "hint-right-margin", x0 + 20, hy, m[2], 4))
        out.append(hint_rect(pre + "hint-bottom-margin", x0 + 30, hy, 4, m[3]))
    if f.insets is not None:
        m = f.insets if isinstance(f.insets, (tuple, list)) else (f.insets,) * 4
        hy = y1 + 4
        out.append(hint_rect(pre + "hint-left-inset", x0 + 40, hy, m[0], 4))
        out.append(hint_rect(pre + "hint-top-inset", x0 + 50, hy, 4, m[1]))
        out.append(hint_rect(pre + "hint-right-inset", x0 + 60, hy, m[2], 4))
        out.append(hint_rect(pre + "hint-bottom-inset", x0 + 70, hy, 4, m[3]))
    return out


def shadow_block(p, atlas, bank, size=18, margin=12, glow=None, strength=0.55, prefix="shadow"):
    glow = glow or p["primary"]
    stops = [(0.0, "#000000", strength), (0.45, glow, 0.10), (1.0, glow, 0.0)]
    W = 2 * size + 4
    ox, oy = atlas.place(W, W + 12)
    els, _ = shadow_pieces(prefix, ox, oy, size, stops, bank, mid=4)
    hy = oy + W + 4
    els += [hint_rect(prefix + "-hint-left-margin", ox, hy, margin, 4),
            hint_rect(prefix + "-hint-top-margin", ox + margin + 2, hy, 4, margin),
            hint_rect(prefix + "-hint-right-margin", ox + margin + 8, hy, margin, 4),
            hint_rect(prefix + "-hint-bottom-margin", ox + 2 * margin + 10, hy, 4, margin)]
    return els


def _write_svg(path, atlas, body, bank=None):
    w, h = atlas.size
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(svg_doc(w, h, body, "".join(bank.defs) if bank else ""))


def _simple_element_svg(path, elements, w, h, defs=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(svg_doc(w, h, elements, defs))


# --------------------------------------------------------------------------
def background_file(p, path, fill_op, border_col=None, c=24, k=12, margins=6, shadow=True,
                    band=True, tick=True, fill=None, bw=1.5, glow=None):
    a = Atlas(400)
    bank = GradientBank("s")
    border_col = border_col or p["primary"]
    fill_op = min(1.0, fill_op + p.get("glass_boost", 0.0))
    body = render_frame(p, Frame("", c, k, fill=fill or p["bg"], fill_op=fill_op, border=border_col,
                                 border_op=0.9, bw=bw,
                                 band=(p["secondary"], 3) if band else None,
                                 tick=(border_col, bw + 2) if tick else None,
                                 margins=margins), a)
    if shadow:
        body += shadow_block(p, a, bank, glow=glow)
    _write_svg(path, a, body, bank)


def panel_file(p, path, fill_op):
    fill_op = min(1.0, fill_op + p.get("glass_boost", 0.0))
    a = Atlas(400)
    bank = GradientBank("s")
    body = render_frame(p, Frame("", 12, 8, fill=p["void"], fill_op=fill_op, border=p["primary"],
                                 border_op=0.85, bw=1.5, band=(p["secondary"], 2.0),
                                 tick=(p["primary"], 3), margins=2), a)
    body += shadow_block(p, a, bank, size=16, margin=10, strength=0.5)
    _write_svg(path, a, body, bank)


def tooltip_file(p, path, fill_op):
    fill_op = min(1.0, fill_op + p.get("glass_boost", 0.0))
    a = Atlas(400)
    bank = GradientBank("s")
    body = render_frame(p, Frame("", 12, 7, fill=p["void"], fill_op=fill_op, border=p["secondary"],
                                 border_op=0.9, bw=1.2, band=(p["primary"], 2), margins=5), a)
    body += shadow_block(p, a, bank, size=14, margin=8, strength=0.5, glow=p["secondary"])
    _write_svg(path, a, body, bank)


def build(p, outdir):
    root = os.path.join(outdir, p["lower"])
    W = lambda rel: os.path.join(root, rel)  # noqa: E731
    P, S, T, V, B = p["primary"], p["secondary"], p["text"], p["void"], p["bg"]

    # ---- metadata / config
    os.makedirs(root, exist_ok=True)
    meta = {
        "KPlugin": {
            "Authors": [{"Name": "CyberDeck Project"}],
            "Category": "",
            "Description": "%s - angular translucent Plasma style (%s)" % (p["name"], p["tagline"].title()),
            "EnabledByDefault": True,
            "Id": p["lower"],
            "License": "GPL-3.0-or-later",
            "Name": p["name"],
            "Version": "1.0.0",
            "Website": "",
        },
        "X-Plasma-API": "5.0",
    }
    with open(W("metadata.json"), "w") as fh:
        json.dump(meta, fh, indent=4)
    with open(W("plasmarc"), "w") as fh:
        fh.write("[Wallpaper]\ndefaultWallpaperTheme=%s\ndefaultFileSuffix=.jpg\n"
                 "defaultWidth=3840\ndefaultHeight=2160\n\n"
                 "[ContrastEffect]\nenabled=true\ncontrast=0.75\nintensity=0.9\nsaturation=1.7\n\n"
                 "[AdaptiveTransparency]\nenabled=true\n\n"
                 "[BlurBehindEffect]\nenabled=true\n" % p["slug"])
    with open(W("colors"), "w") as fh:
        fh.write(colormod.scheme(p))

    # ---- backgrounds (normal / translucent / opaque / solid)
    background_file(p, W("dialogs/background.svg"), 0.90)
    background_file(p, W("translucent/dialogs/background.svg"), 0.70)
    background_file(p, W("opaque/dialogs/background.svg"), 1.0)
    background_file(p, W("solid/dialogs/background.svg"), 1.0)
    background_file(p, W("widgets/background.svg"), 0.78)
    background_file(p, W("translucent/widgets/background.svg"), 0.55)
    background_file(p, W("solid/widgets/background.svg"), 1.0)
    background_file(p, W("widgets/translucentbackground.svg"), 0.45, shadow=False)
    panel_file(p, W("widgets/panel-background.svg"), 0.84)
    panel_file(p, W("translucent/widgets/panel-background.svg"), 0.62)
    panel_file(p, W("opaque/widgets/panel-background.svg"), 1.0)
    panel_file(p, W("solid/widgets/panel-background.svg"), 1.0)
    tooltip_file(p, W("widgets/tooltip.svg"), 0.94)
    tooltip_file(p, W("translucent/widgets/tooltip.svg"), 0.80)
    tooltip_file(p, W("opaque/widgets/tooltip.svg"), 1.0)
    tooltip_file(p, W("solid/widgets/tooltip.svg"), 1.0)

    # ---- plasmoid heading (header / footer inside popups)
    a = Atlas(400)
    hcut = {c: 9 for c in p["cuts"] if c.startswith("t")}
    fcut = {c: 9 for c in p["cuts"] if c.startswith("b")}
    body = render_frame(p, Frame("header", 12, cuts=hcut, fill=T, fill_op=0.045, border=P, border_op=0.55,
                                 bw=1.0, sides=("bottom",)), a)
    body += render_frame(p, Frame("footer", 12, cuts=fcut, fill=T, fill_op=0.035, border=P, border_op=0.45,
                                  bw=1.0, sides=("top",)), a)
    body += [hint_rect("hint-top-margin", 300, 0, 4, 6), hint_rect("hint-bottom-margin", 310, 0, 4, 6),
             hint_rect("hint-left-margin", 320, 0, 6, 4), hint_rect("hint-right-margin", 330, 0, 6, 4)]
    _write_svg(W("widgets/plasmoidheading.svg"), a, body)

    # ---- toolbar
    a = Atlas(300)
    body = render_frame(p, Frame("", 6, fill=B, fill_op=0.55, border=P, border_op=0.45, bw=1, sides=("bottom",),
                                 margins=4), a)
    _write_svg(W("widgets/toolbar.svg"), a, body)

    # ---- buttons
    a = Atlas(600)
    body = []
    body += render_frame(p, Frame("normal", 6, 4, fill=p["surface"], fill_op=0.92, border=p["line"], border_op=1,
                                  bw=1.0, margins=5), a)
    body += render_frame(p, Frame("pressed", 6, 4, fill=P, fill_op=0.32, border=P, border_op=1, bw=1.2, margins=5), a)
    body += render_frame(p, Frame("hover", 6, 4, border=P, border_op=0.95, bw=1.3, margins=5), a)
    body += render_frame(p, Frame("focus", 6, 4, border=S, border_op=1, bw=1.6, margins=5), a)
    body += render_frame(p, Frame("toolbutton-hover", 6, 4, fill=P, fill_op=0.14, border=P, border_op=0.6, bw=1,
                                  margins=5), a)
    body += render_frame(p, Frame("toolbutton-pressed", 6, 4, fill=P, fill_op=0.30, border=P, border_op=1, bw=1.2,
                                  margins=5), a)
    body += render_frame(p, Frame("toolbutton-focus", 6, 4, border=S, border_op=1, bw=1.5, margins=5), a)
    _write_svg(W("widgets/button.svg"), a, body)

    # ---- line edit
    a = Atlas(600)
    body = []
    body += render_frame(p, Frame("base", 6, 4, fill=p["base"], fill_op=0.92, border=p["line"], border_op=1,
                                  bw=1.0, margins=5), a)
    body += render_frame(p, Frame("hover", 6, 4, border=P, border_op=0.7, bw=1.2, margins=5), a)
    body += render_frame(p, Frame("focus", 6, 4, border=P, border_op=1, bw=1.6, band=(S, 1.4), margins=5), a)
    body.append(hint_rect("hint-focus-over-base", 560, 0, 4, 4))
    _write_svg(W("widgets/lineedit.svg"), a, body)

    # ---- frames
    a = Atlas(600)
    body = []
    body += render_frame(p, Frame("plain", 6, 4, border=p["line"], border_op=0.9, bw=1, margins=4), a)
    body += render_frame(p, Frame("raised", 6, 4, fill=p["surface"], fill_op=0.5, border=p["line"], border_op=1,
                                  bw=1, margins=4), a)
    body += render_frame(p, Frame("sunken", 6, 4, fill=V, fill_op=0.45, border=p["line"], border_op=1, bw=1,
                                  margins=4), a)
    _write_svg(W("widgets/frame.svg"), a, body)

    # ---- view items (list highlights)
    a = Atlas(600)
    body = []
    body += render_frame(p, Frame("normal", 5, 4, margins=4), a)
    body += render_frame(p, Frame("hover", 5, 4, fill=P, fill_op=0.12, border=P, border_op=0.45, bw=1, margins=4), a)
    body += render_frame(p, Frame("selected", 5, 4, fill=P, fill_op=0.26, border=P, border_op=0.9, bw=1, margins=4), a)
    body += render_frame(p, Frame("selected+hover", 5, 4, fill=P, fill_op=0.34, border=p["primary_hi"], border_op=1,
                                  bw=1.2, margins=4), a)
    _write_svg(W("widgets/viewitem.svg"), a, body)

    # ---- list items (legacy components)
    a = Atlas(600)
    body = []
    body += render_frame(p, Frame("normal", 5, 4, margins=5), a)
    body += render_frame(p, Frame("hover", 5, 4, fill=P, fill_op=0.12, border=P, border_op=0.45, bw=1, margins=5), a)
    body += render_frame(p, Frame("pressed", 5, 4, fill=P, fill_op=0.28, border=P, border_op=0.9, bw=1, margins=5), a)
    body += render_frame(p, Frame("section", 5, fill=T, fill_op=0.05, border=P, border_op=0.5, bw=1,
                                  sides=("bottom",), margins=5), a)
    body.append('<rect id="separator" x="500" y="10" width="40" height="1" fill="%s" fill-opacity="0.8"/>' % p["line"])
    _write_svg(W("widgets/listitem.svg"), a, body)

    # ---- task manager
    a = Atlas(1100)
    body = []
    locs = [("", "bottom"), ("north-", "top"), ("west-", "right"), ("east-", "left")]
    for loc, side in locs:
        body += render_frame(p, Frame(loc + "normal", 6, 4, indicator=(side, p["text_dim"], 0.55, 2),
                                      margins=4 if loc == "" else None), a)
        body += render_frame(p, Frame(loc + "hover", 6, 4, fill=T, fill_op=0.08, border=P, border_op=0.5, bw=1,
                                      indicator=(side, P, 0.85, 2)), a)
        body += render_frame(p, Frame(loc + "focus", 6, 4, fill=P, fill_op=0.18, border=P, border_op=0.35, bw=1,
                                      indicator=(side, P, 1.0, 3)), a)
        body += render_frame(p, Frame(loc + "attention", 6, 4, fill=p["tertiary"], fill_op=0.22,
                                      border=p["tertiary"], border_op=0.6, bw=1,
                                      indicator=(side, p["tertiary"], 1.0, 3)), a)
        body += render_frame(p, Frame(loc + "minimized", 6, 4, indicator=(side, p["text_faint"], 0.9, 2)), a)
        body += render_frame(p, Frame(loc + "progress", 6, 4, fill=S, fill_op=0.30), a)
    _write_svg(W("widgets/tasks.svg"), a, body)

    # ---- tab bar
    a = Atlas(600)
    body = []
    for loc, side in (("north", "bottom"), ("south", "top"), ("west", "right"), ("east", "left")):
        body += render_frame(p, Frame(loc + "-active-tab", 5, 4, fill=P, fill_op=0.16,
                                      indicator=(side, P, 1.0, 2.5), margins=4), a)
    _write_svg(W("widgets/tabbar.svg"), a, body)

    # ---- menubar items
    a = Atlas(600)
    body = []
    body += render_frame(p, Frame("normal", 5, 4, margins=4), a)
    body += render_frame(p, Frame("hover", 5, 4, fill=P, fill_op=0.15, border=P, border_op=0.5, bw=1, margins=4), a)
    body += render_frame(p, Frame("pressed", 5, 4, fill=P, fill_op=0.30, border=P, border_op=1, bw=1, margins=4), a)
    _write_svg(W("widgets/menubaritem.svg"), a, body)

    # ---- pager
    a = Atlas(600)
    body = []
    body += render_frame(p, Frame("normal", 4, 3, fill=V, fill_op=0.3, border=p["line"], border_op=0.9, bw=1), a)
    body += render_frame(p, Frame("hover", 4, 3, fill=V, fill_op=0.3, border=P, border_op=0.7, bw=1), a)
    body += render_frame(p, Frame("active", 4, 3, fill=P, fill_op=0.22, border=P, border_op=1, bw=1.2), a)
    _write_svg(W("widgets/pager.svg"), a, body)

    # ---- scrollbar
    a = Atlas(400)
    body = []
    for pre in ("background-vertical", "background-horizontal"):
        body += render_frame(p, Frame(pre, 3, fill=p["line"], fill_op=0.35, insets=0), a)
    body += render_frame(p, Frame("slider", 3, 2, fill=P, fill_op=0.75, insets=1), a)
    body += render_frame(p, Frame("mouseover-slider", 3, 2, fill=p["primary_hi"], fill_op=1.0, insets=0), a)
    body.append(hint_rect("hint-scrollbar-size", 380, 0, 8, 8))
    _write_svg(W("widgets/scrollbar.svg"), a, body)

    # ---- slider (groove + handle)
    a = Atlas(400)
    body = []
    body += render_frame(p, Frame("groove", 2, fill=p["line"], fill_op=0.9), a)
    body += render_frame(p, Frame("groove-highlight", 2, fill=P, fill_op=1.0), a)
    hx, hy = 300, 10

    def handle(eid, ox, fill, fop, ring, rop, rw):
        outer = chamfer_rect(ox, hy, 18, 18, {"tl": 5, "tr": 5, "br": 5, "bl": 5})
        L = chamfer_frame_layers(ox, hy, 18, 18, {"tl": 5, "tr": 5, "br": 5, "bl": 5}, fill, fop, ring, rop, rw)
        from geom import emit_layers_clipped
        parts = emit_layers_clipped(L, (ox, hy, ox + 18, hy + 18))
        return '<g id="%s"><rect x="%s" y="%s" width="18" height="18" fill="#000" fill-opacity="0"/>%s</g>' % (
            eid, fmt(ox), fmt(hy), "".join(parts))
    for orient in ("horizontal", "vertical"):
        body.append(handle(orient + "-slider-handle", hx, B, 1.0, P, 1.0, 2.0))
        body.append(handle(orient + "-slider-hover", hx + 22, P, 0.35, p["primary_hi"], 1.0, 2.0))
        body.append(handle(orient + "-slider-focus", hx + 44, P, 0.0, S, 1.0, 2.0))
        body.append(handle(orient + "-slider-shadow", hx + 66, V, 0.35, V, 0.0, 0))
        hy += 24
    body.append(hint_rect("hint-handle-size", 400, 0, 18, 18))
    _write_svg(W("widgets/slider.svg"), a, body)

    # ---- progress bar
    a = Atlas(400)
    body = []
    body += render_frame(p, Frame("bar-inactive", 2, fill=p["line"], fill_op=0.75), a)
    body += render_frame(p, Frame("bar-active", 2, fill=P, fill_op=1.0), a)
    body.append(hint_rect("hint-bar-size", 380, 0, 6, 6))
    _write_svg(W("widgets/bar_meter_horizontal.svg"), a, body)

    # ---- switch
    a = Atlas(400)
    body = []
    body += render_frame(p, Frame("inactive", 5, 3, fill=p["surface"], fill_op=1, border=p["line"], border_op=1, bw=1), a)
    body += render_frame(p, Frame("active", 5, 3, fill=P, fill_op=0.45, border=P, border_op=1, bw=1), a)
    sx, sy = 300, 40

    def sw_handle(eid, ox, fill, fop, ring, rop):
        from geom import emit_layers_clipped
        cuts = {"tl": 4, "tr": 4, "br": 4, "bl": 4}
        L = chamfer_frame_layers(ox, sy, 16, 16, cuts, fill, fop, ring, rop, 1.5)
        parts = emit_layers_clipped(L, (ox, sy, ox + 16, sy + 16))
        return '<g id="%s"><rect x="%s" y="%s" width="16" height="16" fill="#000" fill-opacity="0"/>%s</g>' % (
            eid, fmt(ox), fmt(sy), "".join(parts))
    body.append(sw_handle("handle", sx, T, 1.0, p["line"], 1.0))
    body.append(sw_handle("handle-hover", sx + 20, p["primary_hi"], 1.0, P, 1.0))
    body.append(sw_handle("handle-focus", sx + 40, T, 0.0, S, 1.0))
    body.append(sw_handle("handle-pressed", sx + 60, P, 1.0, P, 1.0))
    body.append(sw_handle("handle-shadow", sx + 80, V, 0.3, V, 0.0))
    body.append(hint_rect("hint-bar-size", 300, 0, 38, 16))
    _write_svg(W("widgets/switch.svg"), a, body)

    # ---- checkmarks
    body = ['<g id="checkbox"><rect x="0" y="0" width="16" height="16" fill="#000" fill-opacity="0"/>'
            '<path d="M3,8.5 L6.5,12 L13,4.5" fill="none" stroke="%s" stroke-width="2.4" '
            'stroke-linecap="square" stroke-linejoin="miter"/></g>' % P,
            '<g id="radiobutton"><rect x="20" y="0" width="16" height="16" fill="#000" fill-opacity="0"/>'
            '<path d="M28,3.5 L32.5,8 L28,12.5 L23.5,8 Z" fill="%s"/></g>' % P]
    _simple_element_svg(W("widgets/checkmarks.svg"), body, 40, 16)

    # ---- radio button
    def diamond(eid, ox, fill=None, fop=1, ring=None, rw=1.2, rop=1.0, r=8.0):
        cx, cy = ox + 9, 9
        out = '<g id="%s"><rect x="%s" y="0" width="18" height="18" fill="#000" fill-opacity="0"/>' % (eid, fmt(ox))
        if fill:
            out += '<path d="M%s,%s L%s,%s L%s,%s L%s,%s Z" fill="%s" fill-opacity="%s"/>' % (
                fmt(cx), fmt(cy - r), fmt(cx + r), fmt(cy), fmt(cx), fmt(cy + r), fmt(cx - r), fmt(cy), fill, fmt(fop))
        if ring:
            ri = r - rw * SQ2
            out += ('<path d="M%s,%s L%s,%s L%s,%s L%s,%s Z M%s,%s L%s,%s L%s,%s L%s,%s Z" fill="%s" '
                    'fill-opacity="%s" fill-rule="evenodd"/>' % (
                        fmt(cx), fmt(cy - r), fmt(cx + r), fmt(cy), fmt(cx), fmt(cy + r), fmt(cx - r), fmt(cy),
                        fmt(cx), fmt(cy - ri), fmt(cx + ri), fmt(cy), fmt(cx), fmt(cy + ri), fmt(cx - ri), fmt(cy),
                        ring, fmt(rop)))
        return out + "</g>"
    body = [diamond("normal", 0, p["surface"], 1, p["line"]),
            diamond("checked", 20, P, 1, None, r=4.2),
            diamond("symbol", 40, P, 1, None, r=4.2),
            diamond("focus", 60, None, 1, S, 1.4),
            diamond("hover", 80, None, 1, P, 1.4),
            diamond("shadow", 100, V, 0.25, None, r=8.8),
            '<rect id="hint-size" x="120" y="0" width="18" height="18" fill="#000" fill-opacity="0"/>']
    _simple_element_svg(W("widgets/radiobutton.svg"), body, 140, 18)

    # ---- busy widget (rotated by QML)
    segs = []
    import math
    for i in range(10):
        ang = i * 36
        op = 0.15 + 0.85 * (i / 9.0)
        a0, a1 = math.radians(ang), math.radians(ang + 24)
        r1, r2 = 10, 15
        pts = [(16 + r1 * math.cos(a0), 16 + r1 * math.sin(a0)), (16 + r2 * math.cos(a0), 16 + r2 * math.sin(a0)),
               (16 + r2 * math.cos(a1), 16 + r2 * math.sin(a1)), (16 + r1 * math.cos(a1), 16 + r1 * math.sin(a1))]
        col = P if i % 3 else S
        segs.append('<path d="M%s Z" fill="%s" fill-opacity="%s"/>' % (
            " L".join("%s,%s" % (fmt(x), fmt(y)) for x, y in pts), col, fmt(op)))
    body = ['<g id="busywidget"><rect x="0" y="0" width="32" height="32" fill="#000" fill-opacity="0"/>%s</g>' % "".join(segs)]
    _simple_element_svg(W("widgets/busywidget.svg"), body, 32, 32)

    # ---- line
    body = ['<rect id="horizontal-line" x="0" y="0" width="32" height="1" fill="%s"/>' % p["line"],
            '<rect id="vertical-line" x="40" y="0" width="1" height="32" fill="%s"/>' % p["line"]]
    _simple_element_svg(W("widgets/line.svg"), body, 48, 32)

    # ---- arrows
    def chevron(eid, ox, pts):
        d = "M" + " L".join("%s,%s" % (fmt(ox + x), fmt(y)) for x, y in pts)
        return ('<g id="%s"><rect x="%s" y="0" width="16" height="16" fill="#000" fill-opacity="0"/>'
                '<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-linecap="square"/></g>' % (
                    eid, fmt(ox), d, T))
    body = [chevron("down-arrow", 0, [(3, 6), (8, 11), (13, 6)]),
            chevron("up-arrow", 20, [(3, 10), (8, 5), (13, 10)]),
            chevron("left-arrow", 40, [(10, 3), (5, 8), (10, 13)]),
            chevron("right-arrow", 60, [(6, 3), (11, 8), (6, 13)])]
    _simple_element_svg(W("widgets/arrows.svg"), body, 80, 16)

    # ---- action buttons (round buttons -> hexagons)
    def hexbtn(eid, ox, fill, fop, ring, rop):
        import math as m
        cx, cy, r = ox + 12, 12, 11.5
        pts = [(cx + r * m.cos(m.pi / 6 + i * m.pi / 3), cy + r * m.sin(m.pi / 6 + i * m.pi / 3)) for i in range(6)]
        ri = r - 1.6
        pin = [(cx + ri * m.cos(m.pi / 6 + i * m.pi / 3), cy + ri * m.sin(m.pi / 6 + i * m.pi / 3)) for i in range(6)]
        d1 = "M" + " L".join("%s,%s" % (fmt(x), fmt(y)) for x, y in pts) + " Z"
        d2 = "M" + " L".join("%s,%s" % (fmt(x), fmt(y)) for x, y in pin) + " Z"
        out = '<g id="%s"><rect x="%s" y="0" width="24" height="24" fill="#000" fill-opacity="0"/>' % (eid, fmt(ox))
        if fill:
            out += '<path d="%s" fill="%s" fill-opacity="%s"/>' % (d2, fill, fmt(fop))
        if ring:
            out += '<path d="%s %s" fill="%s" fill-opacity="%s" fill-rule="evenodd"/>' % (d1, d2, ring, fmt(rop))
        return out + "</g>"
    body = [hexbtn("normal", 0, p["surface"], 0.95, p["line"], 1), hexbtn("hover", 30, P, 0.2, P, 1),
            hexbtn("focus", 60, None, 1, S, 1), hexbtn("pressed", 90, P, 0.45, P, 1)]
    _simple_element_svg(W("widgets/actionbutton.svg"), body, 120, 24)
    return root
