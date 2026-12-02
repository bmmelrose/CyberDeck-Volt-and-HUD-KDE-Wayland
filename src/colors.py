"""KDE colour scheme (.colors) generator - also used as the Plasma style
`colors` file and as the source of the Konsole / Kvantum palettes."""
from palettes import rgb_csv as c, mix, lighten


def scheme(p):
    sec = lambda **kw: kw  # noqa: E731
    view = sec(
        BackgroundNormal=p["base"], BackgroundAlternate=p["alt"],
        ForegroundNormal=p["text"], ForegroundInactive=p["text_dim"],
        ForegroundActive=p["primary"], ForegroundLink=p["link"], ForegroundVisited=p["visited"],
        ForegroundNegative=p["negative"], ForegroundNeutral=p["neutral"], ForegroundPositive=p["positive"],
        DecorationFocus=p["primary"], DecorationHover=p["secondary"])
    window = dict(view, BackgroundNormal=p["bg"], BackgroundAlternate=p["surface"])
    button = dict(view, BackgroundNormal=p["surface"], BackgroundAlternate=p["surface2"])
    header = dict(view, BackgroundNormal=p["void"], BackgroundAlternate=p["bg"])
    header_inactive = dict(header, ForegroundNormal=p["text_dim"])
    tooltip = dict(view, BackgroundNormal=p["void"], BackgroundAlternate=p["bg"])
    complementary = dict(view, BackgroundNormal=p["void"], BackgroundAlternate=p["bg"])
    selection = dict(view, BackgroundNormal=p["sel_bg"], BackgroundAlternate=mix(p["sel_bg"], p["void"], 0.3),
                     ForegroundNormal=p["sel_fg"], ForegroundInactive=mix(p["sel_fg"], p["sel_bg"], 0.35),
                     ForegroundActive=p["void"], ForegroundLink=p["void"], ForegroundVisited=p["surface2"])

    out = []

    def group(name, d):
        out.append("[%s]" % name)
        for k in sorted(d):
            out.append("%s=%s" % (k, c(d[k])))
        out.append("")

    out += ["[ColorEffects:Disabled]", "Color=%s" % c(p["void"]), "ColorAmount=0.55", "ColorEffect=3",
            "ContrastAmount=0.65", "ContrastEffect=1", "IntensityAmount=0.1", "IntensityEffect=2", "",
            "[ColorEffects:Inactive]", "ChangeSelectionColor=true", "Color=%s" % c(p["void"]),
            "ColorAmount=0.025", "ColorEffect=2", "ContrastAmount=0.1", "ContrastEffect=2",
            "Enable=false", "IntensityAmount=0", "IntensityEffect=0", ""]
    group("Colors:Button", button)
    group("Colors:Complementary", complementary)
    group("Colors:Header", header)
    group("Colors:Header][Inactive", header_inactive)
    group("Colors:Selection", selection)
    group("Colors:Tooltip", tooltip)
    group("Colors:View", view)
    group("Colors:Window", window)
    out += ["[General]", "ColorScheme=%s" % p["scheme"], "Name=%s" % p["name"],
            "shadeSortColumn=true", "", "[KDE]", "contrast=4", "",
            "[WM]",
            "activeBackground=%s" % c(p["void"]),
            "activeBlend=%s" % c(p["primary"]),
            "activeForeground=%s" % c(p["text"]),
            "inactiveBackground=%s" % c(p["bg"]),
            "inactiveBlend=%s" % c(p["text_faint"]),
            "inactiveForeground=%s" % c(p["text_dim"]), ""]
    return "\n".join(out)
