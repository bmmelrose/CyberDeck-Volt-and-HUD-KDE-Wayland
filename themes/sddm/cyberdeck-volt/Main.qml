// CyberDeck SDDM greeter theme - pure QtQuick, works with the Qt6 greeter.
// Colours, background and corner style come from theme.conf.
import QtQuick 2.15

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: cVoid

    // ---------------------------------------------------------------- config
    function cfg(key, fallback) {
        var v = config[key]
        if (v === undefined || v === null || v === "")
            return fallback
        // QSettings turns unquoted comma separated values into lists
        if (typeof v === "object" && v.length !== undefined)
            return Array.prototype.join.call(v, ", ")
        return v
    }
    readonly property color cVoid: cfg("voidColor", "#05070a")
    readonly property color cBg: cfg("bgColor", "#0a0e14")
    readonly property color cPrimary: cfg("primaryColor", "#ff4f4a")
    readonly property color cSecondary: cfg("secondaryColor", "#3ce8f0")
    readonly property color cTertiary: cfg("tertiaryColor", "#f3e600")
    readonly property color cText: cfg("textColor", "#e6eff2")
    readonly property color cDim: cfg("dimColor", "#8fa4ae")
    readonly property color cNegative: cfg("negativeColor", "#ff2a55")
    readonly property string cuts: String(cfg("cuts", "tl br"))
    readonly property string accentCorner: cfg("accentCorner", "br")
    readonly property string tagline: cfg("tagline", "ACCESS TERMINAL")
    readonly property bool portrait: height > width
    readonly property real s: Math.max(0.75, Math.min(width, height) / 1080)

    FontLoader { id: displayFontLoader; source: cfg("displayFont", "") !== "" ? Qt.resolvedUrl(cfg("displayFont", "")) : "" }
    FontLoader { id: uiFontLoader; source: cfg("uiFont", "") !== "" ? Qt.resolvedUrl(cfg("uiFont", "")) : "" }
    readonly property string displayFamily: displayFontLoader.status === FontLoader.Ready ? displayFontLoader.font.family : cfg("displayFamily", "Noto Sans")
    readonly property string uiFamily: uiFontLoader.status === FontLoader.Ready ? uiFontLoader.font.family : cfg("uiFamily", "Noto Sans")
    readonly property string monoFamily: cfg("monoFamily", "Hack")

    // ---------------------------------------------------------------- state
    property int userIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    property string statusText: ""
    property bool busy: false

    Repeater {
        id: users
        model: userModel
        delegate: Item {
            visible: false
            property string uName: model.name ? model.name : ""
            property string uReal: model.realName ? model.realName : ""
            property string uIcon: model.icon ? model.icon : ""
        }
    }
    Repeater {
        id: sessions
        model: sessionModel
        delegate: Item {
            visible: false
            property string sName: model.name ? model.name : ""
        }
    }
    // every helper reads users.count / sessions.count so bindings that call
    // them are re-evaluated once the Repeaters have created their delegates
    function currentUser() {
        if (users.count === 0) return ""
        var it = users.itemAt(Math.min(userIndex, users.count - 1))
        return it ? it.uName : ""
    }
    function currentUserLabel() {
        if (users.count === 0) return ""
        var it = users.itemAt(Math.min(userIndex, users.count - 1))
        if (!it) return ""
        return (it.uReal !== "" ? it.uReal : it.uName)
    }
    function currentAvatar() {
        if (users.count === 0) return ""
        var it = users.itemAt(Math.min(userIndex, users.count - 1))
        return it ? it.uIcon : ""
    }
    function currentSession() {
        if (sessions.count === 0) return ""
        var it = sessions.itemAt(Math.min(sessionIndex, sessions.count - 1))
        return it ? it.sName : ""
    }

    function doLogin() {
        var u = users.count > 0 ? currentUser() : manualUser.text
        if (u === "" ) { statusText = "IDENTITY REQUIRED"; manualUser.forceActiveFocus(); return }
        busy = true
        statusText = "AUTHENTICATING..."
        sddm.login(u, password.text, sessionIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            busy = false
            statusText = "ACCESS DENIED // RETRY"
            password.text = ""
            password.forceActiveFocus()
            shake.restart()
        }
        function onLoginSucceeded() {
            statusText = "ACCESS GRANTED"
        }
    }

    // ---------------------------------------------------------------- background
    Image {
        id: bg
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
        cache: true
        source: root.portrait && cfg("backgroundPortrait", "") !== "" ? cfg("backgroundPortrait", "") : cfg("background", "")
        smooth: true
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: root.portrait ? Gradient.Vertical : Gradient.Horizontal
            GradientStop { position: 0.0; color: Qt.rgba(root.cVoid.r, root.cVoid.g, root.cVoid.b, 0.88) }
            GradientStop { position: 0.55; color: Qt.rgba(root.cVoid.r, root.cVoid.g, root.cVoid.b, 0.45) }
            GradientStop { position: 1.0; color: Qt.rgba(root.cVoid.r, root.cVoid.g, root.cVoid.b, 0.15) }
        }
    }
    Image {
        anchors.fill: parent
        source: "scanlines.png"
        fillMode: Image.Tile
        opacity: 0.35
    }
    // moving scan beam
    Rectangle {
        id: beam
        width: parent.width
        height: 2
        color: root.cSecondary
        opacity: 0.12
        NumberAnimation on y { from: -10; to: root.height + 10; duration: 7000; loops: Animation.Infinite }
    }

    // ---------------------------------------------------------------- clock
    Column {
        id: clock
        spacing: 2 * root.s
        anchors.top: parent.top
        anchors.topMargin: 60 * root.s
        anchors.right: root.portrait ? undefined : parent.right
        anchors.rightMargin: 80 * root.s
        anchors.horizontalCenter: root.portrait ? parent.horizontalCenter : undefined
        property date now: new Date()
        Timer { interval: 1000; running: true; repeat: true; onTriggered: clock.now = new Date() }
        Row {
            anchors.right: root.portrait ? undefined : parent.right
            anchors.horizontalCenter: root.portrait ? parent.horizontalCenter : undefined
            spacing: 8 * root.s
            Text {
                text: Qt.formatTime(clock.now, "HH:mm")
                color: root.cText
                font.family: root.displayFamily
                font.pixelSize: 118 * root.s
                font.weight: Font.Light
                font.letterSpacing: 4
            }
            Text {
                anchors.baseline: parent.children[0].baseline
                text: Qt.formatTime(clock.now, "ss")
                color: root.cPrimary
                font.family: root.monoFamily
                font.pixelSize: 34 * root.s
            }
        }
        Text {
            anchors.right: root.portrait ? undefined : parent.right
            anchors.horizontalCenter: root.portrait ? parent.horizontalCenter : undefined
            text: Qt.formatDate(clock.now, "dddd // dd.MM.yyyy").toUpperCase()
            color: root.cDim
            font.family: root.monoFamily
            font.pixelSize: 18 * root.s
            font.letterSpacing: 3
        }
        Rectangle {
            anchors.right: root.portrait ? undefined : parent.right
            anchors.horizontalCenter: root.portrait ? parent.horizontalCenter : undefined
            width: 260 * root.s; height: 3 * root.s
            color: root.cPrimary
        }
        Text {
            anchors.right: root.portrait ? undefined : parent.right
            anchors.horizontalCenter: root.portrait ? parent.horizontalCenter : undefined
            text: root.tagline
            color: root.cSecondary
            font.family: root.monoFamily
            font.pixelSize: 14 * root.s
            font.letterSpacing: 4
        }
    }

    // ---------------------------------------------------------------- login panel
    Item {
        id: panel
        width: Math.min(root.width * (root.portrait ? 0.86 : 0.36), 640 * root.s)
        height: content.implicitHeight + 64 * root.s
        x: root.portrait ? (root.width - width) / 2 : 110 * root.s
        y: root.portrait ? root.height * 0.42 : (root.height - height) / 2
        property real shakeX: 0
        transform: Translate { x: panel.shakeX }
        SequentialAnimation {
            id: shake
            NumberAnimation { target: panel; property: "shakeX"; to: -14; duration: 40 }
            NumberAnimation { target: panel; property: "shakeX"; to: 12; duration: 60 }
            NumberAnimation { target: panel; property: "shakeX"; to: -8; duration: 60 }
            NumberAnimation { target: panel; property: "shakeX"; to: 0; duration: 50 }
        }

        ChamferFrame {
            anchors.fill: parent
            cut: 22 * root.s
            cuts: root.cuts
            accentCorner: root.accentCorner
            fillColor: root.cBg
            fillOpacity: 0.86
            borderColor: root.cPrimary
            accentColor: root.cSecondary
            borderWidth: 2
        }

        Column {
            id: content
            x: 34 * root.s
            y: 30 * root.s
            width: panel.width - 68 * root.s
            spacing: 16 * root.s

            Item {
                width: parent.width
                height: hdr.implicitHeight
                Text {
                    id: hdr
                    text: "// ACCESS TERMINAL"
                    color: root.cPrimary
                    font.family: root.monoFamily
                    font.pixelSize: 15 * root.s
                    font.letterSpacing: 3
                    font.bold: true
                }
                Text {
                    anchors.right: parent.right
                    text: (sddm.hostName ? sddm.hostName : "LOCALHOST").toUpperCase()
                    color: root.cDim
                    font.family: root.monoFamily
                    font.pixelSize: 13 * root.s
                    font.letterSpacing: 2
                }
            }
            Rectangle { width: parent.width; height: 1; color: root.cPrimary; opacity: 0.4 }

            // avatar + user selector
            Row {
                width: parent.width
                spacing: 18 * root.s
                visible: users.count > 0
                Item {
                    id: avatarBox
                    width: 84 * root.s; height: 84 * root.s
                    ChamferFrame {
                        anchors.fill: parent
                        cut: 14 * root.s
                        cuts: root.cuts
                        accentCorner: root.accentCorner
                        fillColor: root.cVoid
                        fillOpacity: 0.9
                        borderColor: root.cSecondary
                        accentColor: root.cPrimary
                        showTick: false
                    }
                    Image {
                        id: avatar
                        anchors.fill: parent
                        anchors.margins: 8 * root.s
                        source: root.currentAvatar() !== "" ? root.currentAvatar() : ""
                        fillMode: Image.PreserveAspectCrop
                        visible: status === Image.Ready
                        smooth: true
                    }
                    Text {
                        anchors.centerIn: parent
                        visible: !avatar.visible
                        text: root.currentUser().length ? root.currentUser().charAt(0).toUpperCase() : "?"
                        color: root.cSecondary
                        font.family: root.displayFamily
                        font.pixelSize: 40 * root.s
                        font.bold: true
                    }
                }
                Column {
                    width: parent.width - avatarBox.width - parent.spacing
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 4 * root.s
                    Text {
                        text: "OPERATOR"
                        color: root.cDim
                        font.family: root.monoFamily
                        font.pixelSize: 12 * root.s
                        font.letterSpacing: 3
                    }
                    Selector {
                        id: userSel
                        width: parent.width
                        count: users.count
                        currentIndex: root.userIndex
                        onCurrentIndexChanged: { root.userIndex = currentIndex; password.text = "" }
                        value: root.currentUserLabel().toUpperCase()
                        accent: root.cPrimary
                        textColor: root.cText
                        dimColor: root.cDim
                        fontFamily: root.uiFamily
                        fontSize: 18 * root.s
                        bigValue: true
                    }
                }
            }

            // manual username (only when the user list is hidden)
            Item {
                width: parent.width
                height: 44 * root.s
                visible: users.count === 0
                ChamferFrame {
                    anchors.fill: parent; cut: 8 * root.s; cuts: root.cuts; showAccent: false; showTick: false
                    fillColor: root.cVoid; fillOpacity: 0.75
                    borderColor: manualUser.activeFocus ? root.cPrimary : Qt.darker(root.cDim, 1.6)
                }
                TextInput {
                    id: manualUser
                    anchors.fill: parent
                    anchors.leftMargin: 14 * root.s
                    anchors.rightMargin: 14 * root.s
                    verticalAlignment: TextInput.AlignVCenter
                    color: root.cText
                    font.family: root.monoFamily
                    font.pixelSize: 17 * root.s
                    selectByMouse: true
                    KeyNavigation.tab: password
                    Keys.onReturnPressed: password.forceActiveFocus()
                    Keys.onEnterPressed: password.forceActiveFocus()
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: parent.text.length === 0
                        text: "USERNAME"
                        color: root.cDim
                        font: parent.font
                        opacity: 0.6
                    }
                }
            }

            // password
            Item {
                width: parent.width
                height: 50 * root.s
                ChamferFrame {
                    anchors.fill: parent
                    cut: 10 * root.s
                    cuts: root.cuts
                    accentCorner: root.accentCorner
                    showTick: false
                    showAccent: password.activeFocus
                    fillColor: root.cVoid
                    fillOpacity: 0.8
                    accentColor: root.cSecondary
                    borderColor: password.activeFocus ? root.cPrimary : Qt.darker(root.cDim, 1.6)
                    borderWidth: password.activeFocus ? 2 : 1.2
                }
                Text {
                    id: pwLabel
                    anchors.left: parent.left
                    anchors.leftMargin: 16 * root.s
                    anchors.verticalCenter: parent.verticalCenter
                    text: "KEY"
                    color: root.cPrimary
                    font.family: root.monoFamily
                    font.pixelSize: 13 * root.s
                    font.letterSpacing: 2
                }
                TextInput {
                    id: password
                    anchors.left: pwLabel.right
                    anchors.right: parent.right
                    anchors.leftMargin: 14 * root.s
                    anchors.rightMargin: 16 * root.s
                    anchors.verticalCenter: parent.verticalCenter
                    echoMode: TextInput.Password
                    passwordCharacter: "■"
                    color: root.cText
                    selectionColor: root.cPrimary
                    font.family: root.monoFamily
                    font.pixelSize: 18 * root.s
                    font.letterSpacing: 3
                    focus: true
                    clip: true
                    enabled: !root.busy
                    cursorDelegate: Rectangle {
                        width: 9 * root.s
                        height: password.font.pixelSize + 4
                        color: root.cPrimary
                        SequentialAnimation on opacity { loops: Animation.Infinite; running: password.activeFocus
                            NumberAnimation { to: 0; duration: 450 } NumberAnimation { to: 1; duration: 450 } }
                    }
                    Keys.onReturnPressed: root.doLogin()
                    Keys.onEnterPressed: root.doLogin()
                    Keys.onEscapePressed: text = ""
                    KeyNavigation.tab: loginBtn
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 16 * root.s
                        visible: password.text.length === 0
                        text: "ENTER PASSPHRASE"
                        color: root.cDim
                        opacity: 0.6
                        font.family: root.monoFamily
                        font.pixelSize: 15 * root.s
                        font.letterSpacing: 2
                    }
                }
            }

            Item {
                width: parent.width
                height: Math.max(capsText.implicitHeight, status.implicitHeight)
                Text {
                    id: status
                    anchors.left: parent.left
                    text: root.statusText
                    color: root.statusText.indexOf("DENIED") >= 0 ? root.cNegative : root.cSecondary
                    font.family: root.monoFamily
                    font.pixelSize: 13 * root.s
                    font.letterSpacing: 2
                }
                Text {
                    id: capsText
                    anchors.right: parent.right
                    visible: keyboard.capsLock
                    text: "▲ CAPS LOCK"
                    color: root.cTertiary
                    font.family: root.monoFamily
                    font.pixelSize: 13 * root.s
                    font.letterSpacing: 2
                }
            }

            CyberButton {
                id: loginBtn
                width: parent.width
                height: 48 * root.s
                text: root.busy ? "LINKING..." : "JACK IN"
                glyph: "▸"
                primary: true
                accent: root.cPrimary
                fillColor: root.cBg
                textColor: root.cText
                fontFamily: root.monoFamily
                fontSize: 17 * root.s
                cuts: root.cuts
                enabled: !root.busy
                onClicked: root.doLogin()
                KeyNavigation.tab: sessionSel
            }

            Rectangle { width: parent.width; height: 1; color: root.cDim; opacity: 0.25 }

            Selector {
                id: sessionSel
                width: parent.width
                label: "SESSION"
                count: sessions.count
                currentIndex: root.sessionIndex
                onCurrentIndexChanged: root.sessionIndex = currentIndex
                value: root.currentSession()
                accent: root.cPrimary
                textColor: root.cText
                dimColor: root.cDim
                fontFamily: root.monoFamily
                fontSize: 14 * root.s
                KeyNavigation.tab: layoutSel.visible ? layoutSel : password
            }
            Selector {
                id: layoutSel
                width: parent.width
                visible: keyboard.layouts.length > 1
                label: "KEYMAP"
                count: keyboard.layouts.length
                currentIndex: keyboard.currentLayout
                onCurrentIndexChanged: if (keyboard.currentLayout !== currentIndex) keyboard.currentLayout = currentIndex
                value: count > 0 && keyboard.layouts[currentIndex] ? keyboard.layouts[currentIndex].longName : ""
                accent: root.cPrimary
                textColor: root.cText
                dimColor: root.cDim
                fontFamily: root.monoFamily
                fontSize: 14 * root.s
                KeyNavigation.tab: password
            }
        }
    }

    // ---------------------------------------------------------------- power
    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 60 * root.s
        anchors.bottomMargin: 50 * root.s
        spacing: 12 * root.s
        CyberButton {
            text: "SUSPEND"; glyph: "◐"; visible: sddm.canSuspend
            accent: root.cSecondary; fillColor: root.cBg; textColor: root.cText
            fontFamily: root.monoFamily; fontSize: 13 * root.s; cuts: root.cuts
            onClicked: sddm.suspend()
        }
        CyberButton {
            text: "HIBERNATE"; glyph: "◒"; visible: sddm.canHibernate
            accent: root.cSecondary; fillColor: root.cBg; textColor: root.cText
            fontFamily: root.monoFamily; fontSize: 13 * root.s; cuts: root.cuts
            onClicked: sddm.hibernate()
        }
        CyberButton {
            text: "REBOOT"; glyph: "↻"; visible: sddm.canReboot
            accent: root.cTertiary; fillColor: root.cBg; textColor: root.cText
            fontFamily: root.monoFamily; fontSize: 13 * root.s; cuts: root.cuts
            onClicked: sddm.reboot()
        }
        CyberButton {
            text: "SHUTDOWN"; glyph: "⏻"; visible: sddm.canPowerOff
            accent: root.cPrimary; fillColor: root.cBg; textColor: root.cText
            fontFamily: root.monoFamily; fontSize: 13 * root.s; cuts: root.cuts
            onClicked: sddm.powerOff()
        }
    }

    // ---------------------------------------------------------------- footer
    Column {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.leftMargin: 60 * root.s
        anchors.bottomMargin: 50 * root.s
        spacing: 4
        Text {
            text: "NODE  " + (sddm.hostName ? sddm.hostName : "").toUpperCase() + "  //  LINK STABLE"
            color: root.cDim
            font.family: root.monoFamily
            font.pixelSize: 12 * root.s
            font.letterSpacing: 2
        }
        Row {
            spacing: 4
            Repeater {
                model: 24
                Rectangle {
                    width: 6 * root.s; height: 10 * root.s
                    color: index % 7 === 0 ? root.cSecondary : root.cPrimary
                    opacity: 0.25 + 0.75 * Math.abs(Math.sin(index * 0.7))
                }
            }
        }
    }

    Component.onCompleted: {
        if (users.count === 0) manualUser.forceActiveFocus()
        else password.forceActiveFocus()
    }
}
