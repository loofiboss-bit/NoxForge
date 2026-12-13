// SPDX-License-Identifier: MIT
// qmllint disable unqualified import
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import io.github.loofiboss.noxforge.applet as NoxForgeApplet

PlasmoidItem {
    id: root

    Tokens { id: tokens }
    MotionPolicy { id: motion }
    NoxForgeApplet.AppletBackend { id: backend }

    readonly property bool isObsidian: backend.activeProfile === "obsidian"
    readonly property color surfaceOverlayColor: root.isObsidian ? tokens.obsidianSurfaceOverlay : tokens.surfaceOverlay
    readonly property color surfaceRaisedColor: root.isObsidian ? tokens.obsidianSurfaceRaised : tokens.surfaceRaised
    readonly property color surfaceHoverColor: root.isObsidian ? tokens.obsidianSurfaceHover : tokens.surfaceHover
    readonly property color accentInkColor: root.isObsidian ? tokens.obsidianAccentInk : tokens.accentInk
    readonly property color activeAccent: backend.activeAccentHex.length === 7
        ? backend.activeAccentHex
        : tokens.accent
    readonly property var accentKeys: ["lime", "cyan", "violet", "amber", "crimson", "ice"]
    readonly property var opacityPresets: [
        { key: "solid", label: qsTr("Solid") },
        { key: "default", label: qsTr("Default") },
        { key: "frost", label: qsTr("Frost") },
        { key: "glass", label: qsTr("Glass") },
        { key: "ultra", label: qsTr("Ultra") }
    ]

    switchWidth: Kirigami.Units.gridUnit * 19
    switchHeight: Kirigami.Units.gridUnit * 21

    Plasmoid.status: backend.doctorIssueCount > 0
        ? PlasmaCore.Types.NeedsAttentionStatus
        : PlasmaCore.Types.ActiveStatus

    toolTipMainText: qsTr("NoxForge Quick Control")
    toolTipSubText: qsTr("%1 • %2 • %3")
        .arg(root.isObsidian ? qsTr("Obsidian OLED") : qsTr("Graphite"))
        .arg(backend.activeAccentKey === "custom" ? backend.activeAccentHex : backend.activeAccentKey)
        .arg(backend.decorationMode)

    compactRepresentation: MouseArea {
        id: compactArea
        implicitWidth: Kirigami.Units.iconSizes.smallMedium
        implicitHeight: Kirigami.Units.iconSizes.smallMedium
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: qsTr("NoxForge Quick Control")
        Accessible.description: root.toolTipSubText

        readonly property real minExtent: Math.max(16, Math.min(width > 0 ? width : implicitWidth, height > 0 ? height : implicitHeight))
        readonly property bool isCompactTray: minExtent <= 26

        onClicked: root.expanded = !root.expanded
        Keys.onReturnPressed: root.expanded = !root.expanded
        Keys.onEnterPressed: root.expanded = !root.expanded
        Keys.onSpacePressed: root.expanded = !root.expanded

        Rectangle {
            anchors.fill: parent
            anchors.margins: compactArea.isCompactTray ? 1 : 2
            radius: tokens.compactRadius
            color: compactArea.containsMouse ? root.surfaceHoverColor : root.surfaceRaisedColor
            border.width: compactArea.activeFocus ? tokens.focusWidth : tokens.borderWidth
            border.color: compactArea.activeFocus ? root.activeAccent : tokens.border

            PlasmaComponents.Label {
                anchors.centerIn: parent
                anchors.verticalCenterOffset: -1
                text: "NF"
                color: tokens.textPrimary
                font.pixelSize: Math.max(8, Math.round(compactArea.minExtent * 0.36))
                font.weight: Font.DemiBold
                font.letterSpacing: compactArea.isCompactTray ? 0 : 1
            }

            // Crisp non-overlapping bottom status rail (warning amber on Doctor issues, accent when healthy)
            Rectangle {
                height: 2
                radius: 1
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.leftMargin: 3
                anchors.rightMargin: 3
                anchors.bottomMargin: 2
                color: backend.doctorIssueCount > 0 ? tokens.neutral : root.activeAccent
            }
        }
    }

    fullRepresentation: Rectangle {
        id: popupSurface
        Layout.minimumWidth: 320
        Layout.minimumHeight: 360
        Layout.preferredWidth: 356
        Layout.preferredHeight: 430
        radius: tokens.overlayRadius
        color: root.surfaceOverlayColor
        border.width: tokens.borderWidth
        border.color: tokens.edgeHighlight
        clip: true

        // Signature Forge Notch active rail
        Rectangle {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: tokens.activeMarkerWidth
            radius: 1
            color: root.activeAccent
        }

        PlasmaComponents.ScrollView {
            id: popupScroll
            anchors.fill: parent
            anchors.topMargin: tokens.activeMarkerWidth + tokens.standardSpacing
            anchors.bottomMargin: tokens.standardSpacing
            anchors.leftMargin: tokens.standardSpacing
            anchors.rightMargin: tokens.standardSpacing
            clip: true
            PlasmaComponents.ScrollBar.horizontal.policy: PlasmaComponents.ScrollBar.AlwaysOff

            ColumnLayout {
                width: popupScroll.availableWidth
                spacing: tokens.standardSpacing * 2

                // Header
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    Layout.topMargin: tokens.standardSpacing
                    spacing: tokens.standardSpacing * 2

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2

                        Kirigami.Heading {
                            level: 4
                            text: qsTr("NOXFORGE")
                            color: tokens.textPrimary
                            font.pixelSize: tokens.sectionTitleSize
                            font.weight: Font.DemiBold
                            font.letterSpacing: tokens.brandTracking
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: tokens.standardSpacing

                            PlasmaComponents.BusyIndicator {
                                visible: backend.busy && !motion.reducedMotion
                                running: backend.busy && !motion.reducedMotion
                                implicitWidth: 14
                                implicitHeight: 14
                            }

                            // Static reduced-motion semantic busy indicator
                            Rectangle {
                                visible: backend.busy && motion.reducedMotion
                                implicitWidth: 8
                                implicitHeight: 8
                                radius: 4
                                color: tokens.detailCyan
                            }

                            PlasmaComponents.Label {
                                text: backend.busy
                                    ? qsTr("Applying change...")
                                    : qsTr("%1 • %2").arg(root.isObsidian ? qsTr("Obsidian OLED") : qsTr("Graphite")).arg(backend.decorationMode)
                                color: backend.busy ? tokens.detailCyan : tokens.textSecondary
                                font.pixelSize: tokens.metadataSize
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }
                    }

                    PlasmaComponents.ToolButton {
                        text: qsTr("Control Center")
                        Accessible.name: qsTr("Open NoxForge Control Center")
                        onClicked: backend.openControlCenter()
                    }
                }

                // Surface Profile Row
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    spacing: tokens.standardSpacing * 2

                    PlasmaComponents.Button {
                        Layout.fillWidth: true
                        text: qsTr("Graphite")
                        checkable: true
                        checked: !root.isObsidian
                        enabled: !backend.busy
                        Accessible.name: qsTr("Switch to Graphite profile")
                        onClicked: backend.switchProfile("graphite")
                    }

                    PlasmaComponents.Button {
                        Layout.fillWidth: true
                        text: qsTr("Obsidian OLED")
                        checkable: true
                        checked: root.isObsidian
                        enabled: !backend.busy
                        Accessible.name: qsTr("Switch to Obsidian OLED profile")
                        onClicked: backend.switchProfile("obsidian")
                    }
                }

                // 6-Accent Forge Matrix
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2

                    PlasmaComponents.Label {
                        text: qsTr("Forge Accent Matrix")
                        color: tokens.textSecondary
                        font.pixelSize: tokens.metadataSize
                        font.weight: Font.Medium
                        Layout.fillWidth: true
                    }

                    // Active Custom Accent Readout Pill
                    Rectangle {
                        visible: backend.activeAccentKey === "custom"
                        radius: tokens.compactRadius
                        color: root.surfaceRaisedColor
                        border.width: tokens.borderWidth
                        border.color: root.activeAccent
                        implicitWidth: customRow.implicitWidth + 12
                        implicitHeight: 20

                        RowLayout {
                            id: customRow
                            anchors.centerIn: parent
                            spacing: 4

                            Rectangle {
                                implicitWidth: 8
                                implicitHeight: 8
                                radius: 4
                                color: root.activeAccent
                            }

                            PlasmaComponents.Label {
                                text: qsTr("Custom %1").arg(backend.activeAccentHex)
                                color: tokens.textPrimary
                                font.pixelSize: tokens.microLabelSize
                            }
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    spacing: tokens.standardSpacing * 1.5

                    Repeater {
                        model: root.accentKeys

                        delegate: MouseArea {
                            id: swatchArea
                            required property string modelData
                            readonly property var accentEntry: tokens.accents[modelData]
                            readonly property bool selected: backend.activeAccentKey === modelData

                            Layout.fillWidth: true
                            implicitHeight: 28
                            hoverEnabled: true
                            activeFocusOnTab: true
                            enabled: !backend.busy
                            Accessible.role: Accessible.Button
                            Accessible.checkable: true
                            Accessible.checked: swatchArea.selected
                            Accessible.name: qsTr("Accent %1").arg(accentEntry ? accentEntry.name : modelData)

                            PlasmaComponents.ToolTip.text: accentEntry ? accentEntry.name : modelData
                            PlasmaComponents.ToolTip.visible: swatchArea.containsMouse

                            onClicked: backend.setAccent(modelData)
                            Keys.onReturnPressed: backend.setAccent(modelData)
                            Keys.onEnterPressed: backend.setAccent(modelData)
                            Keys.onSpacePressed: backend.setAccent(modelData)

                            Rectangle {
                                anchors.fill: parent
                                radius: tokens.compactRadius
                                color: accentEntry ? accentEntry.accent : tokens.accent
                                border.width: (swatchArea.selected || swatchArea.activeFocus) ? tokens.focusWidth : tokens.borderWidth
                                border.color: (swatchArea.selected || swatchArea.activeFocus) ? tokens.textPrimary : tokens.border

                                PlasmaComponents.Label {
                                    anchors.centerIn: parent
                                    visible: swatchArea.selected
                                    text: "\u2713"
                                    color: root.accentInkColor
                                    font.pixelSize: tokens.metadataSize
                                    font.weight: Font.Bold
                                }
                            }
                        }
                    }
                }

                // Opacity Presets
                PlasmaComponents.Label {
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    text: qsTr("Surface Opacity")
                    color: tokens.textSecondary
                    font.pixelSize: tokens.metadataSize
                    font.weight: Font.Medium
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    spacing: tokens.standardSpacing

                    Repeater {
                        model: root.opacityPresets

                        delegate: PlasmaComponents.Button {
                            required property var modelData
                            Layout.fillWidth: true
                            text: modelData.label
                            checkable: true
                            checked: backend.opacityPreset === modelData.key
                            enabled: !backend.busy
                            Accessible.name: qsTr("Opacity preset %1").arg(modelData.label)
                            onClicked: backend.setOpacityPreset(modelData.key)
                        }
                    }
                }

                // Native Plasma 6.8 Engine Toggles
                PlasmaComponents.Label {
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    text: qsTr("Plasma 6.8 Engines")
                    color: tokens.textSecondary
                    font.pixelSize: tokens.metadataSize
                    font.weight: Font.Medium
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    spacing: tokens.standardSpacing * 2

                    PlasmaComponents.Button {
                        Layout.fillWidth: true
                        text: backend.decorationMode === "kdecoration3"
                            ? qsTr("KDecoration3")
                            : (backend.decorationMode === "aurorae" ? qsTr("Aurorae v2") : qsTr("Enable KDecoration3"))
                        enabled: !backend.busy
                        Accessible.name: qsTr("Toggle KDecoration3 and Aurorae v2 window decoration")
                        onClicked: backend.setDecorationMode(
                            backend.decorationMode === "kdecoration3" ? "aurorae" : "kdecoration"
                        )
                    }

                    PlasmaComponents.Button {
                        Layout.fillWidth: true
                        text: backend.unionEnabled ? qsTr("Union: Full") : qsTr("Union: Hybrid")
                        checkable: true
                        checked: backend.unionEnabled
                        enabled: !backend.busy
                        Accessible.name: qsTr("Toggle Plasma 6.8 Union full mode")
                        onClicked: backend.setUnionEnabled(!backend.unionEnabled)
                    }
                }

                // Named Presets (visible when user has saved presets)
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    visible: backend.presetNames.length > 0
                    spacing: tokens.standardSpacing * 2

                    PlasmaComponents.ComboBox {
                        id: presetBox
                        Layout.fillWidth: true
                        Layout.minimumWidth: 120
                        Layout.preferredWidth: 160
                        implicitWidth: 160
                        implicitHeight: tokens.controlHeight
                        model: backend.presetNames
                        Accessible.name: qsTr("Saved NoxForge presets")
                    }

                    PlasmaComponents.Button {
                        text: qsTr("Apply")
                        enabled: !backend.busy && presetBox.currentText.length > 0
                        onClicked: backend.applyNamedPreset(presetBox.currentText)
                    }
                }

                // Error readout
                PlasmaComponents.Label {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    visible: backend.lastError.length > 0
                    text: backend.lastError
                    color: tokens.negative
                    font.pixelSize: tokens.metadataSize
                    wrapMode: Text.WordWrap
                }

                // Doctor Status Bar
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: tokens.standardSpacing * 2
                    Layout.rightMargin: tokens.standardSpacing * 2
                    Layout.bottomMargin: tokens.standardSpacing
                    spacing: tokens.standardSpacing * 2

                    PlasmaComponents.Label {
                        Layout.fillWidth: true
                        text: qsTr("Doctor: %1 (%2 issues)").arg(backend.doctorStatus).arg(backend.doctorIssueCount)
                        color: backend.doctorIssueCount > 0 ? tokens.neutral : tokens.textSecondary
                        font.pixelSize: tokens.metadataSize
                        elide: Text.ElideRight
                    }

                    PlasmaComponents.Button {
                        text: qsTr("Check")
                        enabled: !backend.busy
                        Accessible.name: qsTr("Refresh NoxForge Doctor status")
                        onClicked: backend.refreshDoctor()
                    }

                    PlasmaComponents.Button {
                        text: qsTr("Repair")
                        visible: backend.doctorIssueCount > 0
                        enabled: !backend.busy
                        Accessible.name: qsTr("Run safe NoxForge repair")
                        onClicked: backend.runSafeRepair(false)
                    }
                }
            }
        }
    }
}
