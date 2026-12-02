// CyberDeck - "< value >" cycling selector (users, sessions, keyboard layouts)
import QtQuick 2.15

Item {
    id: sel
    property string label: ""
    property string value: ""
    property int count: 0
    property int currentIndex: 0
    property color accent: "#ff4f4a"
    property color textColor: "#e6eff2"
    property color dimColor: "#8fa4ae"
    property string fontFamily: "Hack"
    property int fontSize: 14
    property bool bigValue: false

    implicitHeight: Math.max(30, valueText.implicitHeight + 8)
    activeFocusOnTab: count > 1

    function step(d) {
        if (count < 1) return
        currentIndex = (currentIndex + d + count) % count
    }
    Keys.onLeftPressed: step(-1)
    Keys.onRightPressed: step(1)

    Text {
        id: labelText
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        visible: sel.label !== ""
        text: sel.label
        color: sel.dimColor
        font.family: sel.fontFamily
        font.pixelSize: Math.round(sel.fontSize * 0.8)
        font.letterSpacing: 2
        width: visible ? Math.max(implicitWidth + 12, 96) : 0
    }
    Text {
        id: prev
        anchors.left: labelText.right
        anchors.verticalCenter: parent.verticalCenter
        text: "◂"
        color: prevMouse.containsMouse ? sel.accent : sel.dimColor
        visible: sel.count > 1
        font.pixelSize: sel.fontSize + 4
        MouseArea { id: prevMouse; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; onClicked: sel.step(-1) }
    }
    Text {
        id: valueText
        anchors.left: prev.right
        anchors.right: next.left
        anchors.leftMargin: 10
        anchors.rightMargin: 10
        anchors.verticalCenter: parent.verticalCenter
        horizontalAlignment: Text.AlignHCenter
        elide: Text.ElideRight
        text: sel.value
        color: sel.activeFocus ? sel.accent : sel.textColor
        font.family: sel.fontFamily
        font.pixelSize: sel.bigValue ? Math.round(sel.fontSize * 1.5) : sel.fontSize
        font.bold: sel.bigValue
        font.letterSpacing: sel.bigValue ? 3 : 1
    }
    Text {
        id: next
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        text: "▸"
        color: nextMouse.containsMouse ? sel.accent : sel.dimColor
        visible: sel.count > 1
        font.pixelSize: sel.fontSize + 4
        MouseArea { id: nextMouse; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; onClicked: sel.step(1) }
    }
}
