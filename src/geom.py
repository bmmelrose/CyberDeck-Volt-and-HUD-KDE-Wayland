"""Geometry + SVG helpers shared by every generator.

The key idea: a themed frame (popup, button, window border ...) is designed
once as a set of filled polygons at a nominal size, then *sliced* into the
nine pieces (topleft, top, ... center) that KDE's FrameSvg / Kvantum / Aurorae
expect.  Edges are uniform along their stretch axis by construction (all
decoration that is not uniform lives inside the corners), so stretching or
tiling the sliced edges reproduces the design at any size.

Only basic SVG features are emitted (paths, rects, linear/radial gradients,
opacity, evenodd fill) so that QtSvg (used by Plasma, KSvg, Kvantum, Aurorae
and the icon loader) renders everything faithfully.
"""
import math

SQ2 = math.sqrt(2.0)


def fmt(v):
    s = ("%.3f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# --------------------------------------------------------------------------
# polygons
# --------------------------------------------------------------------------
def chamfer_rect(x, y, w, h, cuts=None):
    """Clockwise polygon of a rectangle with 45-degree cut corners.
    cuts: dict corner->size, corners in {'tl','tr','br','bl'}."""
    cuts = cuts or {}
    tl, tr, br, bl = (cuts.get(k, 0) for k in ("tl", "tr", "br", "bl"))
    pts = []
    if tl:
        pts += [(x, y + tl), (x + tl, y)]
    else:
        pts += [(x, y)]
    if tr:
        pts += [(x + w - tr, y), (x + w, y + tr)]
    else:
        pts += [(x + w, y)]
    if br:
        pts += [(x + w, y + h - br), (x + w - br, y + h)]
    else:
        pts += [(x + w, y + h)]
    if bl:
        pts += [(x + bl, y + h), (x, y + h - bl)]
    else:
        pts += [(x, y + h)]
    return pts


def _line_intersect(p1, d1, p2, d2):
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return p2
    t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
    return (p1[0] + d1[0] * t, p1[1] + d1[1] * t)


def offset_convex(poly, dists):
    """Shift every edge of a clockwise (y-down) convex polygon inwards by
    its own distance; returns the inner polygon."""
    n = len(poly)
    if not isinstance(dists, (list, tuple)):
        dists = [dists] * n
    lines = []
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        d = dists[i]
        lines.append(((p[0] + nx * d, p[1] + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        a = lines[i - 1]
        b = lines[i]
        out.append(_line_intersect(a[0], a[1], b[0], b[1]))
    return out


def edge_sides(poly, bbox):
    """Classify each edge of a chamfer polygon: 'top','right','bottom',
    'left' or 'diag' (used to choose per-side border widths)."""
    x0, y0, x1, y1 = bbox
    sides = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        if abs(p[1] - q[1]) < 1e-9 and abs(p[1] - y0) < 1e-6:
            sides.append("top")
        elif abs(p[1] - q[1]) < 1e-9 and abs(p[1] - y1) < 1e-6:
            sides.append("bottom")
        elif abs(p[0] - q[0]) < 1e-9 and abs(p[0] - x0) < 1e-6:
            sides.append("left")
        elif abs(p[0] - q[0]) < 1e-9 and abs(p[0] - x1) < 1e-6:
            sides.append("right")
        else:
            sides.append("diag")
    return sides


def clip_poly(poly, rect):
    """Sutherland-Hodgman clip of polygon against axis aligned rect."""
    x0, y0, x1, y1 = rect

    def clip(pts, inside, inter):
        out = []
        if not pts:
            return out
        prev = pts[-1]
        for cur in pts:
            if inside(cur):
                if not inside(prev):
                    out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
            prev = cur
        return out

    def ix(x):
        return lambda p, q: (x, p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]))

    def iy(y):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]), y)

    pts = list(poly)
    pts = clip(pts, lambda p: p[0] >= x0 - 1e-9, ix(x0))
    pts = clip(pts, lambda p: p[0] <= x1 + 1e-9, ix(x1))
    pts = clip(pts, lambda p: p[1] >= y0 - 1e-9, iy(y0))
    pts = clip(pts, lambda p: p[1] <= y1 + 1e-9, iy(y1))
    return pts


def poly_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def path_d(subpaths):
    out = []
    for pts in subpaths:
        if len(pts) < 3:
            continue
        out.append("M" + " L".join("%s,%s" % (fmt(x), fmt(y)) for x, y in pts) + " Z")
    return " ".join(out)


def translate(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


# --------------------------------------------------------------------------
# frame model
# --------------------------------------------------------------------------
class Layer:
    """A filled shape: one or more subpaths, colour, opacity, fill rule."""

    def __init__(self, subpaths, fill, opacity=1.0, rule="nonzero"):
        self.subpaths = subpaths
        self.fill = fill
        self.opacity = opacity
        self.rule = rule


def ring(outer, widths):
    """Border ring between outer polygon and its per-edge inward offset."""
    inner = offset_convex(outer, widths)
    return [outer, inner], inner


def chamfer_frame_layers(x, y, w, h, cuts, fill, fill_op, border, border_op,
                         bw, sides=("top", "right", "bottom", "left"),
                         diag_bw=None):
    """Standard themed panel: translucent fill + border ring.

    sides: which straight sides carry the border (diagonals follow the
    adjacent sides: a chamfer gets a border if either neighbour has one)."""
    outer = chamfer_rect(x, y, w, h, cuts)
    kinds = edge_sides(outer, (x, y, x + w, y + h))
    widths = []
    n = len(kinds)
    for i, k in enumerate(kinds):
        if k == "diag":
            nb = (kinds[i - 1] in sides) or (kinds[(i + 1) % n] in sides)
            widths.append((diag_bw if diag_bw is not None else bw) if nb else 0.0)
        else:
            widths.append(bw if k in sides else 0.0)
    layers = []
    inner = offset_convex(outer, widths)
    if fill and fill_op > 0:
        layers.append(Layer([inner], fill, fill_op))
    if border and border_op > 0 and any(widths):
        layers.append(Layer([outer, inner], border, border_op, "evenodd"))
    return layers


def slice_rects(ox, oy, cl, ct, cr, cb, mw, mh):
    """The nine slice rectangles for a frame drawn at (ox,oy) whose corner
    sizes are cl (left width), ct (top height), cr, cb and whose middle is
    mw x mh."""
    xs = [ox, ox + cl, ox + cl + mw, ox + cl + mw + cr]
    ys = [oy, oy + ct, oy + ct + mh, oy + ct + mh + cb]
    names = [["topleft", "top", "topright"],
             ["left", "center", "right"],
             ["bottomleft", "bottom", "bottomright"]]
    out = {}
    for r in range(3):
        for c in range(3):
            out[names[r][c]] = (xs[c], ys[r], xs[c + 1], ys[r + 1])
    return out


def emit_layers_clipped(layers, rect, defs_ok=True):
    parts = []
    for L in layers:
        subs = []
        for sp in L.subpaths:
            c = clip_poly(sp, rect)
            if len(c) >= 3 and poly_area(c) > 1e-6:
                subs.append(c)
        if not subs:
            continue
        # evenodd ring: if outer got clipped away entirely but inner remained,
        # that would invert; guard by requiring the first subpath.
        if L.rule == "evenodd" and clip_poly(L.subpaths[0], rect) == []:
            continue
        attrs = 'fill="%s"' % L.fill
        if L.opacity < 1:
            attrs += ' fill-opacity="%s"' % fmt(L.opacity)
        if L.rule == "evenodd":
            attrs += ' fill-rule="evenodd"'
        parts.append('<path d="%s" %s/>' % (path_d(subs), attrs))
    return parts


def frame_svg_pieces(prefix, layers, rects, sep="-", skip=(), name_map=None):
    """Emit <g id="prefix-piece"> groups for the 9 slices.  Every group
    contains an invisible sizing rect so QtSvg's boundsOnElement always
    returns the exact slice rectangle."""
    out = []
    for piece, r in rects.items():
        if piece in skip:
            continue
        name = name_map(piece) if name_map else (
            (prefix + sep + piece) if prefix else piece)
        x0, y0, x1, y1 = r
        body = emit_layers_clipped(layers, r)
        out.append('<g id="%s"><rect x="%s" y="%s" width="%s" height="%s" '
                   'fill="#000000" fill-opacity="0"/>%s</g>' % (
                       name, fmt(x0), fmt(y0), fmt(x1 - x0), fmt(y1 - y0),
                       "".join(body)))
    return out


def hint_rect(eid, x, y, w, h):
    return ('<rect id="%s" x="%s" y="%s" width="%s" height="%s" '
            'fill="#ff00ff" fill-opacity="0"/>' % (eid, fmt(x), fmt(y), fmt(w), fmt(h)))


def svg_doc(width, height, body, defs=""):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" version="1.1" '
            'width="%s" height="%s" viewBox="0 0 %s %s">\n'
            '<defs>%s</defs>\n%s\n</svg>\n' % (
                fmt(width), fmt(height), fmt(width), fmt(height), defs,
                "\n".join(body) if isinstance(body, list) else body))


class Atlas:
    """Simple shelf packer so every frame in a file gets its own region."""

    def __init__(self, width=1200, pad=8):
        self.width = width
        self.pad = pad
        self.x = pad
        self.y = pad
        self.row_h = 0
        self.max_x = 0

    def place(self, w, h):
        if self.x + w + self.pad > self.width:
            self.x = self.pad
            self.y += self.row_h + self.pad
            self.row_h = 0
        pos = (self.x, self.y)
        self.x += w + self.pad
        self.row_h = max(self.row_h, h)
        self.max_x = max(self.max_x, self.x)
        return pos

    @property
    def size(self):
        return (max(self.max_x, 16), self.y + self.row_h + self.pad)


# --------------------------------------------------------------------------
# shadows (gradient tiles)
# --------------------------------------------------------------------------
class GradientBank:
    def __init__(self, prefix="g"):
        self.defs = []
        self.n = 0
        self.prefix = prefix

    def _id(self):
        self.n += 1
        return "%s%d" % (self.prefix, self.n)

    def linear(self, x1, y1, x2, y2, stops):
        gid = self._id()
        s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (
            fmt(o), c, fmt(a)) for o, c, a in stops)
        self.defs.append('<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s" '
                         'gradientUnits="objectBoundingBox">%s</linearGradient>' % (
                             gid, fmt(x1), fmt(y1), fmt(x2), fmt(y2), s))
        return gid

    def linear_abs(self, x1, y1, x2, y2, stops):
        gid = self._id()
        s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (
            fmt(o), c, fmt(a)) for o, c, a in stops)
        self.defs.append('<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s" '
                         'gradientUnits="userSpaceOnUse">%s</linearGradient>' % (
                             gid, fmt(x1), fmt(y1), fmt(x2), fmt(y2), s))
        return gid

    def radial(self, cx, cy, r, stops):
        gid = self._id()
        s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (
            fmt(o), c, fmt(a)) for o, c, a in stops)
        self.defs.append('<radialGradient id="%s" cx="%s" cy="%s" r="%s" fx="%s" fy="%s" '
                         'gradientUnits="objectBoundingBox">%s</radialGradient>' % (
                             gid, fmt(cx), fmt(cy), fmt(r), fmt(cx), fmt(cy), s))
        return gid

    def radial_abs(self, cx, cy, r, stops):
        gid = self._id()
        s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (
            fmt(o), c, fmt(a)) for o, c, a in stops)
        self.defs.append('<radialGradient id="%s" cx="%s" cy="%s" r="%s" fx="%s" fy="%s" '
                         'gradientUnits="userSpaceOnUse">%s</radialGradient>' % (
                             gid, fmt(cx), fmt(cy), fmt(r), fmt(cx), fmt(cy), s))
        return gid


def shadow_pieces(prefix, ox, oy, size, stops, bank, mid=4):
    """9-slice soft shadow / glow.  `stops` go from the window edge outward:
    [(offset0..1, colour, alpha), ...].  Returns (elements, (w,h))."""
    s = size
    rects = slice_rects(ox, oy, s, s, s, s, mid, mid)
    inv = [(1 - o, c, a) for o, c, a in stops]  # distance from outside
    inv.sort(key=lambda t: t[0])
    elems = []

    def name(p):
        return (prefix + "-" + p) if prefix else p

    for piece, (x0, y0, x1, y1) in rects.items():
        w, h = x1 - x0, y1 - y0
        if piece == "center":
            # the centre sits behind the (translucent) window: keep it empty
            elems.append('<rect id="%s" x="%s" y="%s" width="%s" height="%s" fill="#000000" fill-opacity="0"/>' % (
                name(piece), fmt(x0), fmt(y0), fmt(w), fmt(h)))
            continue
        if piece in ("top", "bottom", "left", "right"):
            if piece == "top":
                gid = bank.linear(0, 0, 0, 1, inv)
            elif piece == "bottom":
                gid = bank.linear(0, 1, 0, 0, inv)
            elif piece == "left":
                gid = bank.linear(0, 0, 1, 0, inv)
            else:
                gid = bank.linear(1, 0, 0, 0, inv)
        else:
            cx = 1 if "left" in piece else 0
            cy = 1 if "top" in piece else 0
            gid = bank.radial(cx, cy, 1, [(o, c, a) for o, c, a in stops])
        elems.append('<rect id="%s" x="%s" y="%s" width="%s" height="%s" fill="url(#%s)"/>' % (
            name(piece), fmt(x0), fmt(y0), fmt(w), fmt(h), gid))
    return elems, (2 * s + mid, 2 * s + mid)
