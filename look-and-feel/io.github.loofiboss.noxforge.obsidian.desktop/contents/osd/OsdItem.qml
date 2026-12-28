// GENERATED from qml/shared/osd/OsdItem.qml — do not edit directly
// SPDX-License-Identifier: MIT
// qmllint disable unqualified
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

RowLayout {
    id: root
    spacing: tokens.standardSpacing * 1.5

    Tokens { id: tokens }
    MotionPolicy { id: motion }

    property string icon: ""
    property real value: 0
    property real maxValue: 100
    property string label: ""
    property bool showingProgress: true
    property bool mute: false
    property bool reducedMotion: motion.reducedMotion
    property color accentColor: tokens.accent

    readonly property bool hasDetails: root.showingProgress || root.label.length > 0
    readonly property bool overdrive: maxValue > 0 && value > maxValue
    readonly property int displayPercent: maxValue > 0
        ? Math.max(0, Math.round((value / maxValue) * 100))
        : 0
    readonly property real normalizedProgress: maxValue > 0
        ? Math.max(0.0, Math.min(1.0, value / maxValue))
        : 0.0

    Kirigami.Icon {
        source: root.icon !== "" ? root.icon : "audio-volume-high"
        Layout.preferredWidth: Kirigami.Units.iconSizes.medium
        Layout.preferredHeight: Kirigami.Units.iconSizes.medium
        Layout.alignment: Qt.AlignVCenter | (root.hasDetails ? Qt.AlignLeft : Qt.AlignHCenter)
        Accessible.role: Accessible.Graphic
        Accessible.name: qsTr("OSD status icon")
    }

    ColumnLayout {
        visible: root.hasDetails
        Layout.fillWidth: true
        spacing: tokens.compactSpacing

        RowLayout {
            Layout.fillWidth: true
            spacing: tokens.standardSpacing

            Text {
                Layout.fillWidth: true
                visible: root.label.length > 0
                text: root.label
                color: tokens.textPrimary
                font.pixelSize: tokens.controlLabelSize
                elide: Text.ElideRight
            }

            Text {
                visible: root.showingProgress
                text: root.mute ? qsTr("Muted") : root.displayPercent + "%"
                color: root.mute ? tokens.negative : (root.overdrive ? tokens.neutral : tokens.textPrimary)
                font.pixelSize: tokens.metadataSize
                font.weight: tokens.headingWeight
                font.features: ({ "tnum": 1 })
                Accessible.name: qsTr("OSD level readout")
            }
        }

        Rectangle {
            id: track
            visible: root.showingProgress
            Layout.fillWidth: true
            Layout.minimumWidth: 160
            implicitHeight: 6
            radius: 3
            color: tokens.surfaceSunken
            border.color: tokens.border
            border.width: tokens.borderWidth

            Rectangle {
                x: parent.border.width
                y: parent.border.width
                height: Math.max(1, parent.height - parent.border.width * 2)
                width: root.mute ? 0 : Math.round(Math.max(0, parent.width - parent.border.width * 2) * root.normalizedProgress)
                radius: Math.max(1, parent.radius - parent.border.width)
                color: root.overdrive ? tokens.neutral : root.accentColor
                Behavior on width {
                    enabled: !root.reducedMotion
                    NumberAnimation {
                        duration: motion.duration(tokens.productiveDuration)
                        easing.type: Easing.Bezier
                        easing.bezierCurve: tokens.productiveEnterCurve
                    }
                }
            }
        }
    }
}
