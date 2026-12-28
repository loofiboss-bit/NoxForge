#!/usr/bin/env python3
"""NoxForge Control Center - Qt 6 Graphical Hub."""

from __future__ import annotations

import argparse
import os
import sys
from functools import partial
from pathlib import Path
from typing import Any

from PySide6 import QtCore, QtGui, QtWidgets

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
for _local in reversed((str(SCRIPT_DIR), str(SCRIPT_DIR.parent), str(ROOT / "tools"), str(ROOT))):
    if _local in sys.path:
        sys.path.remove(_local)
    sys.path.insert(0, _local)
for _fallback in (
    "/usr/share/noxforge",
    str(Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "noxforge"),
    str(Path.home() / ".local/share/noxforge"),
):
    if _fallback not in sys.path:
        sys.path.append(_fallback)

from noxforge_lib.gui_tabs import (  # noqa: E402,F401
    APP_VERSION,
    STYLE_SHEET,
    AccessibilityTab,
    CommandWorker,
    EcosystemTab,
    HealthTab,
    OperationRunner,
    OperationTab,
    ProfileAccentTab,
    format_preset_import_summary,
    get_app_version,
    noxforge_core,
    noxforge_ctl,
    opacity_gui,
    set_scoped_controls_enabled,
)


class ControlCenterWindow(QtWidgets.QMainWindow):
    def __init__(self, initial_tab: str | None = None) -> None:
        super().__init__()
        self.setWindowTitle("NoxForge Control Center")
        self.resize(1020, 780)
        self.setMinimumSize(880, 640)
        self.active_profile = "graphite"
        self.active_accent_hex = "#A3FF47"
        self.operations = OperationRunner(self)
        self.operations.busyChanged.connect(self.update_operation_status)
        self.close_pending = False
        self.operation_message = ""

        icon_candidates = [
            ROOT / "icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg",
            Path("/usr/share/icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg"),
            Path.home() / ".local/share/icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg",
        ]
        icon_path = next((p for p in icon_candidates if p.is_file()), None)
        if icon_path:
            self.setWindowIcon(QtGui.QIcon(str(icon_path)))

        central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QtWidgets.QVBoxLayout(central_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Top Status Header Banner
        self.header_banner = QtWidgets.QFrame()
        self.header_banner.setObjectName("headerBanner")
        hb_layout = QtWidgets.QHBoxLayout(self.header_banner)
        hb_layout.setContentsMargins(14, 8, 14, 8)
        hb_layout.setSpacing(10)

        self.header_title_lbl = QtWidgets.QLabel(f"◆  NOXFORGE CONTROL CENTER v{APP_VERSION}")
        self.header_title_lbl.setStyleSheet("font-size: 13px; font-weight: 800; letter-spacing: 0.8px;")

        self.header_profile_badge = QtWidgets.QLabel("● GRAPHITE")
        self.header_accent_badge = QtWidgets.QLabel("● #A3FF47")

        self.btn_export_preset = QtWidgets.QPushButton("Export Preset…")
        self.btn_export_preset.setAccessibleName("Export Preset")
        self.btn_export_preset.setStyleSheet("padding: 4px 10px; font-size: 11px;")
        self.btn_export_preset.clicked.connect(self.export_preset_dialog)

        self.btn_import_preset = QtWidgets.QPushButton("Import Preset…")
        self.btn_import_preset.setAccessibleName("Import Preset")
        self.btn_import_preset.setStyleSheet("padding: 4px 10px; font-size: 11px;")
        self.btn_import_preset.clicked.connect(self.import_preset_dialog)

        hb_layout.addWidget(self.header_title_lbl)
        hb_layout.addStretch()
        hb_layout.addWidget(self.header_profile_badge)
        hb_layout.addWidget(self.header_accent_badge)
        hb_layout.addWidget(self.btn_export_preset)
        hb_layout.addWidget(self.btn_import_preset)
        main_layout.addWidget(self.header_banner)

        # Tab Widget
        self.tabs = QtWidgets.QTabWidget()

        # Tab 1: Profile & Accent Hub
        self.tab_profile = ProfileAccentTab(operations=self.operations, defer_refresh=True)
        self.tab_profile.statusChanged.connect(self.show_status)
        self.tab_profile.themeChanged.connect(self.refresh_theme)
        self.tabs.addTab(self.tab_profile, "Profile && Accent")

        # Tab 2: Opacity & Depth Configurator
        self.opacity_window = opacity_gui.OpacityConfiguratorWindow(operations=self.operations)
        self.tab_opacity = self.opacity_window
        opacity_inner = self.opacity_window.centralWidget()
        self.tabs.addTab(opacity_inner, "Transparency && Depth")

        # Tab 3: Accessibility & Motion
        self.tab_a11y = AccessibilityTab(operations=self.operations, defer_refresh=True)
        self.tab_a11y.statusChanged.connect(self.show_status)
        self.tab_a11y.themeChanged.connect(self.refresh_theme)
        self.tab_a11y.motionChanged.connect(self.tab_profile.set_reduced_motion)
        self.tabs.addTab(self.tab_a11y, "Accessibility && Motion")

        # Tab 4: Health & Diagnostics
        self.tab_health = HealthTab(operations=self.operations)
        self.tab_health.statusChanged.connect(self.show_status)
        self.tab_health.themeChanged.connect(self.refresh_theme)
        self.tabs.addTab(self.tab_health, "System Health && Doctor")

        # Tab 5: Ecosystem & Developer Tools
        self.tab_eco = EcosystemTab(operations=self.operations, defer_refresh=True)
        self.tab_eco.statusChanged.connect(self.show_status)
        self.tabs.addTab(self.tab_eco, "Ecosystem && Apps")

        tab_map = {
            "profile": 0,
            "accent": 0,
            "opacity": 1,
            "transparency": 1,
            "depth": 1,
            "a11y": 2,
            "accessibility": 2,
            "motion": 2,
            "health": 3,
            "doctor": 3,
            "ecosystem": 4,
            "apps": 4,
        }
        if initial_tab and initial_tab.lower() in tab_map:
            self.tabs.setCurrentIndex(tab_map[initial_tab.lower()])

        main_layout.addWidget(self.tabs)

        # Apply initial dynamic theme from active status
        status = noxforge_ctl.get_current_status()
        init_prof = status.get("profile", "graphite")
        if init_prof not in ("graphite", "obsidian"):
            init_prof = "graphite"
        init_acc = status.get("accentHex", "#A3FF47")
        self.refresh_theme(init_prof, init_acc)

        # Status Bar with non-blocking progress indicator & Cancel button
        self.progress_bar = QtWidgets.QProgressBar(self)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFixedWidth(120)
        self.progress_bar.setFixedHeight(14)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setVisible(False)
        self.btn_cancel_op = QtWidgets.QPushButton("Cancel", self)
        self.btn_cancel_op.setAccessibleName("Cancel Active Operation")
        self.btn_cancel_op.setFixedHeight(22)
        self.btn_cancel_op.setStyleSheet("padding: 1px 8px; font-size: 11px;")
        self.btn_cancel_op.setVisible(False)
        self.btn_cancel_op.clicked.connect(self.operations.cancel)
        self.statusBar().addPermanentWidget(self.progress_bar)
        self.statusBar().addPermanentWidget(self.btn_cancel_op)
        self.statusBar().showMessage(f"NoxForge Control Center v{APP_VERSION} ready.")
        self.tabs.currentChanged.connect(self.load_initial_health_report)
        self.load_initial_health_report()

    def load_initial_health_report(self) -> None:
        if self.tabs.currentWidget() is self.tab_health and not self.tab_health.doctor_requested:
            self.tab_health.run_doctor()

    def _set_mutation_controls_enabled(self, enabled: bool) -> None:
        keep_enabled = {
            self.btn_cancel_op,
            self.tab_health.btn_copy_report,
            self.tab_eco.search_input,
            getattr(self.tab_eco, "chk_detected_only", None),
            self.tab_profile.level_slider,
            self.tab_profile.anim_toggle,
            self.opacity_window.chk_simulate_blur,
        }
        set_scoped_controls_enabled(self.centralWidget(), enabled, keep_enabled)

    @QtCore.Slot(str)
    def update_operation_status(self, message: str) -> None:
        busy = bool(message)
        self._set_mutation_controls_enabled(not busy)
        self.progress_bar.setVisible(busy)
        self.btn_cancel_op.setVisible(busy)
        self.btn_cancel_op.setEnabled(busy and message != "Cancelling operation…")
        if message:
            self.statusBar().showMessage(message)
        elif self.close_pending:
            self.close()
        elif self.statusBar().currentMessage() == self.operation_message:
            self.statusBar().clearMessage()
        self.operation_message = message

    def refresh_theme(self, profile: str = "graphite", accent_hex: str = "#A3FF47") -> None:
        """Dynamically re-skin the Control Center GUI to match the active profile and accent."""
        self.active_profile = profile.lower() if profile.lower() in ("graphite", "obsidian") else "graphite"
        pal = noxforge_core.resolve_accent_palette(accent_hex or "#A3FF47", is_obsidian=(self.active_profile == "obsidian"))
        self.active_accent_hex = pal["accent"]
        surf_sel = pal["surfaceSelected"]
        qss = noxforge_core.build_qt_stylesheet(profile=self.active_profile, accent_hex=self.active_accent_hex)
        self.setStyleSheet(qss)

        self.header_title_lbl.setStyleSheet(
            f"font-size: 13px; font-weight: 800; color: {self.active_accent_hex}; letter-spacing: 0.8px;"
        )
        prof_label = "OBSIDIAN OLED" if self.active_profile == "obsidian" else "GRAPHITE"
        self.header_profile_badge.setText(f"● {prof_label}")
        self.header_profile_badge.setStyleSheet(
            f"background-color: {surf_sel}; color: #E8F0F2; border: 1px solid {self.active_accent_hex}; "
            "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
        )
        self.header_accent_badge.setText(f"● {self.active_accent_hex}")
        self.header_accent_badge.setStyleSheet(
            f"background-color: {self.active_accent_hex}; color: {pal['accentInk']}; "
            "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 800;"
        )

        if hasattr(self.opacity_window, "refresh_theme"):
            self.opacity_window.refresh_theme(self.active_profile, self.active_accent_hex)
        if hasattr(self.tab_health, "refresh_theme"):
            self.tab_health.refresh_theme(self.active_profile, self.active_accent_hex)
        if hasattr(self.tab_eco, "refresh_theme"):
            self.tab_eco.refresh_theme(self.active_profile, self.active_accent_hex)
        self.tab_profile.refresh_state()
        self.tab_profile._studio_accent_hex = self.active_accent_hex
        self.tab_profile.update_kinetic_studio()
        self.tab_a11y.refresh_state(profile=self.active_profile, accent_hex=self.active_accent_hex)
        self.tab_eco.refresh_table()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        if self.operations.worker is not None:
            self.close_pending = True
            self.statusBar().showMessage("Finishing the current operation before closing…")
            event.ignore()
            return
        self.close_pending = False
        self.tab_profile.kinetic_timer.stop()
        super().closeEvent(event)

    def _show_warning(self, title: str, message: str) -> None:
        self.show_status(message)
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            QtWidgets.QMessageBox.warning(self, title, message)

    def export_preset_dialog(self) -> None:
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Export NoxForge Preset",
            str(Path.home() / "noxforge-preset.json"),
            "JSON Files (*.json)",
        )
        if path:
            self.operations.run(
                "Exporting preset…",
                partial(noxforge_ctl.export_preset, path),
                lambda _res: self.show_status(f"Exported NoxForge preset to {path}"),
                lambda err: self._show_warning("Export Preset Failed", f"Error exporting preset: {err}"),
            )

    def import_preset_dialog(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Import NoxForge Preset", str(Path.home()), "JSON Files (*.json)"
        )
        if not path:
            return
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            summary = format_preset_import_summary(path)
            reply = QtWidgets.QMessageBox.question(
                self,
                "Confirm Preset Import",
                f"Apply the following NoxForge preset settings?\n\n{summary}",
                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                QtWidgets.QMessageBox.StandardButton.No,
            )
            if reply != QtWidgets.QMessageBox.StandardButton.Yes:
                return

        def done(res: dict[str, Any]) -> None:
            self.refresh_theme(res.get("profile", "graphite"), res.get("accentHex", "#A3FF47"))
            self.show_status(f"Imported NoxForge preset from {path}")

        self.operations.run(
            "Importing preset…",
            partial(noxforge_ctl.import_preset, path),
            done,
            lambda err: self._show_warning("Import Preset Failed", f"Error importing preset: {err}"),
        )

    def show_status(self, msg: str) -> None:
        self.statusBar().showMessage(msg, 5000)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NoxForge Control Center")
    parser.add_argument(
        "--tab",
        choices=["profile", "accent", "opacity", "transparency", "depth", "a11y", "accessibility", "motion", "health", "doctor", "ecosystem", "apps"],
        default=None,
        help="Initial tab to display",
    )
    parser.add_argument("-v", "--version", action="version", version=f"control-center {APP_VERSION}")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    available_styles = {key.lower(): key for key in QtWidgets.QStyleFactory.keys()}
    app.setStyle(available_styles.get("noxforge", "Fusion"))
    win = ControlCenterWindow(initial_tab=args.tab)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
