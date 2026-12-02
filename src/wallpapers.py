"""Procedural wallpapers (original artwork).

HUD  : night skyline, perspective grid, horizon glow, tactical HUD overlay.
VOLT : diagonal electric-yellow slab, violet skyline cut-out, halftone,
       hazard stripes and glitch bars.

Rendered SVG -> PNG with librsvg (filters allowed here: the output is a
bitmap), then saved as JPEG for size.
"""
import math
import os
import random

import render
import strokefont
from geom import fmt
from palettes import mix

SIZES = [(3840, 2160), (2560, 1440), (1920, 1080), (2160, 3840), (1080, 1920)]


def _skyline(rnd, W, H, base_y, min_h, max_h, col, op, win_cols, win_op, bw=(60, 220), antenna=0.25):
    out = []
    x = -20
    wins = []
    while x < W + 20:
        w = rnd.uniform(*bw)
        h = rnd.uniform(min_h, max_h)
        top = base_y - h
        pts = [(x, base_y), (x, top)]
        # stepped / chamfered roof
        r = rnd.random()
        if r < 0.3:
            pts += [(x + w * 0.25, top), (x + w * 0.25, top - h * 0.08), (x + w * 0.75, top - h * 0.08), (x + w * 0.75, top)]
        elif r < 0.55:
            pts += [(x + w - w * 0.3, top), (x + w, top + w * 0.3)]
        pts += [(x + w, top if r >= 0.55 or r < 0.3 else top + w * 0.3), (x + w, base_y)]
        d = "M" + " L".join("%s,%s" % (fmt(a), fmt(b)) for a, b in pts) + " Z"
        out.append('<path d="%s" fill="%s" fill-opacity="%s"/>' % (d, col, fmt(op)))
        if rnd.random() < antenna:
            ax = x + rnd.uniform(0.2, 0.8) * w
            ah = rnd.uniform(20, 90) * (H / 2160.0)
            out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="%s"/>' % (
                fmt(ax), fmt(top - ah), fmt(max(2, W / 1920.0 * 2)), fmt(ah), col, fmt(op)))
            out.append('<circle cx="%s" cy="%s" r="%s" fill="%s" filter="url(#glow)"/>' % (
                fmt(ax + 1), fmt(top - ah), fmt(3 * H / 2160.0 + 1), rnd.choice(win_cols)))
        # windows
        cell = 14 * H / 2160.0
        if win_op > 0:
            for wy in range(int(top + cell), int(base_y - cell), int(cell * 2.2)):
                for wx in range(int(x + cell), int(x + w - cell), int(cell * 1.8)):
                    if rnd.random() < 0.16:
                        wins.append('<rect x="%d" y="%d" width="%s" height="%s" fill="%s" fill-opacity="%s"/>' % (
                            wx, wy, fmt(cell * 0.9), fmt(cell * 0.6), rnd.choice(win_cols), fmt(win_op * rnd.uniform(0.4, 1))))
        x += w + rnd.uniform(-10, 30)
    return out + wins


def _grid(W, H, horizon, col, op):
    out = []
    vx = W / 2.0
    n = 28
    for i in range(-n, n + 1):
        x2 = vx + i * W / 9.0
        out.append('<path d="M%s,%s L%s,%s" stroke="%s" stroke-opacity="%s" stroke-width="%s"/>' % (
            fmt(vx + i * W / 90.0), fmt(horizon), fmt(x2), fmt(H), col, fmt(op), fmt(max(1.2, W / 1920.0 * 1.4))))
    y = horizon
    step = 4.0 * H / 2160.0
    while y < H:
        out.append('<path d="M0,%s L%s,%s" stroke="%s" stroke-opacity="%s" stroke-width="%s"/>' % (
            fmt(y), fmt(W), fmt(y), col, fmt(op), fmt(max(1.2, W / 1920.0 * 1.4))))
        step *= 1.32
        y += step
    return out


def _hud(W, H, p, rnd, s, minimal=False):
    """Tactical overlay: brackets, reticle, data text."""
    P, S, T = p["primary"], p["secondary"], p["text"]
    out = []
    m = 60 * s
    L = 160 * s
    sw = 3 * s
    for (x, y, dx, dy) in ((m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)):
        out.append('<path d="M%s,%s L%s,%s L%s,%s" fill="none" stroke="%s" stroke-width="%s" stroke-opacity="0.75"/>' % (
            fmt(x), fmt(y + dy * L), fmt(x), fmt(y), fmt(x + dx * L), fmt(y), P, fmt(sw)))
    # reticle
    cx, cy = (W * 0.72, H * 0.34) if W > H else (W * 0.62, H * 0.28)
    R = min(W, H) * 0.16
    out.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s" stroke-opacity="0.5"/>' % (
        fmt(cx), fmt(cy), fmt(R), S, fmt(2 * s)))
    out.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s" stroke-opacity="0.35" '
               'stroke-dasharray="%s %s"/>' % (fmt(cx), fmt(cy), fmt(R * 0.78), S, fmt(6 * s), fmt(10 * s), fmt(22 * s)))
    for i in range(72):
        a = math.radians(i * 5)
        r1 = R * (1.04 if i % 6 else 1.1)
        out.append('<path d="M%s,%s L%s,%s" stroke="%s" stroke-width="%s" stroke-opacity="0.55"/>' % (
            fmt(cx + R * math.cos(a)), fmt(cy + R * math.sin(a)), fmt(cx + r1 * math.cos(a)),
            fmt(cy + r1 * math.sin(a)), S, fmt(1.6 * s)))
    out.append('<path d="M%s,%s L%s,%s M%s,%s L%s,%s" stroke="%s" stroke-width="%s" stroke-opacity="0.7"/>' % (
        fmt(cx - R * 1.3), fmt(cy), fmt(cx - R * 0.3), fmt(cy), fmt(cx + R * 0.3), fmt(cy), fmt(cx + R * 1.3), fmt(cy),
        P, fmt(2 * s)))
    out.append('<path d="M%s,%s L%s,%s L%s,%s L%s,%s Z" fill="%s" fill-opacity="0.85" filter="url(#glow)"/>' % (
        fmt(cx), fmt(cy - 10 * s), fmt(cx + 10 * s), fmt(cy), fmt(cx), fmt(cy + 10 * s), fmt(cx - 10 * s), fmt(cy), P))
    # data blocks
    lines = ["SYS.LINK  ONLINE", "NODE  0x7F3A-C9", "LAT  %06.3f" % rnd.uniform(10, 80),
             "LON  %07.3f" % rnd.uniform(100, 170), "SIGNAL  %d%%" % rnd.randint(70, 99), "THREAT  LOW"]
    tx, ty = m + 30 * s, m + 70 * s
    for i, ln in enumerate([] if minimal else lines):
        out.append(strokefont.text_svg(ln, tx, ty + i * 34 * s, 16 * s, T if i else P, stroke=2.2 * s, opacity=0.7))
    # bar meters
    bx, by = W - m - 420 * s, H - m - 210 * s
    for i in range(6):
        val = rnd.uniform(0.25, 1.0)
        out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="0.18"/>' % (
            fmt(bx), fmt(by + i * 26 * s), fmt(360 * s), fmt(10 * s), T))
        out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="0.8"/>' % (
            fmt(bx), fmt(by + i * 26 * s), fmt(360 * s * val), fmt(10 * s), P if i % 3 else S))
    return out


def _glitch(W, H, rnd, cols, n, s):
    out = []
    for _ in range(n):
        y = rnd.uniform(0, H)
        h = rnd.uniform(2, 14) * s
        x = rnd.uniform(-W * 0.1, W * 0.8)
        w = rnd.uniform(W * 0.05, W * 0.35)
        out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="%s"/>' % (
            fmt(x), fmt(y), fmt(w), fmt(h), rnd.choice(cols), fmt(rnd.uniform(0.15, 0.6))))
    return out


def _scanlines(W, H, s):
    step = max(3, int(4 * s))
    return ['<pattern id="scan" width="4" height="%d" patternUnits="userSpaceOnUse">'
            '<rect width="4" height="1" fill="#000000" fill-opacity="0.22"/></pattern>' % step,
            '<rect width="%d" height="%d" fill="url(#scan)"/>' % (W, H)]


def hud_svg(p, W, H, seed=2077, minimal=False):
    rnd = random.Random(seed)
    s = min(W, H) / 2160.0 * (1.0 if W > H else 1.15)
    P, S = p["primary"], p["secondary"]
    horizon = H * (0.62 if W > H else 0.68)
    defs = ('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="%s"/><stop offset="0.55" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient>'
            '<radialGradient id="hglow" cx="0.5" cy="0.5" r="0.5">'
            '<stop offset="0" stop-color="%s" stop-opacity="0.55"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient>'
            '<filter id="glow" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="%s"/></filter>'
            '<filter id="bigglow" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="%s"/></filter>' % (
                p["void"], mix(p["bg"], P, 0.10), mix(p["void"], P, 0.22), P, P,
                mix(p["void"], P, 0.10), p["void"], fmt(4 * s), fmt(40 * s)))
    body = ['<rect width="%d" height="%d" fill="url(#sky)"/>' % (W, H)]
    # stars / particles
    for _ in range(int(160 * (W * H) / (3840 * 2160.0))):
        body.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="%s"/>' % (
            fmt(rnd.uniform(0, W)), fmt(rnd.uniform(0, horizon * 0.7)), fmt(2 * s), fmt(2 * s),
            rnd.choice([p["text"], S]), fmt(rnd.uniform(0.15, 0.6))))
    body.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#hglow)"/>' % (
        fmt(W / 2), fmt(horizon), fmt(W * 0.75), fmt(H * 0.22)))
    body += _skyline(rnd, W, H, horizon, H * 0.10, H * 0.30, mix(p["bg"], P, 0.12), 0.85,
                     [P, S, p["tertiary"]], 0.35, bw=(80 * s, 260 * s))
    body += _skyline(rnd, W, H, horizon + 4, H * 0.05, H * 0.22, p["void"], 0.96,
                     [P, S, p["tertiary"], p["text"]], 0.75, bw=(60 * s, 200 * s), antenna=0.35)
    body.append('<rect x="0" y="%s" width="%d" height="%s" fill="url(#floor)"/>' % (fmt(horizon), W, fmt(H - horizon)))
    g = _grid(W, H, horizon, S, 0.22)
    body.append('<g filter="url(#glow)">%s</g>' % "".join(g))
    body += g
    body.append('<rect x="0" y="%s" width="%d" height="%s" fill="%s" filter="url(#glow)"/>' % (
        fmt(horizon - 2 * s), W, fmt(4 * s), P))
    body += _hud(W, H, p, rnd, s, minimal)
    body += _glitch(W, H, rnd, [P, S], 26, s)
    sc = _scanlines(W, H, s)
    defs += sc[0]
    body.append(sc[1])
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><defs>%s</defs>%s</svg>' % (
        W, H, W, H, defs, "".join(body)))


def volt_svg(p, W, H, seed=8020, minimal=False):
    rnd = random.Random(seed)
    s = min(W, H) / 2160.0 * (1.0 if W > H else 1.15)
    Y, PU, PK, CY = p["primary"], p["secondary"], p["tertiary"], p["accent4"]
    land = W > H
    defs = ('<linearGradient id="bgv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient>'
            '<linearGradient id="slab" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient>'
            '<pattern id="dots" width="%s" height="%s" patternUnits="userSpaceOnUse">'
            '<circle cx="%s" cy="%s" r="%s" fill="%s" fill-opacity="0.35"/></pattern>'
            '<pattern id="haz" width="%s" height="%s" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="%s" height="%s" fill="%s"/></pattern>'
            '<filter id="glow" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="%s"/></filter>' % (
                p["void"], mix(p["bg"], PU, 0.35), Y, mix(Y, "#ffb000", 0.25),
                fmt(22 * s), fmt(22 * s), fmt(11 * s), fmt(11 * s), fmt(4 * s), PU,
                fmt(60 * s), fmt(60 * s), fmt(30 * s), fmt(60 * s), p["void"], fmt(6 * s)))
    body = ['<rect width="%d" height="%d" fill="url(#bgv)"/>' % (W, H)]
    # the slab
    if land:
        slab = [(0, 0), (W * 0.66, 0), (W * 0.40, H), (0, H)]
    else:
        slab = [(0, 0), (W, 0), (W, H * 0.40), (0, H * 0.62)]
    d = "M" + " L".join("%s,%s" % (fmt(a), fmt(b)) for a, b in slab) + " Z"
    body.append('<path d="%s" fill="url(#slab)"/>' % d)
    body.append('<path d="%s" fill="url(#dots)"/>' % d)
    # big outlined echo of the slab edge
    if land:
        e1 = [(W * 0.70, 0), (W * 0.44, H)]
        e2 = [(W * 0.73, 0), (W * 0.47, H)]
    else:
        e1 = [(W, H * 0.44), (0, H * 0.66)]
        e2 = [(W, H * 0.47), (0, H * 0.69)]
    for e, col, wdt in ((e1, PK, 10), (e2, CY, 4)):
        body.append('<path d="M%s,%s L%s,%s" stroke="%s" stroke-width="%s"/>' % (
            fmt(e[0][0]), fmt(e[0][1]), fmt(e[1][0]), fmt(e[1][1]), col, fmt(wdt * s)))
    # violet skyline cutting into the slab
    base = H * (0.98 if land else 0.995)
    body += _skyline(rnd, W, H, base, H * 0.12, H * (0.42 if land else 0.33), mix(PU, p["void"], 0.25), 0.92,
                     [Y, PK, CY], 0.0, bw=(90 * s, 300 * s), antenna=0.3)
    body += _skyline(rnd, W, H, H + 2, H * 0.06, H * (0.25 if land else 0.2), p["void"], 1.0,
                     [Y, PK, CY], 0.8, bw=(70 * s, 220 * s), antenna=0.4)
    # hazard band
    if land:
        hb = [(W * 0.52, H * 0.10), (W * 0.98, H * 0.10), (W * 0.98, H * 0.16), (W * 0.52, H * 0.16)]
    else:
        hb = [(W * 0.08, H * 0.70), (W * 0.92, H * 0.70), (W * 0.92, H * 0.73), (W * 0.08, H * 0.73)]
    hd = "M" + " L".join("%s,%s" % (fmt(a), fmt(b)) for a, b in hb) + " Z"
    body.append('<path d="%s" fill="%s"/>' % (hd, Y))
    body.append('<path d="%s" fill="url(#haz)"/>' % hd)
    # big stroke-font title on the slab
    tx, ty = (W * 0.05, H * 0.10) if land else (W * 0.07, H * 0.08)
    size = 150 * s
    if not minimal:
        body.append(strokefont.text_svg("CYBERDECK", tx, ty, size, p["void"], stroke=16 * s))
        body.append(strokefont.text_svg("// HIGH VOLTAGE", tx + 6 * s, ty + size * 1.5, 46 * s, PU, stroke=6 * s))
        body.append(strokefont.text_svg("NODE 08-20 // OVERDRIVE", tx + 6 * s, ty + size * 1.5 + 80 * s, 30 * s,
                                        p["void"], stroke=4 * s, opacity=0.8))
    # neon frame bits
    m = 60 * s
    for (x, y, dx, dy) in ((W - m, m, -1, 1), (W - m, H - m, -1, -1)):
        body.append('<path d="M%s,%s L%s,%s L%s,%s" fill="none" stroke="%s" stroke-width="%s"/>' % (
            fmt(x), fmt(y + dy * 160 * s), fmt(x), fmt(y), fmt(x + dx * 160 * s), fmt(y), Y, fmt(4 * s)))
    # glow lines
    gl = []
    for i in range(5):
        yy = H * (0.30 + i * 0.07) if land else H * (0.45 + i * 0.03)
        x0 = W * (0.62 if land else 0.1)
        gl.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (
            fmt(x0 + i * 40 * s), fmt(yy), fmt(W * 0.25), fmt(3 * s), [PK, CY, Y][i % 3]))
    body.append('<g filter="url(#glow)">%s</g>' % "".join(gl))
    body += gl
    body += _glitch(W, H, rnd, [PK, CY, Y, PU], 34, s)
    sc = _scanlines(W, H, s)
    defs += sc[0]
    body.append(sc[1])
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><defs>%s</defs>%s</svg>' % (
        W, H, W, H, defs, "".join(body)))


def render_jpg(p, W, H, path, minimal=False):
    """Render one wallpaper variant straight to JPEG."""
    from PIL import Image
    fn = hud_svg if p["key"] == "hud" else volt_svg
    png = path + ".tmp.png"
    render.svg_to_png(fn(p, W, H, minimal=minimal), png, W, H)
    Image.open(png).convert("RGB").save(path, quality=90, optimize=True)
    os.remove(png)
    return path


def build(p, outdir):
    from PIL import Image
    name = p["slug"]
    root = os.path.join(outdir, name)
    img_dir = os.path.join(root, "contents", "images")
    os.makedirs(img_dir, exist_ok=True)
    fn = hud_svg if p["key"] == "hud" else volt_svg
    files = []
    for (W, H) in SIZES:
        png = os.path.join(img_dir, "%dx%d.png" % (W, H))
        render.svg_to_png(fn(p, W, H), png, W, H)
        jpg = os.path.join(img_dir, "%dx%d.jpg" % (W, H))
        Image.open(png).convert("RGB").save(jpg, quality=92, optimize=True)
        os.remove(png)
        files.append(jpg)
    with open(os.path.join(root, "metadata.json"), "w") as fh:
        fh.write('{\n    "KPlugin": {\n        "Authors": [{"Name": "CyberDeck Project"}],\n'
                 '        "Id": "%s",\n        "License": "CC-BY-SA-4.0",\n        "Name": "%s"\n    }\n}\n' % (
                     name, p["name"]))
    # small screenshot for the wallpaper picker
    Image.open(files[2]).resize((480, 270)).save(os.path.join(root, "contents", "screenshot.png"))
    return root, files
