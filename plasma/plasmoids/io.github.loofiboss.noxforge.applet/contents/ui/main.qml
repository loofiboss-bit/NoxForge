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
    readonly property color surfaceSunkenColor: root.isObsidian ? tokens.obsidianSurfaceSunken : tokens.surfaceSunken
    readonly property color surfaceOverlayColor: root.isObsidian ? tokens.obsidianSurfaceOverlay : tokens.surfaceOverlay
    readonly property color surfaceRaisedColor: root.isObsidian ? tokens.obsidianSurfaceRaised : tokens.surfaceRaised
    readonly property color surfaceHoverColor: root.isObsidian ? tokens.obsidianSurfaceHover : tokens.surfaceHover
    readonly property color activeAccent: backend.activeAccentHex.length === 7
        ? backend.activeAccentHex
        : tokens.accent
    readonly property color surfaceSelectedColor: {
        const entry = tokens.accents[backend.activeAccentKey]
        if (entry) {
            const sel = root.isObsidian ? entry.surfaceSelectedObsidian : entry.surfaceSelected
            if (sel) {
                return sel
            }
        }
        return Qt.tint(
            root.surfaceRaisedColor,
            Qt.rgba(root.activeAccent.r, root.activeAccent.g, root.activeAccent.b, 0.22)
        )
    }
    readonly property color accentInkColor: root.isObsidian ? tokens.obsidianAccentInk : tokens.accentInk
    readonly property var accentKeys: ["lime", "cyan", "violet", "amber", "crimson", "ice"]
    readonly property var opacityPresets: [
        { key: "solid", label: qsTr("Solid"), hint: qsTr("98% panel") },
        { key: "default", label: qsTr("Default"), hint: qsTr("94% panel") },
        { key: "frost", label: qsTr("Frost"), hint: qsTr("78% panel") },
        { key: "glass", label: qsTr("Glass"), hint: qsTr("60% panel") },
        { key: "ultra", label: qsTr("Ultra"), hint: qsTr("40% panel") }
    ]

    readonly property string activeAccentLabel: {
        const entry = tokens.accents[backend.activeAccentKey]
        if (entry && entry.name) {
            return entry.name
        }
        if (backend.activeAccentKey === "custom") {
            return qsTr("Custom %1").arg(backend.activeAccentHex)
        }
        return backend.activeAccentHex
    }

    readonly property string activeOpacityHint: {
        for (let i = 0; i < opacityPresets.length; ++i) {
            if (opacityPresets[i].key === backend.opacityPreset) {
                return opacityPresets[i].hint
            }
        }
        return qsTr("Custom")
    }

    readonly property string doctorLabelText: {
        if (backend.doctorIssueCount > 0) {
            return backend.doctorIssueCount === 1
                ? qsTr("Doctor: 1 issue")
                : qsTr("Doctor: %1 issues").arg(backend.doctorIssueCount)
        }
        if (backend.doctorStatus === "ok") {
            return qsTr("Doctor: Healthy")
        }
        if (backend.doctorStatus === "unknown") {
            return qsTr("Doctor: Ready")
        }
        return qsTr("Doctor: %1").arg(backend.doctorStatus)
    }

    component ForgePillButton: MouseArea {
        id: pill
        property string label: ""
        property string subtitle: ""
        property string tipText: ""
        property bool selected: false
        property bool compact: false
        property bool showIndicator: false
        property color indicatorColor: root.activeAccent
        property bool accentBorderWhenSelected: true
        property int minimumWidth: 0
        signal triggered()

        implicitWidth: Math.max(pill.minimumWidth, Math.ceil(pillRow.implicitWidth) + (pill.compact ? 14 : 22))
        implicitHeight: pill.subtitle.length > 0 ? 44 : (pill.compact ? 30 : tokens.controlHeight)
        hoverEnabled: true
        activeFocusOnTab: pill.enabled
        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        Accessible.role: Accessible.Button
        Accessible.checkable: pill.accentBorderWhenSelected
        Accessible.checked: pill.selected

        PlasmaComponents.ToolTip.text: pill.tipText
        PlasmaComponents.ToolTip.visible: pill.tipText.length > 0 && pill.containsMouse

        onClicked: pill.triggered()
        Keys.onReturnPressed: pill.triggered()
        Keys.onEnterPressed: pill.triggered()
        Keys.onSpacePressed: pill.triggered()

        Rectangle {
            anchors.fill: parent
            radius: tokens.compactRadius
            opacity: pill.enabled ? tokens.enabledOpacity : tokens.disabledOpacity
            color: {
                if (pill.pressed) {
                    return root.surfaceSunkenColor
                }
                if (pill.selected) {
                    return pill.containsMouse ? root.surfaceHoverColor : root.surfaceSelectedColor
                }
                return pill.containsMouse ? root.surfaceHoverColor : root.surfaceRaisedColor
            }
            border.width: pill.activeFocus ? tokens.focusWidth : tokens.borderWidth
            border.color: {
                if (pill.activeFocus) {
                    return root.activeAccent
                }
                if (pill.selected && pill.accentBorderWhenSelected) {
                    return root.activeAccent
                }
                return pill.containsMouse ? tokens.edgeHighlight : tokens.border
            }

            RowLayout {
                id: pillRow
                anchors.fill: parent
                anchors.leftMargin: pill.compact ? 6 : 10
                anchors.rightMargin: pill.compact ? 6 : 10
                spacing: 6

                Rectangle {
                    visible: pill.showIndicator
                    implicitWidth: 6
                    implicitHeight: 6
                    radius: 3
                    color: pill.selected ? pill.indicatorColor : tokens.textDisabled
                    Layout.alignment: Qt.AlignVCenter
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 1

                    PlasmaComponents.Label {
                        Layout.fillWidth: true
                        horizontalAlignment: pill.showIndicator ? Text.AlignLeft : Text.AlignHCenter
                        text: pill.label
                        color: pill.selected || pill.containsMouse ? tokens.textPrimary : tokens.textSecondary
                        font.pixelSize: pill.compact ? tokens.metadataSize : (tokens.bodySize - 1)
                        font.weight: pill.selected ? Font.DemiBold : Font.Medium
                        elide: Text.ElideRight
                    }

                    PlasmaComponents.Label {
                        visible: pill.subtitle.length > 0
                        Layout.fillWidth: true
                        horizontalAlignment: pill.showIndicator ? Text.AlignLeft : Text.AlignHCenter
                        text: pill.subtitle
                        color: pill.selected ? root.activeAccent : tokens.textDisabled
                        font.pixelSize: tokens.microLabelSize
                        font.weight: Font.Medium
                        elide: Text.ElideRight
                    }
                }
            }
        }
    }

    switchWidth: Kirigami.Units.gridUnit * 20
    switchHeight: Kirigami.Units.gridUnit * 22

    Plasmoid.status: backend.doctorIssueCount > 0
        ? PlasmaCore.Types.NeedsAttentionStatus
        : PlasmaCore.Types.ActiveStatus

    toolTipMainText: qsTr("NoxForge Quick Control")
    toolTipSubText: qsTr("%1 • %2 • %3")
        .arg(root.isObsidian ? qsTr("Obsidian OLED") : qsTr("Graphite"))
        .arg(root.activeAccentLabel)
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

            // Crisp non-overlapping bottom status rail (warning amber on actionable Doctor issues, accent when healthy)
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
        Layout.minimumWidth: 344
        Layout.minimumHeight: 360
        Layout.preferredWidth: 384
        Layout.preferredHeight: Math.min(
            540,
            headerSection.implicitHeight
            + controlsColumn.implicitHeight
            + footerSection.implicitHeight
            + tokens.standardSpacing * 2
            + tokens.activeMarkerWidth
        )
        radius: tokens.overlayRadius
        color: root.surfaceOverlayColor
        border.width: tokens.borderWidth
        border.color: tokens.edgeHighlight
        clip: true

        // Signature Forge Notch active rail
        Rectangle {
            id: topAccentRail
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: tokens.activeMarkerWidth
            radius: 1
            color: root.activeAccent
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.topMargin: tokens.activeMarkerWidth
            spacing: 0

            // Pinned Header
            Item {
                id: headerSection
                Layout.fillWidth: true
                implicitHeight: headerRow.implicitHeight + tokens.standardSpacing * 3

                RowLayout {
                    id: headerRow
                    anchors.fill: parent
                    anchors.leftMargin: tokens.standardSpacing * 2
                    anchors.rightMargin: tokens.standardSpacing * 2
                    anchors.topMargin: tokens.standardSpacing * 1.5
                    anchors.bottomMargin: tokens.standardSpacing * 1.5
                    spacing: tokens.standardSpacing * 1.5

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
                            spacing: tokens.compactSpacing + 2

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
                                    ? qsTr("Applying change…")
                                    : qsTr("%1 • %2").arg(root.isObsidian ? qsTr("Obsidian OLED") : qsTr("Graphite")).arg(backend.decorationMode)
                                color: backend.busy ? tokens.detailCyan : tokens.textSecondary
                                font.pixelSize: tokens.metadataSize
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }
                    }

                    ForgePillButton {
                        label: qsTr("Control Center")
                        compact: true
                        accentBorderWhenSelected: false
                        minimumWidth: 112
                        Accessible.name: qsTr("Open NoxForge Control Center")
                        tipText: qsTr("Open full NoxForge Control Center")
                        onTriggered: backend.openControlCenter()
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: tokens.borderWidth
                color: tokens.border
            }

            // Scrollable Controls Body (fits without scrolling on standard displays)
            PlasmaComponents.ScrollView {
                id: popupScroll
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                PlasmaComponents.ScrollBar.horizontal.policy: PlasmaComponents.ScrollBar.AlwaysOff

                ColumnLayout {
                    id: controlsColumn
                    width: popupScroll.availableWidth
                    spacing: tokens.standardSpacing * 1.5

                    // Section 1: Surface Profile
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.topMargin: tokens.standardSpacing * 1.5
                        Layout.leftMargin: tokens.standardSpacing * 2
                        Layout.rightMargin: tokens.standardSpacing * 2
                        spacing: tokens.compactSpacing + 2

                        PlasmaComponents.Label {
                            text: qsTr("Surface Profile")
                            color: tokens.textSecondary
                            font.pixelSize: tokens.metadataSize
                            font.weight: Font.Medium
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: profileRow.implicitHeight + 8
                            radius: tokens.radius
                            color: root.surfaceSunkenColor
                            border.width: tokens.borderWidth
                            border.color: tokens.border

                            RowLayout {
                                id: profileRow
                                anchors.fill: parent
                                anchors.margins: 4
                                spacing: 4

                                ForgePillButton {
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    label: qsTr("Graphite")
                                    showIndicator: true
                                    selected: !root.isObsidian
                                    enabled: !backend.busy
                                    Accessible.name: qsTr("Switch to Graphite profile")
                                    tipText: qsTr("Precision dark graphite surfaces")
                                    onTriggered: backend.switchProfile("graphite")
                                }

                                ForgePillButton {
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    label: qsTr("Obsidian OLED")
                                    showIndicator: true
                                    selected: root.isObsidian
                                    enabled: !backend.busy
                                    Accessible.name: qsTr("Switch to Obsidian OLED profile")
                                    tipText: qsTr("True pitch-black OLED surfaces")
                                    onTriggered: backend.switchProfile("obsidian")
                                }
                            }
                        }
                    }

                    // Section 2: 6-Accent Forge Matrix
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: tokens.standardSpacing * 2
                        Layout.rightMargin: tokens.standardSpacing * 2
                        spacing: tokens.compactSpacing + 2

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: tokens.standardSpacing

                            PlasmaComponents.Label {
                                text: qsTr("Forge Accent Matrix")
                                color: tokens.textSecondary
                                font.pixelSize: tokens.metadataSize
                                font.weight: Font.Medium
                                Layout.fillWidth: true
                            }

                            Rectangle {
                                radius: tokens.compactRadius
                                color: root.surfaceRaisedColor
                                border.width: tokens.borderWidth
                                border.color: backend.activeAccentKey === "custom" ? root.activeAccent : tokens.border
                                implicitWidth: accentBadgeRow.implicitWidth + 12
                                implicitHeight: 20

                                RowLayout {
                                    id: accentBadgeRow
                                    anchors.centerIn: parent
                                    spacing: 5

                                    Rectangle {
                                        implicitWidth: 7
                                        implicitHeight: 7
                                        radius: 4
                                        color: root.activeAccent
                                    }

                                    PlasmaComponents.Label {
                                        text: root.activeAccentLabel
                                        color: tokens.textPrimary
                                        font.pixelSize: tokens.microLabelSize
                                        font.weight: Font.Medium
                                    }
                                }
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: tokens.standardSpacing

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
                                    activeFocusOnTab: swatchArea.enabled
                                    enabled: !backend.busy
                                    cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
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
                                        opacity: swatchArea.enabled ? tokens.enabledOpacity : tokens.disabledOpacity
                                        color: accentEntry ? accentEntry.accent : tokens.accent
                                        border.width: (swatchArea.selected || swatchArea.activeFocus || swatchArea.containsMouse)
                                            ? tokens.focusWidth
                                            : tokens.borderWidth
                                        border.color: (swatchArea.selected || swatchArea.activeFocus)
                                            ? tokens.textPrimary
                                            : (swatchArea.containsMouse ? tokens.edgeHighlight : tokens.border)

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
                    }

                    // Section 3: Surface Opacity Segmented Bar
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: tokens.standardSpacing * 2
                        Layout.rightMargin: tokens.standardSpacing * 2
                        spacing: tokens.compactSpacing + 2

                        RowLayout {
                            Layout.fillWidth: true

                            PlasmaComponents.Label {
                                text: qsTr("Surface Opacity")
                                color: tokens.textSecondary
                                font.pixelSize: tokens.metadataSize
                                font.weight: Font.Medium
                                Layout.fillWidth: true
                            }

                            PlasmaComponents.Label {
                                text: root.activeOpacityHint
                                color: root.activeAccent
                                font.pixelSize: tokens.microLabelSize
                                font.weight: Font.DemiBold
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: opacityRow.implicitHeight + 8
                            radius: tokens.radius
                            color: root.surfaceSunkenColor
                            border.width: tokens.borderWidth
                            border.color: tokens.border

                            RowLayout {
                                id: opacityRow
                                anchors.fill: parent
                                anchors.margins: 4
                                spacing: 4

                                Repeater {
                                    model: root.opacityPresets

                                    delegate: ForgePillButton {
                                        required property var modelData
                                        Layout.fillWidth: true
                                        Layout.preferredWidth: 1
                                        label: modelData.label
                                        compact: true
                                        selected: backend.opacityPreset === modelData.key
                                        enabled: !backend.busy
                                        Accessible.name: qsTr("Opacity preset %1").arg(modelData.label)
                                        tipText: qsTr("%1 (%2)").arg(modelData.label).arg(modelData.hint)
                                        onTriggered: backend.setOpacityPreset(modelData.key)
                                    }
                                }
                            }
                        }
                    }

                    // Section 4: Native Plasma 6.8 Engines
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: tokens.standardSpacing * 2
                        Layout.rightMargin: tokens.standardSpacing * 2
                        spacing: tokens.compactSpacing + 2

                        PlasmaComponents.Label {
                            text: qsTr("Plasma 6.8 Engines")
                            color: tokens.textSecondary
                            font.pixelSize: tokens.metadataSize
                            font.weight: Font.Medium
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: tokens.standardSpacing

                            ForgePillButton {
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                label: qsTr("Window Engine")
                                subtitle: backend.decorationMode === "kdecoration3"
                                    ? qsTr("KDecoration3")
                                    : (backend.decorationMode === "aurorae" ? qsTr("Aurorae v2") : qsTr("System Default"))
                                showIndicator: true
                                selected: backend.decorationMode === "kdecoration3"
                                enabled: !backend.busy
                                Accessible.name: qsTr("Toggle KDecoration3 and Aurorae v2 window decoration")
                                tipText: backend.decorationMode === "kdecoration3"
                                    ? qsTr("Click to switch to Aurorae v2 fallback")
                                    : qsTr("Click to activate native KDecoration3 engine")
                                onTriggered: backend.setDecorationMode(
                                    backend.decorationMode === "kdecoration3" ? "aurorae" : "kdecoration"
                                )
                            }

                            ForgePillButton {
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                label: qsTr("Union 6.8")
                                subtitle: backend.unionEnabled ? qsTr("Full Mode") : qsTr("Hybrid Mode")
                                showIndicator: true
                                indicatorColor: backend.unionEnabled ? root.activeAccent : tokens.detailCyan
                                selected: backend.unionEnabled
                                enabled: !backend.busy
                                Accessible.name: qsTr("Toggle Plasma 6.8 Union full mode")
                                tipText: backend.unionEnabled
                                    ? qsTr("Click to switch to Hybrid C++ + Union CSS mode")
                                    : qsTr("Click to enable Full Union 6.8 mode")
                                onTriggered: backend.setUnionEnabled(!backend.unionEnabled)
                            }
                        }
                    }

                    // Section 5: Named Presets (visible when user has saved presets)
                    RowLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: tokens.standardSpacing * 2
                        Layout.rightMargin: tokens.standardSpacing * 2
                        visible: backend.presetNames.length > 0
                        spacing: tokens.standardSpacing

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

                        ForgePillButton {
                            label: qsTr("Apply")
                            compact: true
                            accentBorderWhenSelected: false
                            minimumWidth: 72
                            enabled: !backend.busy && presetBox.currentText.length > 0
                            Accessible.name: qsTr("Apply selected preset")
                            onTriggered: backend.applyNamedPreset(presetBox.currentText)
                        }
                    }

                    // Dismissible Error Banner
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.leftMargin: tokens.standardSpacing * 2
                        Layout.rightMargin: tokens.standardSpacing * 2
                        visible: backend.lastError.length > 0
                        implicitHeight: errorRow.implicitHeight + 14
                        radius: tokens.compactRadius
                        color: root.surfaceRaisedColor
                        border.width: tokens.borderWidth
                        border.color: tokens.negative

                        Rectangle {
                            anchors.top: parent.top
                            anchors.bottom: parent.bottom
                            anchors.left: parent.left
                            width: tokens.activeMarkerWidth
                            radius: 1
                            color: tokens.negative
                        }

                        RowLayout {
                            id: errorRow
                            anchors.fill: parent
                            anchors.leftMargin: tokens.activeMarkerWidth + 8
                            anchors.rightMargin: 8
                            anchors.topMargin: 6
                            anchors.bottomMargin: 6
                            spacing: 6

                            PlasmaComponents.Label {
                                Layout.fillWidth: true
                                text: backend.lastError
                                color: tokens.negative
                                font.pixelSize: tokens.metadataSize
                                wrapMode: Text.WordWrap
                                maximumLineCount: 3
                                elide: Text.ElideRight
                            }

                            ForgePillButton {
                                label: "\u00d7"
                                compact: true
                                accentBorderWhenSelected: false
                                implicitWidth: 26
                                implicitHeight: 26
                                Accessible.name: qsTr("Dismiss error message")
                                tipText: qsTr("Dismiss")
                                onTriggered: backend.clearError()
                            }
                        }
                    }

                    Item {
                        Layout.fillWidth: true
                        implicitHeight: tokens.compactSpacing
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: tokens.borderWidth
                color: tokens.border
            }

            // Pinned Doctor Status Footer
            Item {
                id: footerSection
                Layout.fillWidth: true
                implicitHeight: footerRow.implicitHeight + tokens.standardSpacing * 2.5

                RowLayout {
                    id: footerRow
                    anchors.fill: parent
                    anchors.leftMargin: tokens.standardSpacing * 2
                    anchors.rightMargin: tokens.standardSpacing * 2
                    anchors.topMargin: tokens.standardSpacing
                    anchors.bottomMargin: tokens.standardSpacing
                    spacing: tokens.standardSpacing

                    Rectangle {
                        implicitWidth: 8
                        implicitHeight: 8
                        radius: 4
                        color: backend.doctorIssueCount > 0
                            ? tokens.neutral
                            : (backend.doctorStatus === "ok" ? root.activeAccent : tokens.textDisabled)
                    }

                    PlasmaComponents.Label {
                        Layout.fillWidth: true
                        text: root.doctorLabelText
                        color: backend.doctorIssueCount > 0
                            ? tokens.neutral
                            : (backend.doctorStatus === "ok" ? tokens.textPrimary : tokens.textSecondary)
                        font.pixelSize: tokens.metadataSize
                        font.weight: Font.Medium
                        elide: Text.ElideRight
                    }

                    ForgePillButton {
                        label: qsTr("Check")
                        compact: true
                        accentBorderWhenSelected: false
                        minimumWidth: 64
                        enabled: !backend.busy
                        Accessible.name: qsTr("Refresh NoxForge Doctor status")
                        tipText: qsTr("Run NoxForge Doctor health check")
                        onTriggered: backend.refreshDoctor()
                    }

                    ForgePillButton {
                        label: qsTr("Repair")
                        compact: true
                        selected: true
                        visible: backend.doctorIssueCount > 0
                        minimumWidth: 68
                        enabled: !backend.busy
                        Accessible.name: qsTr("Run safe NoxForge repair")
                        tipText: qsTr("Run 1-click safe reversible repairs")
                        onTriggered: backend.runSafeRepair(false)
                    }
                }
            }
        }
    }
}
