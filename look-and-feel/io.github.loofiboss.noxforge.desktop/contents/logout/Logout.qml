// GENERATED from qml/shared/logout/Logout.qml — do not edit directly
// SPDX-License-Identifier: MIT
// qmllint disable unqualified
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: root
    width: typeof screenGeometry !== "undefined" && screenGeometry ? screenGeometry.width : 1280
    height: typeof screenGeometry !== "undefined" && screenGeometry ? screenGeometry.height : 720
    focus: true
    Keys.onEscapePressed: root.cancelRequested()
    property bool reducedMotion: motion.reducedMotion
    property real testProgress: -1
    property bool entryReady: false
    property real entryProgress: testProgress >= 0 ? testProgress : entryReady ? 1 : 0

    Tokens { id: tokens }
    MotionPolicy { id: motion }
    readonly property bool _kdeDarkThemeActive: Kirigami.Theme.backgroundColor.a > 0
        && (0.2126 * Kirigami.Theme.backgroundColor.r
            + 0.7152 * Kirigami.Theme.backgroundColor.g
            + 0.0722 * Kirigami.Theme.backgroundColor.b) < 0.15
    readonly property color activeAccent: (_kdeDarkThemeActive
        && Kirigami.Theme.focusColor.a > 0)
        ? Kirigami.Theme.focusColor
        : tokens.accent
    readonly property color activeSurfaceSelected: _kdeDarkThemeActive
        ? Qt.tint(tokens.surfaceRaised, Qt.rgba(activeAccent.r, activeAccent.g, activeAccent.b, 0.22))
        : tokens.surfaceSelected

    signal logoutRequested()
    signal haltRequested()
    signal haltUpdateRequested()
    signal suspendRequested(int method)
    signal rebootRequested()
    signal rebootRequested2(int option)
    signal rebootUpdateRequested()
    signal cancelRequested()
    signal lockScreenRequested()
    signal cancelSoftwareUpdateRequested()

    function focusFirstAction() {
        lockButton.forceActiveFocus()
    }

    component ForgeButton: Rectangle {
        id: button
        required property string label
        required property string iconName
        property bool danger: false
        signal clicked()
        implicitHeight: tokens.largeControlHeight
        radius: tokens.radius
        color: activeFocus
            ? root.activeSurfaceSelected
            : pointer.containsMouse
            ? tokens.surfaceHover
            : tokens.surfaceRaised
        border.color: activeFocus
            ? root.activeAccent
            : pointer.containsMouse
            ? tokens.edgeHighlight
            : tokens.outlineMuted
        border.width: activeFocus ? tokens.focusWidth : tokens.borderWidth
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: label

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: tokens.standardSpacing
            anchors.rightMargin: tokens.standardSpacing
            spacing: tokens.compactSpacing
            Kirigami.Icon {
                source: button.iconName
                Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
            }
            Text {
                Layout.fillWidth: true
                text: button.label
                color: button.danger && (pointer.containsMouse || button.activeFocus)
                    ? tokens.negative
                    : tokens.textPrimary
                font.pixelSize: tokens.controlLabelSize
                horizontalAlignment: Text.AlignLeft
                elide: Text.ElideRight
            }
            Rectangle {
                Layout.preferredWidth: tokens.activeMarkerWidth
                Layout.preferredHeight: Kirigami.Units.gridUnit
                color: button.danger ? tokens.negative : root.activeAccent
                opacity: button.activeFocus || pointer.containsMouse ? 1 : 0
                Behavior on opacity {
                    enabled: !root.reducedMotion
                    NumberAnimation { duration: motion.duration(tokens.productiveDuration) }
                }
            }
        }
        Behavior on color {
            enabled: !root.reducedMotion
            ColorAnimation {
                duration: motion.duration(tokens.productiveDuration)
                easing.type: Easing.Bezier
                easing.bezierCurve: tokens.productiveEnterCurve
            }
        }
        MouseArea {
            id: pointer
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: button.clicked()
        }
        Keys.onReturnPressed: clicked()
        Keys.onEnterPressed: clicked()
        Keys.onSpacePressed: clicked()
    }

    LayoutMirroring.enabled: Qt.locale().textDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    Rectangle {
        anchors.fill: parent
        color: tokens.background
        opacity: tokens.scrimOpacity
    }

    Rectangle {
        id: decisionCard
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(
            parent.width - Kirigami.Units.gridUnit * 3,
            Math.max(Kirigami.Units.gridUnit * 34, parent.width * 0.36)
        )
        height: actionColumn.implicitHeight + Kirigami.Units.gridUnit * 4
        y: (parent.height - height) / 2
            + (root.reducedMotion ? 0 : tokens.standardSpacing * (1 - root.entryProgress))
        opacity: root.entryProgress
        color: tokens.surfaceOverlay
        border.color: tokens.edgeHighlight
        border.width: tokens.borderWidth
        radius: tokens.overlayRadius
        Rectangle {
            width: Kirigami.Units.gridUnit * 3
            height: tokens.activeMarkerWidth
            radius: tokens.activeMarkerWidth / 2
            color: root.activeAccent
            anchors.left: parent.left
            anchors.leftMargin: tokens.overlayRadius
            anchors.top: parent.top
            anchors.topMargin: tokens.borderWidth
        }

        ColumnLayout {
            id: actionColumn
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 4
            spacing: tokens.compactSpacing

            RowLayout {
                Layout.fillWidth: true
                Layout.bottomMargin: Kirigami.Units.largeSpacing
                Image {
                    source: "NoxForgeMark.svg"
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 3
                    Layout.preferredHeight: Kirigami.Units.gridUnit * 2.25
                    fillMode: Image.PreserveAspectFit
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    Text {
                        text: qsTr("Session actions")
                        color: tokens.textPrimary
                        font.pixelSize: tokens.surfaceTitleSize
                        font.weight: tokens.headingWeight
                    }
                    Text {
                        text: qsTr("Choose what should happen next")
                        color: tokens.textSecondary
                        font.pixelSize: tokens.metadataSize
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }
            }

            Text {
                text: qsTr("Session")
                color: tokens.textSecondary
                font.pixelSize: tokens.sectionTitleSize
                font.weight: tokens.headingWeight
                Layout.topMargin: tokens.compactSpacing
            }
            RowLayout {
                Layout.fillWidth: true
                ForgeButton {
                    id: lockButton
                    label: qsTr("Lock")
                    iconName: "system-lock-screen"
                    Layout.fillWidth: true
                    KeyNavigation.tab: logoutButton
                    KeyNavigation.backtab: cancelButton
                    onClicked: root.lockScreenRequested()
                }
                ForgeButton {
                    id: logoutButton
                    label: qsTr("Log out")
                    iconName: "system-log-out"
                    Layout.fillWidth: true
                    KeyNavigation.tab: sleepButton
                    KeyNavigation.backtab: lockButton
                    onClicked: root.logoutRequested()
                }
            }

            Text {
                text: qsTr("Power")
                color: tokens.textSecondary
                font.pixelSize: tokens.sectionTitleSize
                font.weight: tokens.headingWeight
                Layout.topMargin: Kirigami.Units.largeSpacing
            }
            RowLayout {
                Layout.fillWidth: true
                ForgeButton {
                    id: sleepButton
                    label: qsTr("Sleep")
                    iconName: "system-suspend"
                    Layout.fillWidth: true
                    KeyNavigation.tab: restartButton
                    KeyNavigation.backtab: logoutButton
                    onClicked: root.suspendRequested(2)
                }
                ForgeButton {
                    id: restartButton
                    label: qsTr("Restart")
                    iconName: "system-reboot"
                    danger: true
                    Layout.fillWidth: true
                    KeyNavigation.tab: shutdownButton
                    KeyNavigation.backtab: sleepButton
                    onClicked: root.rebootRequested()
                }
                ForgeButton {
                    id: shutdownButton
                    label: qsTr("Shut down")
                    iconName: "system-shutdown"
                    danger: true
                    Layout.fillWidth: true
                    KeyNavigation.tab: cancelButton
                    KeyNavigation.backtab: restartButton
                    onClicked: root.haltRequested()
                }
            }

            ForgeButton {
                id: cancelButton
                label: qsTr("Cancel")
                iconName: "dialog-cancel"
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                KeyNavigation.tab: lockButton
                KeyNavigation.backtab: shutdownButton
                onClicked: root.cancelRequested()
            }
        }
    }

    Behavior on entryProgress {
        enabled: root.testProgress < 0 && !root.reducedMotion
        NumberAnimation {
            duration: motion.duration(tokens.containerDuration)
            easing.type: Easing.Bezier
            easing.bezierCurve: tokens.productiveEnterCurve
        }
    }
    Component.onCompleted: {
        entryReady = true
        Qt.callLater(root.focusFirstAction)
    }
}
