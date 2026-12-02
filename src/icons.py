"""Icon theme generator (apps, places, devices, mimetypes, launcher).

Also imported at install time by tools/scan_apps.py to create icons for any
installed application that is not in the curated list.
"""
import os
import re
import hashlib

from geom import chamfer_rect, path_d, fmt
import glyphs
import strokefont
from palettes import mix
from appdb import APPS

ACCENT_GROUPS = {
    "primary": {"terminal", "code", "gear", "chip", "pulse", "power", "shield", "lock", "key",
                "gpu", "disk", "sliders", "log", "deck", "bug", "trash", "search", "vm", "package",
                "archive", "screenshot", "bolt"},
    "secondary": {"globe", "mail", "chat", "network", "cloud", "download", "exchange", "phone",
                  "remote", "signal", "rss", "broadcast", "folder", "ai", "map", "weather", "user", "home"},
    "tertiary": {"document", "spreadsheet", "presentation", "notes", "book", "calendar", "calculator",
                 "sigma", "chart", "coin", "help", "info", "clock", "glyphs", "qr", "printer", "scanner",
                 "flask", "atom", "star", "rocket"},
    "accent4": {"image", "camera", "brush", "pen", "music", "play", "film", "wave", "headphones",
                "mic", "record", "gamepad", "cube3d", "cards", "tiles", "mine", "sudoku", "palette",
                "smile", "wine", "eye", "pie", "monitor"},
}


def accent_for(p, glyph):
    for group, names in ACCENT_GROUPS.items():
        if glyph in names:
            return p[group]
    return p["primary"]


def _colors(p, accent):
    alt = p["secondary"] if accent != p["secondary"] else p["primary"]
    return {"a": accent, "b": alt, "t": p["text"]}


def _plate(p, accent, gid="pg"):
    cuts = {c: 24 for c in p["cuts"]}
    outer = chamfer_rect(8, 8, 112, 112, cuts)
    inner = chamfer_rect(17, 17, 94, 94, {c: 18 for c in p["cuts"]})
    defs = ('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
            '</linearGradient>' % (gid, mix(p["surface2"], accent, 0.10), p["void"]))
    body = []
    body.append('<path d="%s" fill="url(#%s)"/>' % (path_d([outer]), gid))
    # faint scanlines
    for y in range(24, 112, 6):
        body.append('<rect x="14" y="%d" width="100" height="1.2" fill="%s" fill-opacity="0.05"/>' % (y, p["text"]))
    body.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.6" stroke-opacity="0.55"/>' % (
        path_d([inner]), p["line"]))
    body.append('<path d="%s" fill="none" stroke="%s" stroke-width="7" stroke-opacity="0.16" stroke-linejoin="miter"/>' % (
        path_d([outer]), accent))
    body.append('<path d="%s" fill="none" stroke="%s" stroke-width="3.6" stroke-linejoin="miter"/>' % (
        path_d([outer]), accent))
    # corner accent on an uncut corner + tick marks
    if "tl" in p["cuts"]:   # HUD: accent top-right
        body.append('<path d="M96,8 L120,8 L120,32 Z" fill="%s"/>' % accent)
        body.append('<rect x="30" y="4" width="22" height="3" fill="%s"/>' % accent)
    else:                   # VOLT: accent top-left
        body.append('<path d="M8,8 L32,8 L8,32 Z" fill="%s"/>' % accent)
        body.append('<rect x="76" y="4" width="22" height="3" fill="%s"/>' % accent)
    return defs, body


def _tag_chip(p, accent, tag):
    if not tag:
        return []
    size = 10.5 if len(tag) <= 3 else 9
    tw = strokefont.text_width(tag, size)
    w = tw + 12
    h = 17
    y = 96
    if "bl" in p["cuts"]:      # VOLT: chip bottom-right
        x = 112 - w
        cuts = {"tl": 5}
    else:                      # HUD: chip bottom-left
        x = 16
        cuts = {"tr": 5}
    poly = chamfer_rect(x, y, w, h, cuts)
    out = ['<path d="%s" fill="%s"/>' % (path_d([poly]), accent)]
    out.append(strokefont.text_svg(tag, x + w / 2, y + (h - size) / 2, size, p["void"],
                                   stroke=2.3, anchor="middle"))
    return out


def app_icon_svg(p, glyph, tag, accent=None):
    accent = accent or accent_for(p, glyph)
    defs, body = _plate(p, accent)
    g = glyphs.render(glyph, _colors(p, accent), glow=True, scale=0.74, offset=(16.6, 9.5))
    body.append(g)
    body += _tag_chip(p, accent, tag)
    return _doc(defs, body)


def _doc(defs, body, w=128, h=128):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
            '<defs>%s</defs>%s</svg>\n' % (w, h, w, h, defs, "".join(body)))


# ------------------------------------------------------------------ places
def folder_svg(p, emblem=None, accent=None, open_=False):
    accent = accent or (p["secondary"] if p["key"] == "hud" else p["primary"])
    emb_col = p["primary"] if p["key"] == "hud" else p["secondary"]
    defs = ('<linearGradient id="fb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient>'
            '<linearGradient id="ff" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient>' % (
                mix(accent, p["void"], 0.55), mix(accent, p["void"], 0.8),
                mix(accent, p["surface2"], 0.72), mix(accent, p["void"], 0.88)))
    back = [(8, 22), (46, 22), (56, 32), (120, 32), (120, 110), (8, 110)]
    if open_:
        front = [(14, 52), (124, 52), (114, 112), (6, 112)]
    else:
        front = [(8, 46), (120, 46), (120, 98), (108, 110), (8, 110)]
    body = ['<path d="%s" fill="url(#fb)"/>' % path_d([back]),
            '<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linejoin="miter"/>' % (path_d([back]), accent),
            '<path d="%s" fill="url(#ff)"/>' % path_d([front]),
            '<path d="%s" fill="none" stroke="%s" stroke-width="6" stroke-opacity="0.18"/>' % (path_d([front]), accent),
            '<path d="%s" fill="none" stroke="%s" stroke-width="3.4" stroke-linejoin="miter"/>' % (path_d([front]), accent),
            '<rect x="16" y="26" width="22" height="3" fill="%s"/>' % accent]
    for y in range(56, 106, 6):
        body.append('<rect x="12" y="%d" width="104" height="1.2" fill="%s" fill-opacity="0.06"/>' % (y, p["text"]))
    if emblem:
        body.append(glyphs.render(emblem, {"a": emb_col, "b": accent, "t": p["text"]},
                                  glow=True, scale=0.5, offset=(32, 47)))
    return _doc(defs, body)


PLACES = {
    # name: emblem
    "folder": None, "inode-directory": None, "folder-blue": None, "folder-black": None,
    "folder-open": "OPEN", "folder-drag-accept": "OPEN",
    "user-home": "home", "folder-home": "home", "go-home": None,
    "user-desktop": "monitor", "folder-desktop": "monitor", "desktop": "monitor",
    "folder-documents": "document", "folder-document": "document",
    "folder-download": "download", "folder-downloads": "download",
    "folder-music": "music", "folder-sound": "music",
    "folder-pictures": "image", "folder-images": "image", "folder-image": "image",
    "folder-videos": "play", "folder-video": "play", "folder-movies": "play",
    "folder-templates": "notes", "folder-publicshare": "network", "folder-public": "network",
    "folder-remote": "cloud", "folder-network": "network", "network-workgroup": "network",
    "folder-cloud": "cloud", "folder-sync": "cloud", "folder-dropbox": "cloud", "folder-nextcloud": "cloud",
    "folder-development": "code", "folder-script": "code", "folder-code": "code", "folder-git": "git", "folder-github": "git",
    "folder-games": "gamepad", "folder-favorites": "star", "user-bookmarks": "star", "folder-bookmark": "star",
    "folder-root": "lock", "folder-locked": "lock", "folder-encrypted": "lock", "folder-important": "bolt",
    "folder-print": "printer", "folder-recent": "clock", "folder-temp": "clock", "folder-mail": "mail",
    "folder-book": "book", "folder-books": "book", "folder-tar": "archive", "folder-backup": "archive",
    "folder-snap": "package", "folder-appimage": "package", "folder-steam": "gamepad",
}


def trash_svg(p, full=False):
    accent = p["primary"]
    defs, body = _plate(p, accent)
    body.append(glyphs.render("trash", _colors(p, accent), glow=True, scale=0.82, offset=(11.5, 6)))
    if full:
        body.append('<path d="M44,32 L60,22 L76,30 L86,22" fill="none" stroke="%s" stroke-width="4"/>' % p["tertiary"])
    return _doc(defs, body)


# ------------------------------------------------------------------ devices
DEVICES = {
    "computer": ("monitor", "SYS"), "computer-laptop": ("monitor", "LAP"), "video-display": ("monitor", "DSP"),
    "drive-harddisk": ("disk", "HDD"), "drive-harddisk-solidstate": ("disk", "SSD"), "drive-harddisk-system": ("disk", "SYS"),
    "drive-removable-media": ("disk", "EXT"), "drive-removable-media-usb": ("disk", "USB"),
    "drive-removable-media-usb-pendrive": ("disk", "USB"), "media-flash": ("chip", "SD"), "media-flash-sd-mmc": ("chip", "SD"),
    "drive-optical": ("record", "OPT"), "media-optical": ("record", "DVD"), "media-optical-cd": ("record", "CD"),
    "input-keyboard": ("glyphs", "KBD"), "input-mouse": ("pen", "MSE"), "input-gaming": ("gamepad", "PAD"),
    "input-tablet": ("pen", "TAB"), "audio-card": ("wave", "SND"), "audio-headphones": ("headphones", "HP"),
    "audio-speakers": ("wave", "SPK"), "camera-photo": ("camera", "CAM"), "camera-web": ("camera", "WEB"),
    "phone": ("phone", "TEL"), "smartphone": ("phone", "TEL"), "printer": ("printer", "PRN"), "scanner": ("scanner", "SCN"),
    "network-wired": ("network", "LAN"), "network-wireless": ("signal", "WLN"), "bluetooth": ("signal", "BT"),
    "cpu": ("chip", "CPU"), "memory": ("chip", "RAM"), "battery": ("bolt", "BAT"), "uninterruptible-power-supply": ("bolt", "UPS"),
}


# ------------------------------------------------------------------ mimetypes
MIMES = {
    "text-plain": ("TXT", "document"), "text-x-generic": ("TXT", "document"), "text-x-log": ("LOG", "log"),
    "text-x-script": ("SH", "terminal"), "application-x-shellscript": ("SH", "terminal"), "text-x-shellscript": ("SH", "terminal"),
    "text-x-python": ("PY", "code"), "text-x-python3": ("PY", "code"), "text-x-csrc": ("C", "code"), "text-x-c": ("C", "code"),
    "text-x-c++src": ("CPP", "code"), "text-x-chdr": ("H", "code"), "text-x-c++hdr": ("HPP", "code"),
    "text-x-java": ("JAV", "code"), "text-x-rust": ("RS", "code"), "text-x-go": ("GO", "code"),
    "application-javascript": ("JS", "code"), "text-javascript": ("JS", "code"), "application-x-javascript": ("JS", "code"),
    "application-typescript": ("TS", "code"), "text-x-typescript": ("TS", "code"),
    "text-html": ("HTM", "globe"), "application-xhtml+xml": ("HTM", "globe"), "text-css": ("CSS", "palette"),
    "application-json": ("JSN", "code"), "application-xml": ("XML", "code"), "text-xml": ("XML", "code"),
    "text-markdown": ("MD", "document"), "text-x-markdown": ("MD", "document"), "text-x-makefile": ("MK", "gear"),
    "text-x-cmake": ("CMK", "gear"), "application-x-yaml": ("YML", "code"), "text-x-yaml": ("YML", "code"),
    "application-toml": ("TML", "code"), "text-x-patch": ("DIF", "git"), "text-x-diff": ("DIF", "git"),
    "text-csv": ("CSV", "spreadsheet"), "text-x-tex": ("TEX", "sigma"), "application-x-desktop": ("DSK", "rocket"),
    "application-pdf": ("PDF", "book"), "application-epub+zip": ("EPB", "book"),
    "x-office-document": ("DOC", "document"), "x-office-spreadsheet": ("XLS", "spreadsheet"),
    "x-office-presentation": ("PPT", "presentation"), "x-office-drawing": ("DRW", "pen"),
    "application-vnd.oasis.opendocument.text": ("ODT", "document"),
    "application-vnd.oasis.opendocument.spreadsheet": ("ODS", "spreadsheet"),
    "application-vnd.oasis.opendocument.presentation": ("ODP", "presentation"),
    "application-vnd.oasis.opendocument.graphics": ("ODG", "pen"),
    "application-msword": ("DOC", "document"), "application-rtf": ("RTF", "document"),
    "application-vnd.openxmlformats-officedocument.wordprocessingml.document": ("DOC", "document"),
    "application-vnd.ms-excel": ("XLS", "spreadsheet"),
    "application-vnd.openxmlformats-officedocument.spreadsheetml.sheet": ("XLS", "spreadsheet"),
    "application-vnd.ms-powerpoint": ("PPT", "presentation"),
    "application-vnd.openxmlformats-officedocument.presentationml.presentation": ("PPT", "presentation"),
    "image-x-generic": ("IMG", "image"), "image-png": ("PNG", "image"), "image-jpeg": ("JPG", "image"),
    "image-gif": ("GIF", "image"), "image-webp": ("WBP", "image"), "image-svg+xml": ("SVG", "pen"),
    "image-svg+xml-compressed": ("SVG", "pen"), "image-bmp": ("BMP", "image"), "image-tiff": ("TIF", "image"),
    "image-x-xcf": ("XCF", "brush"), "image-x-krita": ("KRA", "brush"), "image-vnd.adobe.photoshop": ("PSD", "brush"),
    "image-heif": ("HEI", "image"), "image-avif": ("AVF", "image"),
    "audio-x-generic": ("AUD", "music"), "audio-mpeg": ("MP3", "music"), "audio-flac": ("FLC", "music"),
    "audio-x-flac": ("FLC", "music"), "audio-x-wav": ("WAV", "wave"), "audio-ogg": ("OGG", "music"),
    "audio-x-vorbis+ogg": ("OGG", "music"), "audio-mp4": ("M4A", "music"), "audio-x-opus+ogg": ("OPS", "music"),
    "video-x-generic": ("VID", "play"), "video-mp4": ("MP4", "play"), "video-x-matroska": ("MKV", "play"),
    "video-webm": ("WBM", "play"), "video-x-msvideo": ("AVI", "play"), "video-quicktime": ("MOV", "play"),
    "application-zip": ("ZIP", "archive"), "application-x-zip": ("ZIP", "archive"),
    "application-x-tar": ("TAR", "archive"), "application-x-compressed-tar": ("TGZ", "archive"),
    "application-x-bzip-compressed-tar": ("TBZ", "archive"), "application-x-xz-compressed-tar": ("TXZ", "archive"),
    "application-x-zstd-compressed-tar": ("TZS", "archive"), "application-x-7z-compressed": ("7Z", "archive"),
    "application-x-rar": ("RAR", "archive"), "application-vnd.rar": ("RAR", "archive"),
    "application-gzip": ("GZ", "archive"), "application-x-gzip": ("GZ", "archive"), "application-x-xz": ("XZ", "archive"),
    "application-x-archive": ("ARC", "archive"), "package-x-generic": ("PKG", "package"),
    "application-x-deb": ("DEB", "package"), "application-vnd.debian.binary-package": ("DEB", "package"),
    "application-x-rpm": ("RPM", "package"), "application-x-appimage": ("APP", "rocket"),
    "application-vnd.appimage": ("APP", "rocket"), "application-vnd.flatpak.ref": ("FPK", "package"),
    "application-vnd.flatpak": ("FPK", "package"), "application-vnd.snap": ("SNP", "package"),
    "application-x-executable": ("EXE", "gear"), "application-x-sharedlib": ("LIB", "chip"),
    "application-x-object": ("OBJ", "chip"), "application-x-ms-dos-executable": ("EXE", "wine"),
    "application-x-msi": ("MSI", "wine"), "application-x-iso9660-image": ("ISO", "disk"),
    "application-x-cd-image": ("ISO", "disk"), "application-x-raw-disk-image": ("IMG", "disk"),
    "application-x-sqlite3": ("SQL", "database"), "application-sql": ("SQL", "database"),
    "application-x-bittorrent": ("TOR", "download"), "application-octet-stream": ("BIN", "chip"),
    "unknown": ("???", "help"), "font-x-generic": ("FNT", "glyphs"), "application-x-font-ttf": ("TTF", "glyphs"),
    "font-ttf": ("TTF", "glyphs"), "font-otf": ("OTF", "glyphs"), "application-x-font-otf": ("OTF", "glyphs"),
    "application-pgp-keys": ("PGP", "key"), "application-x-pem-key": ("KEY", "key"), "application-x-x509-ca-cert": ("CRT", "key"),
    "text-x-authors": ("TXT", "user"), "text-x-readme": ("TXT", "info"), "text-x-copying": ("TXT", "info"),
    "application-x-kdenlive": ("KDN", "film"), "application-x-blender": ("BLN", "cube3d"),
    "model-stl": ("STL", "cube3d"), "model-obj": ("OBJ", "cube3d"),
    "text-calendar": ("ICS", "calendar"), "text-vcard": ("VCF", "user"), "message-rfc822": ("EML", "mail"),
}


def mime_svg(p, tag, glyph):
    accent = accent_for(p, glyph)
    defs = ('<linearGradient id="mg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
            '<stop offset="1" stop-color="%s"/></linearGradient>' % (mix(p["surface2"], accent, 0.08), p["void"]))
    page = [(22, 6), (84, 6), (106, 28), (106, 122), (22, 122)]
    body = ['<path d="%s" fill="url(#mg)"/>' % path_d([page])]
    for y in range(14, 118, 6):
        body.append('<rect x="26" y="%d" width="76" height="1.2" fill="%s" fill-opacity="0.05"/>' % (y, p["text"]))
    body += ['<path d="%s" fill="none" stroke="%s" stroke-width="6" stroke-opacity="0.16"/>' % (path_d([page]), accent),
             '<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linejoin="miter"/>' % (path_d([page]), accent),
             '<path d="M84,6 L84,28 L106,28" fill="none" stroke="%s" stroke-width="3"/>' % accent,
             '<path d="M84,10 L84,28 L102,28 Z" fill="%s" fill-opacity="0.35"/>' % accent]
    body.append(glyphs.render(glyph, _colors(p, accent), glow=False, scale=0.52, offset=(30.5, 18)))
    # label band
    body.append('<rect x="22" y="88" width="84" height="24" fill="%s"/>' % accent)
    size = 14 if len(tag) <= 3 else 11
    body.append(strokefont.text_svg(tag, 64, 100 - size / 2, size, p["void"], stroke=3, anchor="middle"))
    return _doc(defs, body)


# ------------------------------------------------------------------ helpers
def tag_from_name(name):
    words = re.findall(r"[A-Za-z0-9]+", name or "")
    words = [w for w in words if w.lower() not in ("the", "of", "and", "for", "kde", "gnome", "desktop", "app")] or words
    if not words:
        return "APP"
    if len(words) == 1:
        w = words[0].upper()
        cons = w[0] + "".join(c for c in w[1:] if c not in "AEIOU")
        return (cons if len(cons) >= 3 else w)[:3]
    return "".join(w[0] for w in words[:3]).upper()


def glyph_from_categories(cats):
    from appdb import CATEGORY_GLYPHS
    toks = set((cats or "").split(";"))
    for tok, g in CATEGORY_GLYPHS:
        if tok in toks:
            return g
    return "deck"


def icon_index():
    """name -> (glyph, tag) for every curated application icon name."""
    idx = {}
    for names, glyph, tag in APPS:
        for n in names:
            idx.setdefault(n, (glyph, tag))
    return idx


def index_theme(p, comment, inherits):
    dirs = ["scalable/apps", "scalable/places", "scalable/devices", "scalable/mimetypes"]
    ctx = {"apps": "Applications", "places": "Places", "devices": "Devices", "mimetypes": "MimeTypes"}
    s = ["[Icon Theme]",
         "Name=%s" % p["name"],
         "Comment=%s" % comment,
         "Inherits=%s" % inherits,
         "Example=folder",
         "DisplayDepth=32",
         "LinkOverlay=emblem-symbolic-link",
         "LockOverlay=emblem-locked",
         "ZipOverlay=emblem-package",
         "DesktopDefault=48", "DesktopSizes=16,22,32,48,64,128,256",
         "ToolbarDefault=22", "ToolbarSizes=16,22,32,48",
         "MainToolbarDefault=22", "MainToolbarSizes=16,22,32,48",
         "SmallDefault=16", "SmallSizes=16,22,32,48",
         "PanelDefault=48", "PanelSizes=16,22,32,48,64,128,256",
         "DialogDefault=32", "DialogSizes=16,22,32,48,64,128,256",
         "FollowsColorScheme=false",
         "Directories=%s" % ",".join(dirs),
         ""]
    for d in dirs:
        s += ["[%s]" % d, "Size=128", "MinSize=8", "MaxSize=512",
              "Context=%s" % ctx[d.split("/")[1]], "Type=Scalable", ""]
    return "\n".join(s)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def build(p, outdir, inherits="breeze-dark,breeze,hicolor"):
    root = os.path.join(outdir, p["slug"])
    count = 0
    seen = set()
    for names, glyph, tag in APPS:
        svg = app_icon_svg(p, glyph, tag)
        for n in names:
            if n in seen:
                continue
            seen.add(n)
            write(os.path.join(root, "scalable/apps", n + ".svg"), svg)
            count += 1
    # launcher / branding
    logo = app_icon_svg(p, "deck", "", accent=p["primary"])
    for n in ("start-here", "start-here-kde", "start-here-kde-plasma", "start-here-kde-symbolic",
              "start-here-kde-plasma-symbolic", "start-here-symbolic", "cyberdeck", "plasma",
              "kde", "distributor-logo", "distributor-logo-symbolic"):
        write(os.path.join(root, "scalable/apps", n + ".svg"), logo)
        count += 1
    # places
    for n, emb in PLACES.items():
        if emb == "OPEN":
            svg = folder_svg(p, None, open_=True)
        else:
            svg = folder_svg(p, emb)
        write(os.path.join(root, "scalable/places", n + ".svg"), svg)
        count += 1
    for n in ("user-trash", "trash-empty"):
        write(os.path.join(root, "scalable/places", n + ".svg"), trash_svg(p, False)); count += 1
    for n in ("user-trash-full", "trash-full"):
        write(os.path.join(root, "scalable/places", n + ".svg"), trash_svg(p, True)); count += 1
    # devices
    for n, (glyph, tag) in DEVICES.items():
        write(os.path.join(root, "scalable/devices", n + ".svg"), app_icon_svg(p, glyph, tag))
        count += 1
    # mimetypes
    for n, (tag, glyph) in MIMES.items():
        write(os.path.join(root, "scalable/mimetypes", n + ".svg"), mime_svg(p, tag, glyph))
        count += 1
    write(os.path.join(root, "index.theme"), index_theme(
        p, "Original cyberpunk icon set - %s" % p["tagline"].title(), inherits))
    return count
