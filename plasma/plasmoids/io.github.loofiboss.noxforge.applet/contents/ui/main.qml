// SPDX-License-Identifier: MIT
// qmllint disable unqualified import
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasmoid
import io.github.loofiboss.noxforge.applet as NoxForgeApplet

PlasmoidItem {
    id: root

    Tokens { id: tokens }
    MotionPolicy { id: motion }
    NoxForgeApplet.AppletBackend { id: backend }

    readonly property bool isObsidian: backend.activeProfile === "obsidian"
    readonly property color activeAccent: backend.activeAccentHex.length === 7
        ? backend.activeAccentHex
        : tokens.accent
    readonly property var accentKeys: ["lime", "cyan", "violet", "amber", "crimson", "ice"]
    readonly property var opacityKeys: ["solid", "default", "frost", "glass", "ultra"]

    switchWidth: Kirigami.Units.gridUnit * 14
    switchHeight: Kirigami.Units.gridUnit * 16

    toolTipMainText: qsTr("NoxForge Quick Control")
    toolTipSubText: qsTr("%1 • %2 • %3")
        .arg(root.isObsidian ? qsTr("Obsidian OLED") : qsTr("Graphite"))
        .arg(backend.activeAccentKey)
        .arg(backend.decorationMode)

    compactRepresentation: MouseArea {
        id: compactArea
        implicitWidth: Kirigami.Units.iconSizes.medium
        implicitHeight: Kirigami.Units.iconSizes.medium
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: qsTr("NoxForge Quick Control")
        Accessible.description: root.toolTipSubText

        onClicked: root.expanded = !root.expanded
        Keys.onReturnPressed: root.expanded = !root.expanded
        Keys.onSpacePressed: root.expanded = !root.expanded

        Rectangle {
            anchors.fill: parent
            anchors.margins: 2
            radius: tokens.compactRadius
            color: compactArea.containsMouse ? tokens.surfaceHover : tokens.surfaceRaised
            border.width: compactArea.activeFocus ? tokens.focusWidth : tokens.borderWidth
            border.color: compactArea.activeFocus ? root.activeAccent : tokens.border

            Text {
                anchors.centerIn: parent
                text: "NF"
                color: tokens.textPrimary
                font.pixelSize: tokens.microLabelSize
                font.weight: Font.DemiBold
                font.letterSpacing: 1
            }

            Rectangle {
                width: 6
                height: 6
                radius: 3
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.margins: 3
                color: backend.doctorIssueCount > 0 ? tokens.neutral : root.activeAccent
            }
        }
    }

    fullRepresentation: Rectangle {
        id: popupSurface
        Layout.minimumWidth: 320
        Layout.minimumHeight: 360
        Layout.preferredWidth: 344
        Layout.preferredHeight: 410
        radius: tokens.overlayRadius
        color: tokens.surfaceOverlay
        border.width: tokens.borderWidth
        border.color: tokens.edgeHighlight

        // Signature 4px Forge Notch active rail
        Rectangle {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: tokens.activeMarkerWidth
            radius: 1
            color: root.activeAccent
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: tokens.standardSpacing * 3
            spacing: tokens.standardSpacing * 2

            // Header
            RowLayout {
                Layout.fillWidth: true
                spacing: tokens.standardSpacing * 2

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2

                    Text {
                        text: qsTr("NOXFORGE")
                        color: tokens.textPrimary
                        font.pixelSize: tokens.sectionTitleSize
                        font.weight: Font.DemiBold
                        font.letterSpacing: tokens.brandTracking
                    }

                    Text {
                        text: backend.busy
                            ? qsTr("Applying change...")
                            : qsTr("%1 • %2").arg(root.isObsidian ? qsTr("Obsidian OLED") : qsTr("Graphite")).arg(backend.decorationMode)
                        color: backend.busy ? tokens.detailCyan : tokens.textSecondary
                        font.pixelSize: tokens.metadataSize
                        elide: Text.ElideRight
                        Layout.fillWidth: true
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
            Text {
                text: qsTr("Forge Accent Matrix")
                color: tokens.textSecondary
                font.pixelSize: tokens.metadataSize
                font.weight: Font.Medium
            }

            RowLayout {
                Layout.fillWidth: true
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
                        Accessible.name: qsTr("Accent %1").arg(accentEntry ? accentEntry.name : modelData)

                        onClicked: backend.setAccent(modelData)
                        Keys.onReturnPressed: backend.setAccent(modelData)
                        Keys.onSpacePressed: backend.setAccent(modelData)

                        Rectangle {
                            anchors.fill: parent
                            radius: tokens.compactRadius
                            color: accentEntry ? accentEntry.accent : tokens.accent
                            border.width: (swatchArea.selected || swatchArea.activeFocus) ? tokens.focusWidth : tokens.borderWidth
                            border.color: swatchArea.selected ? tokens.textPrimary : tokens.border

                            Text {
                                anchors.centerIn: parent
                                visible: swatchArea.selected
                                text: "\u2713"
                                color: tokens.accentInk
                                font.pixelSize: tokens.metadataSize
                                font.weight: Font.Bold
                            }
                        }
                    }
                }
            }

            // Opacity Presets
            Text {
                text: qsTr("Surface Opacity")
                color: tokens.textSecondary
                font.pixelSize: tokens.metadataSize
                font.weight: Font.Medium
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: tokens.standardSpacing

                Repeater {
                    model: root.opacityKeys

                    delegate: PlasmaComponents.Button {
                        required property string modelData
                        Layout.fillWidth: true
                        text: modelData
                        checkable: true
                        checked: backend.opacityPreset === modelData
                        enabled: !backend.busy
                        Accessible.name: qsTr("Opacity preset %1").arg(modelData)
                        onClicked: backend.setOpacityPreset(modelData)
                    }
                }
            }

            // Native Plasma 6.8 Engine Toggles
            Text {
                text: qsTr("Plasma 6.8 Engines")
                color: tokens.textSecondary
                font.pixelSize: tokens.metadataSize
                font.weight: Font.Medium
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: tokens.standardSpacing * 2

                PlasmaComponents.Button {
                    Layout.fillWidth: true
                    text: backend.decorationMode === "kdecoration3" ? qsTr("KDecoration3") : qsTr("Aurorae v2")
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

            Item { Layout.fillHeight: true }

            // Doctor Status Bar + Error readout
            Text {
                Layout.fillWidth: true
                visible: backend.lastError.length > 0
                text: backend.lastError
                color: tokens.negative
                font.pixelSize: tokens.metadataSize
                wrapMode: Text.WordWrap
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: tokens.standardSpacing * 2

                Text {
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
