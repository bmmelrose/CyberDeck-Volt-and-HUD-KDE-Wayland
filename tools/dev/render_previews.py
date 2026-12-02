#!/usr/bin/env python3
"""Developer tool: render real screenshots of the SDDM theme, the splash
screen and a desktop mock-up (using the actual theme SVGs) into screenshots/.

It drives the system Qt6 SDDM greeter in --test-mode with the offscreen
platform plugin, so nothing is shown on screen and nothing is installed.
Requires: sddm-greeter-qt6 (package sddm), ksvg QML module (Plasma 6).

Usage: python3 tools/dev/render_previews.py [--only hud|volt]
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
THEMES = os.path.join(ROOT, "themes")
SHOTS = os.path.join(ROOT, "screenshots")
sys.path.insert(0, os.path.join(ROOT, "src"))
from palettes import PALETTES  # noqa: E402

META = "[SddmGreeterTheme]\nName=preview\nMainScript=Main.qml\nConfigFile=theme.conf\nTheme-API=2.0\nQtVersion=6\n"


def run_greeter(theme_dir, out_png):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
    try:
        subprocess.run(["sddm-greeter-qt6", "--test-mode", "--theme", theme_dir], env=env,
                       timeout=40, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        pass
    if not os.path.exists(out_png):
        raise SystemExit("render failed: %s" % out_png)


def grab_wrapper(inner, w, h, out_png, delay=3000):
    return """import QtQuick 2.15
Item {
    width: %d; height: %d
    %s
    Timer { interval: %d; running: true; onTriggered: target.grabToImage(function(r) { r.saveToFile("%s"); Qt.quit() }) }
}
""" % (w, h, inner, delay, out_png)


def sddm_shot(key, w, h, out_png):
    p = PALETTES[key]
    tmp = tempfile.mkdtemp(prefix="cd-sddm-")
    try:
        d = os.path.join(tmp, "t")
        shutil.copytree(os.path.join(THEMES, "sddm", p["lower"]), d)
        os.rename(os.path.join(d, "Main.qml"), os.path.join(d, "ThemeMain.qml"))
        # neutral demo accounts instead of the real users of the build machine
        # (ids in the wrapper shadow the greeter's context properties)
        fake = ("ListModel { id: userModel; property int lastIndex: 0; property string lastUser: \"operator\"\n"
                "        ListElement { name: \"operator\"; realName: \"Operator\"; icon: \"\"; homeDir: \"\"; needsPassword: true }\n"
                "        ListElement { name: \"netrider\"; realName: \"Net Rider\"; icon: \"\"; homeDir: \"\"; needsPassword: true } }\n    ")
        with open(os.path.join(d, "Main.qml"), "w") as fh:
            fh.write(grab_wrapper(fake + "ThemeMain { id: target; width: %d; height: %d }" % (w, h), w, h, out_png))
        run_greeter(d, out_png)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def splash_shot(key, w, h, out_png):
    p = PALETTES[key]
    tmp = tempfile.mkdtemp(prefix="cd-splash-")
    try:
        d = os.path.join(tmp, "t")
        shutil.copytree(os.path.join(THEMES, "plasma", "look-and-feel", p["lnf"], "contents", "splash"), d)
        inner = ("Splash { id: target; width: %d; height: %d; Component.onCompleted: stageTimer.start() }\n"
                 "    Timer { id: stageTimer; interval: 250; repeat: true; onTriggered: if (target.stage < 5) target.stage++ }"
                 % (w, h))
        with open(os.path.join(d, "Main.qml"), "w") as fh:
            fh.write(grab_wrapper(inner, w, h, out_png, delay=3400))
        with open(os.path.join(d, "metadata.desktop"), "w") as fh:
            fh.write(META)
        open(os.path.join(d, "theme.conf"), "w").close()
        run_greeter(d, out_png)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


DESKTOP_QML = r"""import QtQuick 2.15
import org.kde.ksvg 1.0 as KSvg
Item {
    id: target
    width: 1920; height: 1080
    property string ps: "@@PS@@/"
    property string au: "@@AU@@/"
    property string ic: "@@IC@@/"
    property color cText: "@@TEXT@@"
    property color cDim: "@@DIM@@"
    property color cP: "@@P@@"
    property color cS: "@@S@@"
    property color cT: "@@T@@"
    property color cBg: "@@BG@@"
    Image { anchors.fill: parent; source: "@@WALL@@"; fillMode: Image.PreserveAspectCrop }

    // ---- terminal window
    Item {
        x: 330; y: 90; width: 1000; height: 560
        KSvg.FrameSvgItem { anchors.fill: parent; imagePath: au + "decoration.svg"; prefix: "decoration" }
        Rectangle { x: 16; y: 48; width: parent.width - 32; height: parent.height - 64; color: cBg; opacity: @@KOP@@ }
        // titlebar buttons on the LEFT: close, maximize, minimize (ButtonsOnLeft=XAI)
        Row { id: tbButtons; x: 22; y: 19; spacing: 2
            Repeater { model: ["close", "maximize", "minimize"]
                KSvg.SvgItem { width: 30; height: 24; imagePath: au + modelData + ".svg"; elementId: "active-center" } } }
        Text { x: tbButtons.x + tbButtons.width + 10 + 10; y: 18; height: 26; verticalAlignment: Text.AlignVCenter; text: "~ : zsh — Konsole"; color: cText; font.pixelSize: 14 }
        Column {
            x: 34; y: 64; spacing: 4
            Repeater {
                model: [
                    ["╭─", "@@FRAME@@", "operator", "@@USER@@", " at ", "@@CONN@@", "netdeck", "@@HOST@@", " in ", "@@CONN@@", "~/projects/cyberdeck", "@@DIR@@", " on ", "@@CONN@@", "main", "@@BRANCH@@", "✘✘✘", "@@DIRTY@@", " 26-12-02 - 22:47:13", "@@TIME@@"],
                    ["╰─", "@@FRAME@@", "⠠⠵ ", "@@CHAR@@", "neofetch --off", "@@TEXT@@"],
                    ["  OS      ", "@@P@@", "TUXEDO OS 24.04 x86_64", "@@TEXT@@"],
                    ["  Kernel  ", "@@P@@", "7.0.0-tuxedo", "@@TEXT@@"],
                    ["  DE      ", "@@P@@", "KDE Plasma 6.6 (Wayland)", "@@TEXT@@"],
                    ["  Theme   ", "@@P@@", "@@NAME@@ [Plasma], Kvantum [Qt]", "@@TEXT@@"],
                    ["  Icons   ", "@@P@@", "@@NAME@@ [1170+ icons]", "@@TEXT@@"],
                    ["  Shell   ", "@@P@@", "zsh 5.9 + oh-my-zsh", "@@TEXT@@"],
                    ["", "@@TEXT@@"],
                    ["╭─", "@@FRAME@@", "operator", "@@USER@@", " at ", "@@CONN@@", "netdeck", "@@HOST@@", " in ", "@@CONN@@", "~", "@@DIR@@", " 26-12-02 - 22:47:20", "@@TIME@@"],
                    ["╰─", "@@FRAME@@", "○ ", "@@CHAR@@", "█", "@@P@@"]
                ]
                Row {
                    property var seg: modelData
                    Repeater { model: seg.length / 2
                        Text { text: seg[index * 2]; color: seg[index * 2 + 1]; font.family: "Hack"; font.pixelSize: 17
                               font.bold: seg[index * 2 + 1] === "@@DIR@@" } }
                }
            }
        }
    }

    // ---- launcher popup
    KSvg.FrameSvgItem {
        id: menu
        x: 24; y: 418; width: 420; height: 560
        imagePath: ps + "translucent/dialogs/background.svg"
        KSvg.FrameSvgItem { x: menu.margins.left; y: menu.margins.top; width: menu.width - menu.margins.left - menu.margins.right; height: 56
            imagePath: ps + "widgets/plasmoidheading.svg"; prefix: "header"
            Image { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 36; height: 36; source: ic + "places/user-home.svg"; sourceSize: Qt.size(36, 36) }
            Text { x: 60; anchors.verticalCenter: parent.verticalCenter; text: "OPERATOR // APPLICATIONS"; color: cText; font.pixelSize: 15; font.letterSpacing: 2 } }
        Item { x: 18; y: 82; width: 384; height: 36
            KSvg.FrameSvgItem { anchors.fill: parent; imagePath: ps + "widgets/lineedit.svg"; prefix: "base" }
            KSvg.FrameSvgItem { anchors.fill: parent; imagePath: ps + "widgets/lineedit.svg"; prefix: "focus" }
            Text { x: 12; anchors.verticalCenter: parent.verticalCenter; text: "search_"; color: cDim; font.pixelSize: 14 } }
        Column { x: 18; y: 132; spacing: 4
            Repeater {
                model: [["firefox", "Firefox"], ["org.kde.dolphin", "Dolphin"], ["utilities-terminal", "Konsole"], ["kate", "Kate"],
                        ["libreoffice-writer", "LibreOffice Writer"], ["vlc", "VLC"], ["steam", "Steam"], ["preferences-system", "System Settings"],
                        ["org.kde.discover", "Discover"]]
                KSvg.FrameSvgItem { width: 384; height: 42; imagePath: ps + "widgets/viewitem.svg"; prefix: index == 2 ? "selected+hover" : (index == 4 ? "hover" : "normal")
                    Image { x: 8; anchors.verticalCenter: parent.verticalCenter; width: 32; height: 32; source: ic + "apps/" + modelData[0] + ".svg"; sourceSize: Qt.size(32, 32) }
                    Text { x: 52; anchors.verticalCenter: parent.verticalCenter; text: modelData[1]; color: cText; font.pixelSize: 15 } } } }
    }

    // ---- desktop widget
    KSvg.FrameSvgItem { x: 1420; y: 110; width: 440; height: 230; imagePath: ps + "translucent/widgets/background.svg"
        Column { x: 30; y: 26; spacing: 6
            Text { text: "22:47"; color: cText; font.pixelSize: 72; font.weight: Font.Light }
            Text { text: "WEDNESDAY // 02.12.2026"; color: cDim; font.family: "Hack"; font.pixelSize: 15; font.letterSpacing: 2 }
            Text { text: "@@TAG@@"; color: cS; font.family: "Hack"; font.pixelSize: 12; font.letterSpacing: 3 } } }
    // ---- notification / tooltip
    KSvg.FrameSvgItem { x: 1420; y: 370; width: 440; height: 96; imagePath: ps + "translucent/widgets/tooltip.svg"
        Image { x: 16; anchors.verticalCenter: parent.verticalCenter; width: 48; height: 48; source: ic + "apps/org.kde.discover.svg"; sourceSize: Qt.size(48, 48) }
        Column { x: 80; anchors.verticalCenter: parent.verticalCenter; spacing: 4
            Text { text: "UPDATES AVAILABLE"; color: cText; font.pixelSize: 15; font.bold: true; font.letterSpacing: 1 }
            Text { text: "12 packages ready to install"; color: cDim; font.pixelSize: 14 } } }

    // ---- floating dock
    KSvg.FrameSvgItem {
        id: dock
        width: dockRow.width + 28; height: 74
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height - height - 14
        imagePath: ps + "translucent/widgets/panel-background.svg"
        Row { id: dockRow; x: 14; y: 8; spacing: 6
            Repeater {
                model: ["start-here-kde-plasma", "org.kde.dolphin", "utilities-terminal", "firefox", "kate", "thunderbird", "vlc", "gimp", "steam", "code", "discord", "preferences-system"]
                Item { width: 58; height: 58
                    KSvg.FrameSvgItem { anchors.fill: parent; imagePath: ps + "widgets/tasks.svg"; prefix: index == 2 ? "focus" : (index == 3 || index == 1 ? "normal" : (index == 8 ? "attention" : "")); visible: prefix !== "" }
                    Image { anchors.centerIn: parent; width: 44; height: 44; source: ic + "apps/" + modelData + ".svg"; sourceSize: Qt.size(44, 44) } } } }
    }
    // ---- top bar
    KSvg.FrameSvgItem { x: 0; y: 0; width: parent.width; height: 40; imagePath: ps + "translucent/widgets/panel-background.svg"; enabledBorders: KSvg.FrameSvg.BottomBorder
        Image { x: 10; anchors.verticalCenter: parent.verticalCenter; width: 28; height: 28; source: ic + "apps/start-here-kde-plasma.svg"; sourceSize: Qt.size(28, 28) }
        Row { x: 52; anchors.verticalCenter: parent.verticalCenter; spacing: 22
            Repeater { model: ["File", "Edit", "View", "Bookmarks", "Plugins", "Settings", "Help"]
                Text { text: modelData; color: cText; font.pixelSize: 14 } } }
        Text { anchors.centerIn: parent; text: "WED 02 DEC  22:47:13"; color: cText; font.family: "Hack"; font.pixelSize: 14; font.letterSpacing: 2 }
        Row { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 12
            Repeater { model: ["network", "audio", "battery"]
                Rectangle { width: 18; height: 18; color: "transparent"; border.color: index == 0 ? cS : cText; border.width: 2 } } }
    }
}
"""


def desktop_shot(key, out_png):
    p = PALETTES[key]
    import terminal
    tmp = tempfile.mkdtemp(prefix="cd-desk-")
    try:
        d = os.path.join(tmp, "t")
        os.makedirs(d)
        q = DESKTOP_QML
        pc = {r: c[key] for r, c in terminal.PROMPT_COLORS.items()}
        rep = {"@@PS@@": os.path.join(THEMES, "plasma", "desktoptheme", p["lower"]),
               "@@AU@@": os.path.join(THEMES, "aurorae", p["slug"]),
               "@@IC@@": "file://" + os.path.join(THEMES, "icons", p["slug"], "scalable"),
               "@@WALL@@": "file://" + os.path.join(THEMES, "wallpapers", p["slug"], "contents", "images", "1920x1080.jpg"),
               "@@TEXT@@": p["text"], "@@DIM@@": p["text_dim"], "@@P@@": p["primary"], "@@S@@": p["secondary"],
               "@@T@@": p["tertiary"], "@@BG@@": p["bg"], "@@NAME@@": p["name"], "@@TAG@@": p["tagline"],
               "@@FRAME@@": pc["frame"], "@@USER@@": pc["user"], "@@CONN@@": pc["conn"], "@@HOST@@": pc["host"],
               "@@DIR@@": pc["dir"], "@@BRANCH@@": pc["branch"], "@@DIRTY@@": pc["dirty"], "@@TIME@@": pc["time"],
               "@@CHAR@@": pc["char"], "@@KOP@@": str(p.get("konsole_opacity", 0.8))}
        for k, v in rep.items():
            q = q.replace(k, v)
        with open(os.path.join(d, "Desktop.qml"), "w") as fh:
            fh.write(q.replace("    id: target\n", "    id: deskRoot\n", 1))
        with open(os.path.join(d, "Main.qml"), "w") as fh:
            fh.write(grab_wrapper("Desktop { id: target }", 1920, 1080, out_png, delay=3500))
        with open(os.path.join(d, "metadata.desktop"), "w") as fh:
            fh.write(META)
        open(os.path.join(d, "theme.conf"), "w").close()
        run_greeter(d, out_png)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=list(PALETTES))
    a = ap.parse_args()
    os.makedirs(SHOTS, exist_ok=True)
    for key in ([a.only] if a.only else list(PALETTES)):
        print("==>", key)
        sddm_shot(key, 1920, 1080, os.path.join(SHOTS, "sddm-%s.png" % key))
        sddm_shot(key, 1080, 1920, os.path.join(SHOTS, "sddm-%s-portrait.png" % key))
        splash_shot(key, 1920, 1080, os.path.join(SHOTS, "splash-%s.png" % key))
        desktop_shot(key, os.path.join(SHOTS, "desktop-%s.png" % key))
    print("screenshots in", SHOTS)


if __name__ == "__main__":
    main()
