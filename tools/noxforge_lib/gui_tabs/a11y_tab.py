"""Accessibility, Kinetic Icon Studio, and Motion tab."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from functools import partial
from pathlib import Path
from typing import Any, Callable

from PySide6 import QtCore, QtGui, QtSvg, QtWidgets

from .runtime import APP_VERSION, ROOT, SCRIPT_DIR, STYLE_SHEET, noxforge_core, noxforge_ctl, opacity_gui
from .workers import CommandWorker, OperationRunner, OperationTab


class AccessibilityTab(OperationTab):
    themeChanged = QtCore.Signal(str, str)
    motionChanged = QtCore.Signal(bool)

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        operations: OperationRunner | None = None,
    ) -> None:
        super().__init__(parent, operations)
        root_layout = QtWidgets.QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll = QtWidgets.QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        container = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Reduced Motion Section
        motion_group = QtWidgets.QGroupBox("Reduced Motion && Focus Indicators (WCAG 2.2.2 / 2.3.3)")
        m_layout = QtWidgets.QVBoxLayout(motion_group)

        m_desc = QtWidgets.QLabel(
            "Configure accessible kinetic motion policies across Plasma lock screens, "
            "SDDM greeters, and KWin TabBox switchers. When reduced motion is active, "
            "dynamic spring shakes are replaced by high-contrast static 220ms edge-flash borders."
        )
        m_desc.setWordWrap(True)
        m_desc.setStyleSheet("color: #A6B4B9; margin-bottom: 8px;")
        m_layout.addWidget(m_desc)

        # System-Wide Reduced Motion Live Toggle
        toggle_row = QtWidgets.QHBoxLayout()
        self.chk_reduced_motion = QtWidgets.QCheckBox("Enable System-Wide Reduced Motion (0ms animations, static focus rings)")
        self.chk_reduced_motion.setAccessibleName("Enable System-Wide Reduced Motion")
        self.chk_reduced_motion.setStyleSheet("font-weight: 600;")
        self.chk_reduced_motion.toggled.connect(self.toggle_reduced_motion)

        self.motion_status_badge = QtWidgets.QLabel("Mode: STANDARD KINETIC")
        self.motion_status_badge.setStyleSheet(
            "background-color: #16242C; color: #22D3EE; border: 1px solid #22D3EE; "
            "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
        )
        toggle_row.addWidget(self.chk_reduced_motion)
        toggle_row.addStretch()
        toggle_row.addWidget(self.motion_status_badge)
        m_layout.addLayout(toggle_row)

        # Simulation preview box
        sim_row = QtWidgets.QHBoxLayout()
        self.sim_input = QtWidgets.QLineEdit("Authentication Error Indicator")
        self.sim_input.setReadOnly(True)
        self.sim_input.setAccessibleName("Simulation preview box")
        self.sim_input.setStyleSheet(
            "background-color: #10191F; border: 1px solid #2F414B; border-radius: 5px; "
            "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
        )
        self.btn_sim_kinetic = QtWidgets.QPushButton("Test Kinetic Shake (Standard)")
        self.btn_sim_kinetic.clicked.connect(self.play_kinetic_shake)
        self.btn_sim_edge = QtWidgets.QPushButton("Test Static Edge-Flash (Reduced Motion)")
        self.btn_sim_edge.setStyleSheet("background-color: #1A2832; border: 1px solid #A3FF47; color: #A3FF47; font-weight: bold;")
        self.btn_sim_edge.clicked.connect(self.play_edge_flash)

        sim_row.addWidget(self.sim_input, stretch=1)
        sim_row.addWidget(self.btn_sim_kinetic)
        sim_row.addWidget(self.btn_sim_edge)
        m_layout.addLayout(sim_row)
        layout.addWidget(motion_group)

        # Custom Accent WCAG AA Calculator Section
        accent_group = QtWidgets.QGroupBox("Custom Accent WCAG AA Contrast Calculator")
        a_layout = QtWidgets.QVBoxLayout(accent_group)

        a_desc = QtWidgets.QLabel(
            "Test and apply custom accent colors. Enforces a minimum 4.5:1 contrast ratio against "
            "both dark graphite surfaces (#141E25) and pure OLED obsidian (#000000):"
        )
        a_desc.setWordWrap(True)
        a_desc.setStyleSheet("color: #A6B4B9; margin-bottom: 8px;")
        a_layout.addWidget(a_desc)

        input_row = QtWidgets.QHBoxLayout()
        self.hex_input = QtWidgets.QLineEdit("#A3FF47")
        self.hex_input.setPlaceholderText("#RRGGBB (e.g. #A3FF47)")
        self.hex_input.setMaxLength(7)
        self.hex_input.setAccessibleName("Custom Hex Input")
        self.hex_input.textChanged.connect(self.update_contrast_readout)

        self.btn_pick_color = QtWidgets.QPushButton("Pick Color…")
        self.btn_pick_color.setAccessibleName("Pick Custom Accent Color")
        self.btn_pick_color.clicked.connect(self.open_color_picker)

        self.color_swatch = QtWidgets.QLabel("  PREVIEW  ")
        self.color_swatch.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.color_swatch.setStyleSheet("background-color: #A3FF47; color: #0D1419; font-weight: bold; border-radius: 4px; padding: 6px 12px;")

        self.btn_apply_custom = QtWidgets.QPushButton("Apply Custom Accent")
        self.btn_apply_custom.clicked.connect(self.apply_custom_accent)

        input_row.addWidget(QtWidgets.QLabel("Custom Hex:"))
        input_row.addWidget(self.hex_input)
        input_row.addWidget(self.btn_pick_color)
        input_row.addWidget(self.color_swatch)
        input_row.addWidget(self.btn_apply_custom)
        a_layout.addLayout(input_row)

        self.contrast_label = QtWidgets.QLabel("Contrast: Graphite 13.65:1 (PASS) | Obsidian 16.95:1 (PASS)")
        self.contrast_label.setStyleSheet("color: #A3FF47; font-weight: 600; margin-top: 6px;")
        a_layout.addWidget(self.contrast_label)

        layout.addWidget(accent_group)
        layout.addStretch()

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

        self.refresh_state()

    def refresh_state(self, profile: str | None = None) -> None:
        if profile is None:
            status = noxforge_ctl.get_current_status()
            profile = status.get("profile", "graphite")
        self._active_profile = profile
        is_obs = profile == "obsidian"
        sunken_bg = "#05080A" if is_obs else "#10191F"
        self.sim_input.setStyleSheet(
            f"background-color: {sunken_bg}; border: 1px solid #2F414B; border-radius: 5px; "
            "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
        )
        if hasattr(noxforge_ctl, "manage_motion"):
            mot = noxforge_ctl.manage_motion("status")
            is_red = bool(mot.get("reducedMotion", False))
            self.chk_reduced_motion.blockSignals(True)
            self.chk_reduced_motion.setChecked(is_red)
            self.chk_reduced_motion.blockSignals(False)
            self._update_motion_badge(is_red)

    def _update_motion_badge(self, is_reduced: bool) -> None:
        is_obs = getattr(self, "_active_profile", "graphite") == "obsidian"
        cyan_bg = "#08141A" if is_obs else "#16242C"
        if is_reduced:
            self.motion_status_badge.setText("● Mode: REDUCED MOTION (0ms)")
            self.motion_status_badge.setStyleSheet(
                "background-color: #192D1E; color: #A3FF47; border: 1px solid #A3FF47; "
                "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )
        else:
            self.motion_status_badge.setText("● Mode: STANDARD KINETIC")
            self.motion_status_badge.setStyleSheet(
                f"background-color: {cyan_bg}; color: #22D3EE; border: 1px solid #22D3EE; "
                "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )

    def toggle_reduced_motion(self, checked: bool) -> None:
        action = "reduced" if checked else "standard"

        def done(_res: dict[str, Any]) -> None:
            self._update_motion_badge(checked)
            self.motionChanged.emit(checked)
            self.statusChanged.emit(f"Motion policy set to: {action.upper()}")

        def failed(error: str) -> None:
            self.refresh_state()
            self.statusChanged.emit(f"Could not update motion policy: {error}")

        self.run_operation("Updating motion policy…", partial(noxforge_ctl.manage_motion, action), done, failed)

    def open_color_picker(self) -> None:
        initial = QtGui.QColor(self.hex_input.text().strip() or "#A3FF47")
        chosen = QtWidgets.QColorDialog.getColor(initial, self, "Select Custom Accent Color")
        if chosen.isValid():
            self.hex_input.setText(chosen.name().upper())

    def play_kinetic_shake(self) -> None:
        prev_anim = getattr(self, "_sim_shake_anim", None)
        if prev_anim is not None and prev_anim.state() == QtCore.QAbstractAnimation.State.Running:
            prev_anim.stop()
            if hasattr(self, "_sim_orig_geom"):
                self.sim_input.setGeometry(self._sim_orig_geom)
        orig = self.sim_input.geometry()
        self._sim_orig_geom = orig
        anim = QtCore.QSequentialAnimationGroup(self)
        for dx, dur in [(-8, 40), (8, 40), (-4, 40), (4, 40), (0, 60)]:
            step = QtCore.QPropertyAnimation(self.sim_input, b"geometry")
            step.setDuration(dur)
            step.setStartValue(self.sim_input.geometry())
            step.setEndValue(QtCore.QRect(orig.x() + dx, orig.y(), orig.width(), orig.height()))
            anim.addAnimation(step)
        self.sim_input.setStyleSheet(
            "background-color: #2D1418; border: 2px solid #FF5555; border-radius: 5px; "
            "color: #FF7777; padding: 8px 12px; font-size: 13px; font-weight: bold;"
        )
        def restore():
            sunken_bg = "#05080A" if getattr(self, "_active_profile", "graphite") == "obsidian" else "#10191F"
            self.sim_input.setStyleSheet(
                f"background-color: {sunken_bg}; border: 1px solid #2F414B; border-radius: 5px; "
                "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
            )
            self.sim_input.setGeometry(orig)
        anim.finished.connect(restore)
        self._sim_shake_anim = anim
        anim.start()
        self.statusChanged.emit("Simulating kinetic spring shake (220ms)...")

    def play_edge_flash(self) -> None:
        sunken_bg = "#05080A" if getattr(self, "_active_profile", "graphite") == "obsidian" else "#10191F"
        self.sim_input.setStyleSheet(
            f"background-color: {sunken_bg}; border: 2px solid #FF5555; border-radius: 5px; "
            "color: #FF5555; padding: 8px 12px; font-size: 13px; font-weight: bold;"
        )
        def restore():
            bg = "#05080A" if getattr(self, "_active_profile", "graphite") == "obsidian" else "#10191F"
            self.sim_input.setStyleSheet(
                f"background-color: {bg}; border: 1px solid #2F414B; border-radius: 5px; "
                "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
            )
        QtCore.QTimer.singleShot(220, restore)
        self.statusChanged.emit("Simulating static edge-flash indicator (220ms, 0px translation)...")

    def update_contrast_readout(self, hex_text: str) -> None:
        clean = hex_text.strip()
        if len(clean) == 7 and clean.startswith("#"):
            try:
                cg, co = noxforge_ctl.validate_custom_accent_contrast(clean)
                self.color_swatch.setStyleSheet(f"background-color: {clean}; color: #0D1419; font-weight: bold; border-radius: 4px; padding: 6px 12px;")
                self.contrast_label.setText(f"Contrast: Graphite {cg:.2f}:1 (PASS) | Obsidian {co:.2f}:1 (PASS)")
                self.contrast_label.setStyleSheet("color: #A3FF47; font-weight: 600; margin-top: 6px;")
                self.btn_apply_custom.setEnabled(True)
            except Exception as err:
                self.contrast_label.setText(f"FAIL: {err}")
                self.contrast_label.setStyleSheet("color: #FF5555; font-weight: 600; margin-top: 6px;")
                self.btn_apply_custom.setEnabled(False)
        else:
            self.contrast_label.setText("Enter valid 7-character hex code (e.g. #A3FF47)")
            self.contrast_label.setStyleSheet("color: #A6B4B9; margin-top: 6px;")
            self.btn_apply_custom.setEnabled(False)

    def apply_custom_accent(self) -> None:
        clean = self.hex_input.text().strip()

        def done(_res: dict[str, Any]) -> None:
            status = noxforge_ctl.get_current_status()
            self.themeChanged.emit(status.get("profile", "graphite"), clean.upper())
            self.statusChanged.emit(f"Custom accent applied: {clean}")

        self.run_operation("Applying custom accent…", partial(noxforge_ctl.set_accent, "custom", custom_hex=clean), done)
