"""Colour palettes for the two CyberDeck variants.

HUD  : dark navy-black glass, coral-red primary, cyan secondary, yellow warnings
       (inspired by in-game heads-up-display colour language).
VOLT : deep violet, electric-yellow primary, purple secondary, hot-pink accent
       (inspired by the yellow/purple key-art colour language).

All colours are plain hex strings.  Helper functions convert to the formats
needed by KDE (r,g,b), Konsole, SVG (rgba) etc.
"""

PALETTES = {
    "hud": {
        "key": "hud",
        "name": "CyberDeck HUD",
        "slug": "CyberDeck-HUD",          # icon / aurorae / kvantum / cursor dir names
        "lower": "cyberdeck-hud",         # plasma style + sddm ids
        "lnf": "org.cyberdeck.hud.desktop",
        "scheme": "CyberDeckHUD",         # colour-scheme id
        "tagline": "HEADS-UP DISPLAY // TACTICAL OVERLAY",
        # backgrounds (darkest -> lightest)
        "void": "#05070a",
        "bg": "#0a0e14",
        "base": "#0c1118",
        "alt": "#111821",
        "surface": "#151d28",
        "surface2": "#1c2633",
        "line": "#26364a",
        # accents
        "primary": "#ff4f4a",
        "primary_hi": "#ff8178",
        "primary_dim": "#8a2724",
        "secondary": "#3ce8f0",
        "secondary_hi": "#9af7fa",
        "secondary_dim": "#177a80",
        "tertiary": "#f3e600",
        "accent4": "#c77dff",
        # text
        "text": "#e6eff2",
        "text_dim": "#8fa4ae",
        "text_faint": "#4e5f6a",
        # states
        "positive": "#39ff88",
        "negative": "#ff2a55",
        "neutral": "#f3e600",
        "sel_bg": "#ff4f4a",
        "sel_fg": "#05070a",
        "link": "#3ce8f0",
        "visited": "#c77dff",
        # chamfer layout of frames: which corners are cut
        "cuts": ("tl", "br"),
        "accent_corner": "br",
        # translucency tuning (added to panel/popup alpha, Konsole, Kvantum)
        "glass_boost": 0.0,
        "konsole_opacity": 0.80,
        "kv_reduce_opacity": 10,
    },
    "volt": {
        "key": "volt",
        "name": "CyberDeck Volt",
        "slug": "CyberDeck-Volt",
        "lower": "cyberdeck-volt",
        "lnf": "org.cyberdeck.volt.desktop",
        "scheme": "CyberDeckVolt",
        "tagline": "HIGH VOLTAGE // NEON OVERDRIVE",
        "void": "#0a0512",
        "bg": "#120a1e",
        "base": "#140b22",
        "alt": "#1a0f2c",
        "surface": "#221539",
        "surface2": "#2b1b48",
        "line": "#3d2766",
        "primary": "#fcee0a",
        "primary_hi": "#fff57a",
        "primary_dim": "#857d05",
        "secondary": "#b23cff",
        "secondary_hi": "#d494ff",
        "secondary_dim": "#5a1f86",
        "tertiary": "#ff2a6d",
        "accent4": "#05d9e8",
        "text": "#f4efff",
        "text_dim": "#a798c6",
        "text_faint": "#5b4a7a",
        "positive": "#2bff9e",
        "negative": "#ff2a6d",
        "neutral": "#fcee0a",
        "sel_bg": "#fcee0a",
        "sel_fg": "#120a1e",
        "link": "#05d9e8",
        "visited": "#d494ff",
        "cuts": ("tr", "bl"),
        "accent_corner": "bl",
        # the bright yellow wallpaper needs denser glass for readable text
        "glass_boost": 0.12,
        "konsole_opacity": 0.88,
        "kv_reduce_opacity": 5,
    },
}


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_csv(h):
    """'#ff4f4a' -> '255,79,74' (KDE colour scheme format)."""
    return ",".join(str(c) for c in hex_to_rgb(h))


def mix(a, b, t):
    """Linear mix of two hex colours, t=0 -> a, t=1 -> b."""
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return "#%02x%02x%02x" % (
        round(ra + (rb - ra) * t),
        round(ga + (gb - ga) * t),
        round(ba + (bb - ba) * t),
    )


def lighten(h, t):
    return mix(h, "#ffffff", t)


def darken(h, t):
    return mix(h, "#000000", t)


def argb(h, alpha):
    """'#rrggbb', 0..1 -> '#AARRGGBB' (Qt's QColor format)."""
    return "#%02x%s" % (round(alpha * 255), h.lstrip("#"))


def rgba(h, alpha):
    """'#rrggbb', 0..1 -> '#RRGGBBAA' (Kvantum's colour format)."""
    return "#%s%02x" % (h.lstrip("#"), round(alpha * 255))
