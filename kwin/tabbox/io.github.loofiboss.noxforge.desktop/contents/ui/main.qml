// GENERATED from qml/shared/tabbox/main.qml — do not edit directly
// SPDX-License-Identifier: MIT
// qmllint disable unqualified
pragma ComponentBehavior: Bound
import QtQuick
import org.kde.kwin as KWin
import org.kde.plasma.core as PlasmaCore

KWin.TabBoxSwitcher {
    id: tabBox

    Instantiator {
        id: dialogLoader
        active: tabBox.visible
        delegate: NoxForgeDialog { }
    }

    component NoxForgeDialog: PlasmaCore.Dialog {
        id: dialog
        property alias currentIndex: switcher.currentIndex
        visible: tabBox.visible
        flags: Qt.Popup
        location: PlasmaCore.Types.Floating
        Accessible.role: Accessible.Dialog
        Accessible.name: qsTr("Task Switcher")
        x: tabBox.screenGeometry.x + (tabBox.screenGeometry.width - width) / 2
        y: tabBox.screenGeometry.y + (tabBox.screenGeometry.height - height) / 2

        mainItem: Switcher {
            id: switcher
            windowModel: tabBox.model
            screenGeometry: tabBox.screenGeometry
            onCurrentIndexChanged: {
                if (tabBox.currentIndex !== currentIndex && currentIndex >= 0) {
                    tabBox.currentIndex = currentIndex
                }
            }

            Connections {
                target: tabBox
                function onCurrentIndexChanged() {
                    switcher.syncFromTabBox(tabBox.currentIndex)
                }
            }
        }

        onVisibleChanged: {
            if (visible) {
                switcher.syncFromTabBox(tabBox.currentIndex)
                switcher.focusFirstAction()
            }
        }

        Keys.onPressed: event => {
            if (event.key === Qt.Key_Left) {
                if (switcher.isRtl && switcher.horizontalMode) {
                    switcher.selectNext()
                } else {
                    switcher.selectPrevious()
                }
                event.accepted = true
            } else if (event.key === Qt.Key_Right) {
                if (switcher.isRtl && switcher.horizontalMode) {
                    switcher.selectPrevious()
                } else {
                    switcher.selectNext()
                }
                event.accepted = true
            } else if (event.key === Qt.Key_Up || event.key === Qt.Key_Backtab) {
                switcher.selectPrevious()
                event.accepted = true
            } else if (event.key === Qt.Key_Down || event.key === Qt.Key_Tab) {
                switcher.selectNext()
                event.accepted = true
            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Space) {
                switcher.activateCurrent()
                event.accepted = true
            }
        }

        onSceneGraphError: () => {
        }
    }
}
