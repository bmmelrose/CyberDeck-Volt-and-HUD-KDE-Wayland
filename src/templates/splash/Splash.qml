// CyberDeck boot splash (KSplash QML) - pure QtQuick, no Plasma imports.
import QtQuick 2.15

Rectangle {
    id: root
    color: "@@VOID@@"

    property int stage: 0
    readonly property color cPrimary: "@@PRIMARY@@"
    readonly property color cSecondary: "@@SECONDARY@@"
    readonly property color cTertiary: "@@TERTIARY@@"
    readonly property color cText: "@@TEXT@@"
    readonly property color cDim: "@@DIM@@"
    readonly property color cBg: "@@BG@@"
    readonly property bool portrait: height > width
    readonly property real s: Math.max(0.6, Math.min(width, height) / 1080)
    readonly property real progress: Math.min(Math.max(stage, 0), 6) / 6.0
    readonly property var bootLines: [
        "[ OK ] POWER RAIL STABLE",
        "[ OK ] KERNEL LINK ESTABLISHED",
        "[ OK ] COMPOSITOR ONLINE",
        "[ OK ] SESSION DAEMONS SPAWNED",
        "[ OK ] SHELL INTERFACE LOADED",
        "[ OK ] DECK READY // WELCOME BACK"
    ]

    onStageChanged: {
        if (stage === 1)
            intro.start()
    }

    Image {
        anchors.fill: parent
        source: root.portrait ? "images/background-portrait.jpg" : "images/background.jpg"
        fillMode: Image.PreserveAspectCrop
        opacity: 0.35
        asynchronous: true
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: Qt.rgba(0, 0, 0, 0.55) }
            GradientStop { position: 0.5; color: Qt.rgba(0, 0, 0, 0.25) }
            GradientStop { position: 1.0; color: Qt.rgba(0, 0, 0, 0.7) }
        }
    }
    Image {
        anchors.fill: parent
        source: "images/scanlines.png"
        fillMode: Image.Tile
        opacity: 0.4
    }

    Item {
        id: content
        anchors.fill: parent
        opacity: 0

        // ---- logo with glitch echo
        Item {
            id: logoBox
            width: Math.min(root.width * 0.62, 760 * root.s)
            height: width * 0.28
            anchors.horizontalCenter: parent.horizontalCenter
            y: root.height * (root.portrait ? 0.30 : 0.26)
            Image {
                id: echoA
                anchors.fill: parent
                source: "images/logo-echo-a.svg"
                fillMode: Image.PreserveAspectFit
                sourceSize.width: width
                sourceSize.height: height
                opacity: 0.0
            }
            Image {
                id: echoB
                anchors.fill: parent
                source: "images/logo-echo-b.svg"
                fillMode: Image.PreserveAspectFit
                sourceSize.width: width
                sourceSize.height: height
                opacity: 0.0
            }
            Image {
                id: logo
                anchors.fill: parent
                source: "images/logo.svg"
                fillMode: Image.PreserveAspectFit
                sourceSize.width: width
                sourceSize.height: height
            }
            SequentialAnimation {
                running: content.opacity > 0
                loops: Animation.Infinite
                PauseAnimation { duration: 1400 }
                ParallelAnimation {
                    NumberAnimation { target: echoA; property: "opacity"; to: 0.9; duration: 40 }
                    NumberAnimation { target: echoB; property: "opacity"; to: 0.9; duration: 40 }
                    NumberAnimation { target: echoA; property: "x"; to: -10 * root.s; duration: 40 }
                    NumberAnimation { target: echoB; property: "x"; to: 9 * root.s; duration: 40 }
                    NumberAnimation { target: logo; property: "x"; to: 3 * root.s; duration: 40 }
                }
                PauseAnimation { duration: 90 }
                ParallelAnimation {
                    NumberAnimation { target: echoA; property: "x"; to: 6 * root.s; duration: 40 }
                    NumberAnimation { target: echoB; property: "x"; to: -5 * root.s; duration: 40 }
                    NumberAnimation { target: logo; property: "x"; to: -2 * root.s; duration: 40 }
                }
                PauseAnimation { duration: 60 }
                ParallelAnimation {
                    NumberAnimation { target: echoA; property: "opacity"; to: 0; duration: 80 }
                    NumberAnimation { target: echoB; property: "opacity"; to: 0; duration: 80 }
                    NumberAnimation { target: echoA; property: "x"; to: 0; duration: 80 }
                    NumberAnimation { target: echoB; property: "x"; to: 0; duration: 80 }
                    NumberAnimation { target: logo; property: "x"; to: 0; duration: 80 }
                }
            }
        }

        Text {
            id: tag
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: logoBox.bottom
            anchors.topMargin: 18 * root.s
            text: "@@TAGLINE@@"
            color: root.cSecondary
            font.family: "Hack"
            font.pixelSize: 16 * root.s
            font.letterSpacing: 5
        }

        // ---- progress bar
        Item {
            id: bar
            width: Math.min(root.width * 0.6, 620 * root.s)
            height: 12 * root.s
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: tag.bottom
            anchors.topMargin: 56 * root.s
            Rectangle { anchors.fill: parent; color: root.cBg; opacity: 0.85; border.color: root.cPrimary; border.width: 1 }
            Rectangle {
                id: fill
                x: 2; y: 2
                height: parent.height - 4
                width: Math.max(0, (parent.width - 4) * root.progress)
                color: root.cPrimary
                Behavior on width { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
            }
            Repeater {
                model: 24
                Rectangle {
                    x: 2 + index * (bar.width - 4) / 24
                    y: 2
                    width: 2
                    height: bar.height - 4
                    color: root.color
                    opacity: 0.55
                }
            }
            Rectangle {
                width: 3 * root.s; height: parent.height + 10 * root.s
                y: -5 * root.s
                x: fill.width
                color: root.cSecondary
            }
        }
        Text {
            anchors.left: bar.left
            anchors.top: bar.bottom
            anchors.topMargin: 10 * root.s
            text: "LOADING"
            color: root.cDim
            font.family: "Hack"
            font.pixelSize: 13 * root.s
            font.letterSpacing: 3
        }
        Text {
            anchors.right: bar.right
            anchors.top: bar.bottom
            anchors.topMargin: 10 * root.s
            text: Math.round(root.progress * 100) + "%"
            color: root.cPrimary
            font.family: "Hack"
            font.pixelSize: 13 * root.s
            font.bold: true
        }

        // ---- boot log
        Column {
            anchors.left: bar.left
            anchors.top: bar.bottom
            anchors.topMargin: 46 * root.s
            spacing: 6 * root.s
            Repeater {
                model: root.bootLines
                Text {
                    text: modelData
                    visible: index < Math.max(1, root.stage)
                    color: index === Math.max(1, root.stage) - 1 ? root.cText : root.cDim
                    font.family: "Hack"
                    font.pixelSize: 13 * root.s
                    font.letterSpacing: 1
                    Text {
                        anchors.left: parent.left
                        text: "[ OK ]"
                        color: root.cTertiary
                        font: parent.font
                    }
                }
            }
        }
    }

    // corner brackets
    Repeater {
        model: 4
        Item {
            property bool r: index % 2 === 1
            property bool b: index > 1
            x: r ? root.width - width - 40 * root.s : 40 * root.s
            y: b ? root.height - height - 40 * root.s : 40 * root.s
            width: 120 * root.s
            height: 120 * root.s
            opacity: content.opacity
            Rectangle { x: parent.r ? parent.width - width : 0; y: parent.b ? parent.height - height : 0; width: parent.width; height: 3 * root.s; color: root.cPrimary }
            Rectangle { x: parent.r ? parent.width - width : 0; y: parent.b ? parent.height - height : 0; width: 3 * root.s; height: parent.height; color: root.cPrimary }
        }
    }

    OpacityAnimator {
        id: intro
        target: content
        from: 0
        to: 1
        duration: 600
        easing.type: Easing.InOutQuad
    }
    // make sure content shows even if stage 1 was emitted before we were ready
    Timer {
        interval: 400
        running: true
        onTriggered: if (content.opacity === 0 && !intro.running) intro.start()
    }
}
