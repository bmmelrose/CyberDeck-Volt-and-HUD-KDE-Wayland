// CyberDeck - angular text button
import QtQuick 2.15

Item {
    id: btn
    property string text: ""
    property string glyph: ""
    property color accent: "#ff4f4a"
    property color textColor: "#e6eff2"
    property color fillColor: "#0a0e14"
    property string fontFamily: "Hack"
    property int fontSize: 13
    property bool primary: false
    property string cuts: "tl br"
    property bool hovered: mouse.containsMouse
    property bool pressedDown: mouse.pressed
    signal clicked()

    implicitWidth: label.implicitWidth + 36
    implicitHeight: Math.max(34, label.implicitHeight + 16)
    opacity: enabled ? 1.0 : 0.35
    activeFocusOnTab: true

    ChamferFrame {
        anchors.fill: parent
        cut: 7
        cuts: btn.cuts
        showAccent: false
        showTick: false
        fillColor: (btn.primary || btn.pressedDown) ? btn.accent : btn.fillColor
        fillOpacity: btn.pressedDown ? 1.0 : (btn.primary ? (btn.hovered ? 1.0 : 0.88) : (btn.hovered ? 0.95 : 0.6))
        borderColor: btn.activeFocus ? btn.textColor : btn.accent
        borderWidth: btn.hovered || btn.activeFocus ? 2 : 1.2
    }
    Text {
        id: label
        anchors.centerIn: parent
        text: (btn.glyph ? btn.glyph + "  " : "") + btn.text
        color: (btn.primary || btn.pressedDown) ? btn.fillColor : (btn.hovered ? btn.accent : btn.textColor)
        font.family: btn.fontFamily
        font.pixelSize: btn.fontSize
        font.bold: btn.primary
        font.letterSpacing: 1.5
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: btn.clicked()
    }
    Keys.onReturnPressed: btn.clicked()
    Keys.onEnterPressed: btn.clicked()
    Keys.onSpacePressed: btn.clicked()
}
