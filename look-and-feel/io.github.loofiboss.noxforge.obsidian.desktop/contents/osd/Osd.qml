// GENERATED from qml/shared/osd/Osd.qml — do not edit directly
// SPDX-License-Identifier: MIT
// qmllint disable unqualified
import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: root
    readonly property bool iconOnly: !root.showingProgress && root.osdAdditionalText.length === 0
    implicitWidth: root.iconOnly
        ? Math.max(64, contentItem.implicitWidth + tokens.standardSpacing * 4)
        : Math.min(480, Math.max(260, contentItem.implicitWidth + tokens.standardSpacing * 4))
    implicitHeight: Math.max(48, contentItem.implicitHeight + tokens.standardSpacing * 3)
    LayoutMirroring.enabled: Qt.locale().textDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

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

    property string icon: ""
    property var osdValue: 0
    property real osdMaxValue: 100
    property string osdAdditionalText: ""
    property bool showingProgress: false
    property bool mute: false
    property bool reducedMotion: motion.reducedMotion

    Accessible.role: Accessible.StatusBar
    Accessible.name: qsTr("On-screen display")

    Rectangle {
        id: card
        anchors.fill: parent
        radius: tokens.overlayRadius
        color: tokens.surfaceOverlay
        border.color: root.mute ? tokens.negative : tokens.edgeHighlight
        border.width: tokens.borderWidth

        // Forge 4px precision accent rail
        Rectangle {
            id: forgeRail
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            anchors.leftMargin: tokens.borderWidth
            width: tokens.activeMarkerWidth
            height: Math.max(12, parent.height - tokens.standardSpacing * 3)
            radius: 1.5
            color: root.mute ? tokens.negative : root.activeAccent
        }

        OsdItem {
            id: contentItem
            anchors.centerIn: parent
            width: root.iconOnly ? implicitWidth : (parent.width - tokens.standardSpacing * 4)
            icon: root.icon
            value: typeof root.osdValue === "number" ? root.osdValue : 0
            maxValue: root.osdMaxValue
            label: root.osdAdditionalText
            showingProgress: root.showingProgress
            mute: root.mute
            reducedMotion: root.reducedMotion
            accentColor: root.activeAccent
        }
    }
}
