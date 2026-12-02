"""Global theme (look-and-feel) + splash screen + logo + SDDM package builders."""
import json
import os
import shutil

import glyphs
import strokefont
from geom import chamfer_rect, path_d, fmt
from palettes import mix

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "templates")


# ------------------------------------------------------------------ logo
def logo_svg(p, mono=None, opacity=1.0):
    """1000x280 wordmark: deck plate + CYBERDECK + variant chip.
    mono: draw everything in one colour (used for glitch echo layers)."""
    P = mono or p["primary"]
    S = mono or p["secondary"]
    T = mono or p["text"]
    V = p["void"]
    body = []
    cuts = {c: 34 for c in p["cuts"]}
    plate = chamfer_rect(10, 20, 240, 240, cuts)
    body.append('<path d="%s" fill="%s" fill-opacity="%s"/>' % (path_d([plate]), V if not mono else mono,
                                                                 fmt(0.85 if not mono else 0.25)))
    body.append('<path d="%s" fill="none" stroke="%s" stroke-width="8" stroke-linejoin="miter"/>' % (path_d([plate]), P))
    body.append(glyphs.render("deck", {"a": P, "b": S, "t": T}, glow=not mono, scale=1.6, offset=(27, 30)))
    tsize = 90
    tw_word = strokefont.text_width("CYBERDECK", tsize)
    x_end = 290 + tw_word
    body.append(strokefont.text_svg("CYBERDECK", 290, 64, tsize, T, stroke=12))
    body.append('<rect x="290" y="178" width="%s" height="6" fill="%s"/>' % (fmt(tw_word - 150), P))
    chip_txt = p["key"].upper()
    tw = strokefont.text_width(chip_txt, 30)
    cw = tw + 36
    cx0 = x_end - cw
    chip = chamfer_rect(cx0, 196, cw, 50, {"tl": 12} if "tl" not in p["cuts"] else {"tr": 12})
    body.append('<path d="%s" fill="%s"/>' % (path_d([chip]), S))
    body.append(strokefont.text_svg(chip_txt, cx0 + cw / 2, 206, 30, V if not mono else "#000000",
                                    stroke=5.5, anchor="middle"))
    w = int(x_end + 24)
    g = "".join(body)
    if opacity < 1:
        g = '<g opacity="%s">%s</g>' % (fmt(opacity), g)
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="280" viewBox="0 0 %d 280">%s</svg>\n' % (w, w, g)


def scanlines_png(path):
    from PIL import Image
    im = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    for x in range(4):
        im.putpixel((x, 0), (0, 0, 0, 110))
    im.save(path)


def _fill(text, p):
    rep = {"@@VOID@@": p["void"], "@@PRIMARY@@": p["primary"], "@@SECONDARY@@": p["secondary"],
           "@@TERTIARY@@": p["tertiary"], "@@TEXT@@": p["text"], "@@DIM@@": p["text_dim"], "@@BG@@": p["bg"],
           "@@TAGLINE@@": p["tagline"]}
    for k, v in rep.items():
        text = text.replace(k, v)
    return text


# ------------------------------------------------------------------ look and feel
LAYOUT_JS = r"""// CyberDeck desktop layout (applied only when you choose "apply layout").
// Top bar: launcher, global menu, clock, tray.  Bottom: floating icon dock.
var top = new Panel
top.location = "top"
top.height = Math.round(gridUnit * 1.8)
try { top.floating = false } catch (e) {}
var kickoff = top.addWidget("org.kde.plasma.kickoff")
kickoff.currentConfigGroup = ["General"]
kickoff.writeConfig("icon", "start-here-kde-plasma")
top.addWidget("org.kde.plasma.appmenu")
top.addWidget("org.kde.plasma.panelspacer")
var clock = top.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("showSeconds", 2)   // 0 never, 1 tooltip, 2 always
clock.writeConfig("dateFormat", "isoDate")
top.addWidget("org.kde.plasma.panelspacer")
top.addWidget("org.kde.plasma.pager")
top.addWidget("org.kde.plasma.systemtray")

var dock = new Panel
dock.location = "bottom"
dock.height = Math.round(gridUnit * 3.2)
try { dock.floating = true } catch (e) {}
try { dock.lengthMode = "fit" } catch (e) {}
try { dock.alignment = "center" } catch (e) {}
try { dock.hiding = "dodgewindows" } catch (e) {}
var tasks = dock.addWidget("org.kde.plasma.icontasks")
tasks.currentConfigGroup = ["General"]
tasks.writeConfig("launchers", ["applications:org.kde.dolphin.desktop",
                                "applications:org.kde.konsole.desktop",
                                "applications:firefox.desktop",
                                "applications:org.kde.kate.desktop",
                                "applications:systemsettings.desktop"])
dock.addWidget("org.kde.plasma.marginsseparator")
dock.addWidget("org.kde.plasma.trash")

var allDesktops = desktops()
for (var i = 0; i < allDesktops.length; ++i) {
    var d = allDesktops[i]
    d.wallpaperPlugin = "org.kde.image"
}
"""


def build_lnf(p, outdir, wallpaper_files):
    root = os.path.join(outdir, p["lnf"])
    if os.path.isdir(root):
        shutil.rmtree(root)
    c = os.path.join(root, "contents")
    os.makedirs(os.path.join(c, "splash", "images"))
    os.makedirs(os.path.join(c, "layouts"))
    os.makedirs(os.path.join(c, "previews"))
    meta = {
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [{"Name": "CyberDeck Project"}],
            "Category": "",
            "Description": "%s - complete cyberpunk desktop (%s)" % (p["name"], p["tagline"].title()),
            "Id": p["lnf"],
            "License": "GPL-3.0-or-later",
            "Name": p["name"],
            "Version": "1.0.0",
            "Website": "",
        },
    }
    with open(os.path.join(root, "metadata.json"), "w") as fh:
        json.dump(meta, fh, indent=4)
    defaults = """[kdeglobals][KDE]
widgetStyle=kvantum

[kdeglobals][General]
ColorScheme=%(scheme)s

[kdeglobals][Icons]
Theme=%(slug)s

[plasmarc][Theme]
name=%(lower)s

[Wallpaper]
Image=%(slug)s

[kcminputrc][Mouse]
cursorTheme=%(slug)s-Cursors

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__%(slug)s

[KSplash]
Theme=%(lnf)s
""" % p
    with open(os.path.join(c, "defaults"), "w") as fh:
        fh.write(defaults)
    with open(os.path.join(c, "layouts", "org.kde.plasma.desktop-layout.js"), "w") as fh:
        fh.write(LAYOUT_JS)
    # splash
    with open(os.path.join(TPL, "splash", "Splash.qml")) as fh:
        qml = _fill(fh.read(), p)
    with open(os.path.join(c, "splash", "Splash.qml"), "w") as fh:
        fh.write(qml)
    img = os.path.join(c, "splash", "images")
    with open(os.path.join(img, "logo.svg"), "w") as fh:
        fh.write(logo_svg(p))
    with open(os.path.join(img, "logo-echo-a.svg"), "w") as fh:
        fh.write(logo_svg(p, mono=p["secondary"], opacity=0.8))
    with open(os.path.join(img, "logo-echo-b.svg"), "w") as fh:
        fh.write(logo_svg(p, mono=p["tertiary"] if p["key"] == "hud" else p["accent4"], opacity=0.8))
    scanlines_png(os.path.join(img, "scanlines.png"))
    import wallpapers
    wallpapers.render_jpg(p, 1920, 1080, os.path.join(img, "background.jpg"), minimal=True)
    wallpapers.render_jpg(p, 1080, 1920, os.path.join(img, "background-portrait.jpg"), minimal=True)
    return root


# ------------------------------------------------------------------ sddm
def build_sddm(p, outdir, wallpaper_files):
    root = os.path.join(outdir, p["lower"])
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root)
    for f in ("Main.qml", "ChamferFrame.qml", "CyberButton.qml", "Selector.qml"):
        shutil.copy(os.path.join(TPL, "sddm", f), os.path.join(root, f))
    import wallpapers
    wallpapers.render_jpg(p, 3840, 2160, os.path.join(root, "background.jpg"), minimal=True)
    wallpapers.render_jpg(p, 2160, 3840, os.path.join(root, "background-portrait.jpg"), minimal=True)
    scanlines_png(os.path.join(root, "scanlines.png"))
    cuts = " ".join(p["cuts"])
    conf = """[General]
type=image
background=background.jpg
backgroundPortrait=background-portrait.jpg
voidColor=%(void)s
bgColor=%(bg)s
primaryColor=%(primary)s
secondaryColor=%(secondary)s
tertiaryColor=%(tertiary)s
textColor=%(text)s
dimColor=%(text_dim)s
negativeColor=%(negative)s
accentCorner=%(accent_corner)s
tagline=%(tagline)s
displayFont=
uiFont=
displayFamily=Noto Sans
uiFamily=Noto Sans
monoFamily=Hack
""" % p
    conf += "cuts=%s\n" % cuts
    with open(os.path.join(root, "theme.conf"), "w") as fh:
        fh.write(conf)
    with open(os.path.join(root, "metadata.desktop"), "w") as fh:
        fh.write("""[SddmGreeterTheme]
Name=%(name)s
Description=%(name)s login screen - angular HUD panel, live clock, glitch feedback
Author=CyberDeck Project
Copyright=(c) CyberDeck Project
License=GPL-3.0-or-later
Type=sddm-theme
Version=1.0.0
Website=
Screenshot=preview.png
MainScript=Main.qml
ConfigFile=theme.conf
Theme-Id=%(lower)s
Theme-API=2.0
QtVersion=6
""" % p)
    return root
