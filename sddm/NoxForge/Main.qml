// GENERATED from qml/shared/sddm/Main.qml — do not edit directly
// SPDX-License-Identifier: MIT
// qmllint disable unqualified
pragma ComponentBehavior: Bound
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls as QQC2
import org.kde.kirigami.platform as Platform
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator

Rectangle {
    id: root
    width: 1600
    height: 900
    color: tokens.background
    focus: true

    Tokens { id: tokens }
    property string statusMessage: ""
    property bool statusDanger: false
    property int sessionIndex: (typeof sessionModel !== "undefined" && sessionModel && sessionModel.lastIndex >= 0) ? sessionModel.lastIndex : 0
    property bool sessionMenuOpen: false
    property bool freezeClock: false
    property date currentDateTime: new Date()
    property bool authenticating: false
    readonly property bool allowEmptyPassword: (typeof config !== "undefined" && config && (config.allowEmptyPassword === "true" || config.allowEmptyPassword === true))
    property bool reducedMotion: motion.reducedMotion
    property bool edgeFlash: false
    property real testProgress: -1
    property bool entryReady: false
    property real entryProgress: testProgress >= 0 ? testProgress : entryReady ? 1 : 0
    property real shakeOffset: 0
    onSessionIndexChanged: root.syncFaceAuthenticationSelection()

    function syncFaceAuthenticationSelection() {
        if (!faceAuthenticationControl.item) {
            return
        }
        faceAuthenticationControl.item.selectedUser = usernameField.editor.text.trim()
        faceAuthenticationControl.item.sessionIndex = root.sessionIndex
    }

    readonly property bool hasSddm: typeof sddm !== "undefined" && sddm !== null
    readonly property bool showClockEnabled: (typeof config === "undefined" || !config || (config.showClock !== "false" && config.showClock !== false))
    readonly property string activeSessionName: {
        if (typeof sessionModel !== "undefined" && sessionModel && root.sessionIndex >= 0) {
            if (typeof sessionModel.index === "function" && typeof sessionModel.data === "function") {
                const idx = sessionModel.index(root.sessionIndex, 0)
                const named = sessionModel.data(idx, Qt.DisplayRole)
                if (named !== undefined && named !== null && String(named).trim().length > 0) {
                    return String(named).trim()
                }
            }
        }
        return qsTr("Session %1").arg(root.sessionIndex + 1)
    }

    function clearFaceAuthenticationSelection() {
        if (!faceAuthenticationControl.item || !root.hasSddm) {
            return
        }
        if (typeof sddm.suppressFaceAuthenticationActivity === "function") {
            sddm.suppressFaceAuthenticationActivity()
        }
        if (sddm.faceAuthenticationActive && typeof sddm.cancelFaceAuthentication === "function") {
            sddm.cancelFaceAuthentication()
        }
        faceAuthenticationControl.item.selectedUser = ""
    }

    function cancelFaceAuthentication() {
        if (faceAuthenticationControl.item && root.hasSddm && sddm.faceAuthenticationActive
                && typeof sddm.cancelFaceAuthentication === "function") {
            sddm.cancelFaceAuthentication()
        }
    }

    Timer {
        id: edgeFlashTimer
        interval: 220
        repeat: false
        onTriggered: root.edgeFlash = false
    }

    SequentialAnimation {
        id: errorShakeAnim
        running: false
        loops: 1
        alwaysRunToEnd: true
        NumberAnimation { target: root; property: "shakeOffset"; to: -8; duration: 40; easing.type: Easing.OutQuad }
        NumberAnimation { target: root; property: "shakeOffset"; to: 8; duration: 40; easing.type: Easing.InOutQuad }
        NumberAnimation { target: root; property: "shakeOffset"; to: -4; duration: 40; easing.type: Easing.InOutQuad }
        NumberAnimation { target: root; property: "shakeOffset"; to: 4; duration: 40; easing.type: Easing.InOutQuad }
        NumberAnimation { target: root; property: "shakeOffset"; to: 0; duration: 60; easing.type: Easing.InOutQuad }
    }

    onStatusDangerChanged: {
        if (statusDanger) {
            if (root.reducedMotion) {
                root.edgeFlash = true
                edgeFlashTimer.restart()
            } else {
                errorShakeAnim.restart()
            }
        } else {
            root.edgeFlash = false
            edgeFlashTimer.stop()
        }
    }

    KeyboardIndicator.KeyState {
        id: capsLockState
        key: Qt.Key_CapsLock
    }

    QtObject {
        id: motion
        readonly property bool sddmReduced: (typeof config !== "undefined" && config && (config.reducedMotion === "true" || config.reducedMotion === true))
        readonly property real durationScale: (sddmReduced || Platform.Units.shortDuration <= 0 || Platform.Units.longDuration <= 0)
            ? 0
            : Platform.Units.shortDuration / 150.0
        readonly property bool reducedMotion: durationScale <= 0
        function duration(baseDuration) {
            return reducedMotion ? 0 : Math.max(1, Math.round(baseDuration * durationScale))
        }
    }

    LayoutMirroring.enabled: Qt.locale().textDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    function requestLogin() {
        cancelFaceAuthentication()
        const userEmpty = usernameField.editor.text.trim().length === 0
        const passEmpty = passwordField.editor.text.length === 0
        if (userEmpty || (!root.allowEmptyPassword && passEmpty)) {
            statusMessage = (userEmpty && passEmpty) ? qsTr("Enter both username and password") : (userEmpty ? qsTr("Enter username") : qsTr("Enter password"))
            statusDanger = true
            return
        }
        statusMessage = qsTr("Authenticating…")
        statusDanger = false
        authenticating = true
        if (root.hasSddm && typeof sddm.login === "function") {
            sddm.login(usernameField.editor.text.trim(), passwordField.editor.text, sessionIndex)
        }
    }

    function focusFirstAction() {
        usernameField.editor.forceActiveFocus()
    }

    component ForgeButton: Rectangle {
        id: button
        property string label: ""
        property bool primary: false
        property bool danger: false
        property bool interactive: true
        property bool busy: false
        signal clicked()
        activeFocusOnTab: interactive
        implicitHeight: tokens.largeControlHeight
        implicitWidth: Math.max(112, Math.ceil(buttonLabelText.implicitWidth) + tokens.standardSpacing * 3)
        radius: tokens.radius
        color: busy
            ? tokens.surfaceRaised
            : !interactive
            ? tokens.surface
            : primary
            ? (mouse.pressed ? tokens.accentPressed : tokens.accent)
            : (mouse.containsMouse || activeFocus ? tokens.surfaceHover : tokens.surfaceRaised)
        border.color: activeFocus ? tokens.accent : mouse.containsMouse ? tokens.borderStrong : tokens.border
        border.width: activeFocus ? tokens.focusWidth : tokens.borderWidth
        opacity: 1
        Accessible.role: Accessible.Button
        Accessible.name: label
        Accessible.description: danger ? qsTr("System power action") : ""

        Text {
            id: buttonLabelText
            objectName: "buttonLabel"
            anchors.centerIn: parent
            width: parent.width - tokens.standardSpacing * 2
            text: button.busy ? qsTr("Authenticating…") : button.label
            color: button.busy
                ? tokens.detailCyan
                : !button.interactive
                ? tokens.textDisabled
                : button.primary
                ? tokens.accentInk
                : button.danger && (mouse.containsMouse || button.activeFocus)
                ? tokens.negative
                : tokens.textPrimary
            font.weight: button.primary ? Font.DemiBold : Font.Normal
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }
        Loader {
            anchors.right: parent.right
            anchors.rightMargin: tokens.standardSpacing
            anchors.verticalCenter: parent.verticalCenter
            active: button.busy
            sourceComponent: QQC2.BusyIndicator {
                implicitWidth: 20
                implicitHeight: 20
                running: button.busy && !root.reducedMotion && root.testProgress < 0
                Accessible.ignored: true
            }
        }
        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            enabled: button.interactive
            cursorShape: button.interactive ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: button.clicked()
        }
        Shortcut { sequence: "Return"; enabled: button.activeFocus && button.interactive; onActivated: button.clicked() }
        Shortcut { sequence: "Enter"; enabled: button.activeFocus && button.interactive; onActivated: button.clicked() }
        Shortcut { sequence: "Space"; enabled: button.activeFocus && button.interactive; onActivated: button.clicked() }
    }

    component ForgeField: ColumnLayout {
        id: field
        required property string label
        property alias editor: editor
        property bool password: false
        property bool revealPassword: false
        spacing: tokens.compactSpacing
        Text { text: field.label; color: tokens.textSecondary; font.pixelSize: tokens.metadataSize; elide: Text.ElideRight; Layout.fillWidth: true }
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: tokens.largeControlHeight
            radius: tokens.radius
            color: tokens.background
            border.color: editor.activeFocus ? tokens.accent : tokens.border
            border.width: editor.activeFocus ? tokens.focusWidth : tokens.borderWidth
            Behavior on border.color {
                enabled: !root.reducedMotion
                ColorAnimation { duration: motion.duration(tokens.productiveDuration) }
            }
            Timer {
                id: revealTimer
                interval: 5000
                repeat: false
                onTriggered: field.revealPassword = false
            }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: tokens.standardSpacing
                anchors.rightMargin: tokens.compactSpacing
                spacing: tokens.compactSpacing
                TextInput {
                    id: editor
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    verticalAlignment: TextInput.AlignVCenter
                    color: tokens.textPrimary
                    selectionColor: tokens.accentPressed
                    selectedTextColor: tokens.accentInk
                    echoMode: (field.password && !field.revealPassword) ? TextInput.Password : TextInput.Normal
                    passwordCharacter: "•"
                    clip: true
                    activeFocusOnTab: true
                    Accessible.role: Accessible.EditableText
                    Accessible.name: field.label
                }
                Rectangle {
                    id: revealBtn
                    visible: field.password && editor.text.length > 0
                    Layout.alignment: Qt.AlignVCenter
                    implicitWidth: 26
                    implicitHeight: 26
                    radius: tokens.compactRadius
                    activeFocusOnTab: true
                    color: revealArea.containsMouse ? tokens.surfaceHover : "transparent"
                    border.color: revealBtn.activeFocus ? tokens.accent : "transparent"
                    border.width: revealBtn.activeFocus ? tokens.focusWidth : 0
                    Accessible.role: Accessible.Button
                    Accessible.name: field.revealPassword ? qsTr("Hide password") : qsTr("Show password")

                    function toggleReveal() {
                        field.revealPassword = !field.revealPassword
                        if (field.revealPassword) {
                            revealTimer.restart()
                        } else {
                            revealTimer.stop()
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        text: field.revealPassword ? "Aa" : "••"
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                        color: field.revealPassword ? tokens.accent : tokens.textSecondary
                    }

                    MouseArea {
                        id: revealArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: revealBtn.toggleReveal()
                    }
                    Keys.onReturnPressed: revealBtn.toggleReveal()
                    Keys.onEnterPressed: revealBtn.toggleReveal()
                    Keys.onSpacePressed: revealBtn.toggleReveal()
                }
            }
        }
    }

    Image { anchors.fill: parent; source: config.background; fillMode: Image.PreserveAspectCrop; asynchronous: true }
    Rectangle { anchors.fill: parent; color: tokens.background; opacity: tokens.scrimOpacity }

    Image {
        width: Platform.Units.gridUnit * 14
        height: Platform.Units.gridUnit * 4
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.margins: Platform.Units.gridUnit * 2.5
        source: "NoxForgeLockup.svg"
        fillMode: Image.PreserveAspectFit
    }

    ColumnLayout {
        visible: root.showClockEnabled
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Platform.Units.gridUnit * 2.5
        spacing: tokens.compactSpacing
        Text { id: clockText; Layout.alignment: Qt.AlignRight; text: Qt.formatTime(root.currentDateTime, "HH:mm"); color: tokens.textPrimary; font.pixelSize: tokens.displayClockSize; font.weight: Font.Light }
        Text { id: dateText; Layout.alignment: Qt.AlignRight; text: Qt.formatDate(root.currentDateTime, "dddd d MMMM yyyy"); color: tokens.textSecondary; font.pixelSize: tokens.metadataSize }
        Timer {
            interval: 1000; running: root.showClockEnabled; repeat: true; triggeredOnStart: true
            onTriggered: if (!root.freezeClock) root.currentDateTime = new Date()
        }
    }

    Rectangle {
        id: loginCard
        width: Math.min(root.width - 48, 440)
        height: form.implicitHeight + 64
        x: (root.width - width) / 2 + (root.reducedMotion ? 0 : root.shakeOffset)
        y: (root.height - height) / 2 + (root.reducedMotion ? 0 : tokens.standardSpacing * (1 - root.entryProgress))
        opacity: root.entryProgress
        radius: tokens.overlayRadius + 4
        color: tokens.surfaceOverlay
        border.color: (root.statusDanger && (root.reducedMotion || root.edgeFlash)) ? tokens.negative : tokens.edgeHighlight
        border.width: (root.statusDanger && (root.reducedMotion || root.edgeFlash)) ? tokens.focusWidth : tokens.borderWidth
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; anchors.top: parent.top; width: 48; height: 3; radius: 1.5; color: (root.statusDanger && (root.reducedMotion || root.edgeFlash)) ? tokens.negative : tokens.accent }

        ColumnLayout {
            id: form
            anchors.centerIn: parent
            width: parent.width - 64
            spacing: tokens.standardSpacing + tokens.compactSpacing

            Rectangle {
                Layout.alignment: Qt.AlignHCenter
                implicitWidth: 64
                implicitHeight: 64
                radius: 32
                color: tokens.surfaceRaised
                border.color: tokens.accent
                border.width: 1.5
                Layout.bottomMargin: 4

                Text {
                    anchors.centerIn: parent
                    text: usernameField.editor.text.length > 0 ? usernameField.editor.text.charAt(0).toUpperCase() : "NF"
                    color: tokens.accent
                    font.pixelSize: 22
                    font.weight: Font.DemiBold
                }
            }

            Text { text: qsTr("Sign in"); color: tokens.textPrimary; font.pixelSize: tokens.surfaceTitleSize; font.weight: Font.DemiBold; Layout.alignment: Qt.AlignHCenter }
            Text { text: qsTr("Forge Identity session"); color: tokens.textSecondary; font.pixelSize: tokens.metadataSize; Layout.bottomMargin: tokens.compactSpacing; Layout.alignment: Qt.AlignHCenter }

            ForgeField {
                id: usernameField
                label: qsTr("Username")
                Layout.fillWidth: true
                editor.text: (typeof userModel !== "undefined" && userModel && userModel.lastUser) ? userModel.lastUser : ""
                editor.focus: true
                editor.KeyNavigation.tab: passwordField.editor
                editor.KeyNavigation.backtab: powerOffButton
                editor.onTextChanged: {
                    if (root.statusDanger) {
                        root.statusDanger = false
                        root.statusMessage = ""
                    }
                    root.clearFaceAuthenticationSelection()
                    faceUserSync.restart()
                }
                editor.onActiveFocusChanged: {
                    if (!editor.activeFocus && faceUserSync.running) {
                        faceUserSync.stop()
                        root.syncFaceAuthenticationSelection()
                    }
                }
            }
            ForgeField {
                id: passwordField
                label: qsTr("Password")
                password: true
                Layout.fillWidth: true
                editor.KeyNavigation.tab: sessionButton
                editor.KeyNavigation.backtab: usernameField.editor
                editor.onAccepted: root.requestLogin()
                editor.onTextChanged: {
                    if (root.statusDanger && editor.text.length > 0) {
                        root.statusDanger = false
                        root.statusMessage = ""
                    }
                    if (editor.text.length > 0) {
                        root.cancelFaceAuthentication()
                    }
                }
            }

            Loader {
                id: faceAuthenticationControl
                property var loadedControl: item
                Layout.fillWidth: true
                Layout.preferredHeight: loadedControl ? loadedControl.height : 0
                active: root.hasSddm && typeof sddm.registerFaceAuthenticationUi === "function"
                source: active ? "qrc:/theme/FaceAuthenticationControl.qml" : ""
                onLoaded: root.syncFaceAuthenticationSelection()
            }

            Timer {
                id: faceUserSync
                interval: 250
                repeat: false
                onTriggered: root.syncFaceAuthenticationSelection()
            }

            ForgeButton {
                id: sessionButton
                label: qsTr("Session") + " · " + root.activeSessionName
                Layout.fillWidth: true
                KeyNavigation.tab: root.sessionMenuOpen && sessionChoices.count > 0
                    ? sessionChoices.itemAt(0)
                    : loginButton
                KeyNavigation.backtab: passwordField.editor
                onClicked: {
                    root.sessionMenuOpen = !root.sessionMenuOpen
                    if (root.sessionMenuOpen && sessionChoices.count > 0) {
                        sessionChoices.itemAt(0).forceActiveFocus()
                    }
                }
            }
            Item {
                Layout.fillWidth: true
                implicitHeight: root.sessionMenuOpen
                    ? Math.max(sessionChoiceColumn.implicitHeight, sessionEmptyState.implicitHeight)
                    : 0
                Layout.preferredHeight: implicitHeight
                clip: true
                opacity: root.sessionMenuOpen ? 1 : 0
                Behavior on opacity {
                    enabled: !root.reducedMotion
                    NumberAnimation { duration: motion.duration(tokens.productiveDuration) }
                }
                ColumnLayout {
                    id: sessionChoiceColumn
                    anchors.left: parent.left
                    anchors.right: parent.right
                    spacing: tokens.compactSpacing
                    Repeater {
                        id: sessionChoices
                        model: sessionModel
                        ForgeButton {
                            required property int index
                            required property string name
                            label: name
                            primary: index === root.sessionIndex
                            interactive: root.sessionMenuOpen
                            Layout.fillWidth: true
                            KeyNavigation.tab: index + 1 < sessionChoices.count
                                ? sessionChoices.itemAt(index + 1)
                                : loginButton
                            KeyNavigation.backtab: index > 0
                                ? sessionChoices.itemAt(index - 1)
                                : sessionButton
                            onClicked: { root.sessionIndex = index; root.sessionMenuOpen = false; sessionButton.forceActiveFocus() }
                        }
                    }
                }
                Text {
                    id: sessionEmptyState
                    anchors.left: parent.left
                    anchors.right: parent.right
                    visible: root.sessionMenuOpen && sessionChoices.count === 0
                    text: qsTr("No sessions available")
                    color: tokens.neutral
                    font.pixelSize: tokens.metadataSize
                    horizontalAlignment: Text.AlignHCenter
                    Accessible.role: Accessible.StaticText
                    Accessible.name: text
                }
            }

            Text {
                id: statusText
                Layout.fillWidth: true
                Layout.minimumHeight: 40
                Layout.maximumHeight: 40
                text: {
                    const messages = []
                    if (capsLockState.locked) {
                        messages.push(qsTr("Caps Lock is on"))
                    }
                    if (root.statusMessage.length > 0) {
                        messages.push(root.statusMessage)
                    }
                    return messages.join(" · ")
                }
                color: root.statusDanger ? tokens.negative : tokens.textSecondary
                font.pixelSize: tokens.metadataSize
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
                Accessible.role: root.statusDanger ? Accessible.AlertMessage : Accessible.StaticText
                Accessible.name: text
            }
            ForgeButton {
                id: loginButton
                objectName: "loginButton"
                label: qsTr("Sign in")
                primary: true
                busy: root.authenticating
                interactive: !root.authenticating
                Layout.fillWidth: true
                KeyNavigation.tab: keyboardButton.visible ? keyboardButton : sleepButton
                KeyNavigation.backtab: root.sessionMenuOpen && sessionChoices.count > 0
                    ? sessionChoices.itemAt(sessionChoices.count - 1)
                    : sessionButton
                onClicked: root.requestLogin()
            }
        }
    }

    ForgeButton {
        id: keyboardButton
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: Platform.Units.gridUnit * 2.5
        readonly property bool hasLayouts: typeof keyboard !== "undefined" && keyboard && keyboard.layouts && keyboard.layouts.length > 0
        label: hasLayouts ? (keyboard.layouts[keyboard.currentLayout]?.longName ?? qsTr("Keyboard")) : qsTr("Keyboard")
        visible: hasLayouts && keyboard.layouts.length > 1
        KeyNavigation.tab: sleepButton
        KeyNavigation.backtab: loginButton
        onClicked: if (hasLayouts) keyboard.currentLayout = (keyboard.currentLayout + 1) % keyboard.layouts.length
    }

    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: Platform.Units.gridUnit * 2.5
        spacing: tokens.compactSpacing
        ForgeButton { id: sleepButton; label: qsTr("Sleep"); interactive: root.hasSddm && Boolean(sddm.canSuspend); KeyNavigation.tab: rebootButton; KeyNavigation.backtab: keyboardButton.visible ? keyboardButton : loginButton; onClicked: if (root.hasSddm) sddm.suspend() }
        ForgeButton { id: rebootButton; label: qsTr("Restart"); danger: true; interactive: root.hasSddm && Boolean(sddm.canReboot); KeyNavigation.tab: powerOffButton; KeyNavigation.backtab: sleepButton; onClicked: if (root.hasSddm) sddm.reboot() }
        ForgeButton { id: powerOffButton; label: qsTr("Shut down"); danger: true; interactive: root.hasSddm && Boolean(sddm.canPowerOff); KeyNavigation.tab: usernameField.editor; KeyNavigation.backtab: rebootButton; onClicked: if (root.hasSddm) sddm.powerOff() }
    }

    Connections {
        target: root.hasSddm ? sddm : null
        ignoreUnknownSignals: true
        function onLoginFailed() { root.authenticating = false; root.statusMessage = qsTr("Login failed"); root.statusDanger = true; passwordField.editor.text = ""; passwordField.editor.forceActiveFocus() }
        function onLoginSucceeded() { root.authenticating = false; root.statusMessage = qsTr("Session ready"); root.statusDanger = false }
    }

    onStatusMessageChanged: statusReplacement.restart()
    NumberAnimation {
        id: statusReplacement
        target: statusText
        property: "opacity"
        from: tokens.inactiveOpacity
        to: tokens.enabledOpacity
        duration: motion.duration(tokens.productiveDuration)
    }

    Behavior on entryProgress {
        enabled: root.testProgress < 0 && !root.reducedMotion
        NumberAnimation {
            duration: motion.duration(tokens.containerDuration)
            easing.type: Easing.Bezier
            easing.bezierCurve: tokens.productiveEnterCurve
        }
    }
    Timer {
        interval: motion.duration(tokens.staggerDuration)
        running: !root.reducedMotion && root.testProgress < 0
        repeat: false
        onTriggered: root.entryReady = true
    }
    Component.onCompleted: {
        if (root.reducedMotion) {
            entryReady = true
        }
        Qt.callLater(root.focusFirstAction)
    }
}
