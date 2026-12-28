"""Reversible Ecosystem v4 Deployment and Restoration tab."""

from __future__ import annotations

import os
from functools import partial
from typing import Any

from PySide6 import QtCore, QtGui, QtWidgets

from .runtime import noxforge_core, noxforge_ctl
from .workers import OperationRunner, OperationTab


class EcosystemTab(OperationTab):

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        operations: OperationRunner | None = None,
        defer_refresh: bool = False,
    ) -> None:
        super().__init__(parent, operations)
        self._active_profile = "graphite"
        self._active_accent = "#A3FF47"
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
        layout.setSpacing(12)

        header = QtWidgets.QLabel("Developer Tools, Reversible Ecosystem & Flatpak")
        header.setStyleSheet("font-size: 15px; font-weight: bold; color: #E8F0F2;")
        layout.addWidget(header)

        desc = QtWidgets.QLabel(
            "Synchronize NoxForge themes with external developer applications, editors, and terminals. "
            "Deployments automatically create .noxforge.bak backups and stay synchronized when switching profiles or accents."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #A6B4B9; margin-bottom: 4px;")
        layout.addWidget(desc)

        # Flatpak Theme & Libadwaita Override Card
        self.flatpak_group = QtWidgets.QGroupBox("Flatpak && Libadwaita Sandbox Theme Access")
        fp_layout = QtWidgets.QHBoxLayout(self.flatpak_group)
        self.flatpak_status_lbl = QtWidgets.QLabel("Status: Checking...")
        self.flatpak_status_lbl.setStyleSheet("color: #A6B4B9; font-weight: 600;")
        self.btn_flatpak_enable = QtWidgets.QPushButton("Enable Flatpak Override")
        self.btn_flatpak_enable.setAccessibleName("Enable Flatpak Override")
        self.btn_flatpak_enable.clicked.connect(lambda: self.toggle_flatpak("enable"))
        self.btn_flatpak_disable = QtWidgets.QPushButton("Disable Override")
        self.btn_flatpak_disable.setAccessibleName("Disable Flatpak Override")
        self.btn_flatpak_disable.clicked.connect(lambda: self.toggle_flatpak("disable"))

        fp_layout.addWidget(self.flatpak_status_lbl, stretch=1)
        fp_layout.addWidget(self.btn_flatpak_enable)
        fp_layout.addWidget(self.btn_flatpak_disable)
        layout.addWidget(self.flatpak_group)

        # Fastfetch Kinetic Studio v2 Preset Selector (v21)
        self.fastfetch_group = QtWidgets.QGroupBox("Fastfetch Kinetic Studio v2")
        ff_layout = QtWidgets.QHBoxLayout(self.fastfetch_group)
        ff_lbl = QtWidgets.QLabel("Terminal Telemetry Preset:")
        ff_lbl.setStyleSheet("color: #A6B4B9;")
        self.fastfetch_combo = QtWidgets.QComboBox()
        self.fastfetch_combo.setAccessibleName("Fastfetch Preset Selector")
        self.fastfetch_combo.addItem("Main Studio (Balanced ANSI Logo + Telemetry)", "main")
        self.fastfetch_combo.addItem("Cyber Telemetry (Full GPU/WM/Theme Matrix)", "cyber")
        self.fastfetch_combo.addItem("Minimal Forge (Compact Clean Readout)", "minimal")
        self.btn_fastfetch_apply = QtWidgets.QPushButton("Apply Fastfetch Preset")
        self.btn_fastfetch_apply.setAccessibleName("Apply Fastfetch Preset")
        self.btn_fastfetch_apply.clicked.connect(self.apply_fastfetch_preset)
        ff_layout.addWidget(ff_lbl)
        ff_layout.addWidget(self.fastfetch_combo, stretch=1)
        ff_layout.addWidget(self.btn_fastfetch_apply)
        layout.addWidget(self.fastfetch_group)

        # Live Search & Detected-Only Filter for Ecosystem v4 (25 tools)
        search_row = QtWidgets.QHBoxLayout()
        search_lbl = QtWidgets.QLabel("Filter:")
        search_lbl.setStyleSheet("color: #A6B4B9;")
        self.search_input = QtWidgets.QLineEdit()
        self.search_input.setPlaceholderText("Search 25 ecosystem apps (e.g. neovim, firefox, bat, delta, wofi)…")
        self.search_input.setAccessibleName("Filter Ecosystem Applications")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(lambda _: self.filter_ecosystem_table(self.search_input.text()))
        self.chk_detected_only = QtWidgets.QCheckBox("Show Detected Only")
        self.chk_detected_only.setAccessibleName("Show Detected Ecosystem Applications Only")
        self.chk_detected_only.toggled.connect(lambda _: self.filter_ecosystem_table(self.search_input.text()))
        search_row.addWidget(search_lbl)
        search_row.addWidget(self.search_input, stretch=1)
        search_row.addWidget(self.chk_detected_only)
        layout.addLayout(search_row)

        # Table for ecosystem apps
        self.table = QtWidgets.QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Application", "Status", "Theme Installed", "Deploy", "Revert"])
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setMinimumSectionSize(44)
        self.table.verticalHeader().setDefaultSectionSize(46)
        self.table.setMinimumHeight(210)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, stretch=1)

        scroll.setWidget(container)
        root_layout.addWidget(scroll, stretch=1)

        # Pinned footer action buttons (always visible below table)
        footer = QtWidgets.QWidget()
        btn_row = QtWidgets.QHBoxLayout(footer)
        btn_row.setContentsMargins(20, 10, 20, 14)
        btn_row.setSpacing(8)
        self.btn_apply_all = QtWidgets.QPushButton("Deploy All Detected Themes")
        self.btn_apply_all.setObjectName("applyButton")
        self.btn_apply_all.setMinimumHeight(36)
        self.btn_apply_all.clicked.connect(self.apply_all_detected)

        self.btn_restore_all = QtWidgets.QPushButton("Restore All Backups")
        self.btn_restore_all.setAccessibleName("Restore All Backups")
        self.btn_restore_all.setMinimumHeight(36)
        self.btn_restore_all.clicked.connect(self.restore_all_backups)

        self.btn_repair_drift = QtWidgets.QPushButton("Repair Drifted Configs")
        self.btn_repair_drift.setAccessibleName("Repair Drifted Ecosystem Configs")
        self.btn_repair_drift.setMinimumHeight(36)
        self.btn_repair_drift.clicked.connect(self.repair_ecosystem_drift)

        self.btn_refresh = QtWidgets.QPushButton("Refresh Status")
        self.btn_refresh.setMinimumHeight(36)
        self.btn_refresh.clicked.connect(self.refresh_table)

        btn_row.addWidget(self.btn_apply_all)
        btn_row.addWidget(self.btn_restore_all)
        btn_row.addWidget(self.btn_repair_drift)
        btn_row.addWidget(self.btn_refresh)
        btn_row.addStretch()
        root_layout.addWidget(footer)

        if not defer_refresh:
            self.refresh_table()

    def refresh_theme(self, profile: str = "graphite", accent_hex: str = "#A3FF47") -> None:
        self._active_profile = profile.lower() if profile.lower() in ("graphite", "obsidian") else "graphite"
        pal = noxforge_core.resolve_accent_palette(accent_hex or "#A3FF47", is_obsidian=(self._active_profile == "obsidian"))
        self._active_accent = pal["accent"]

    def apply_fastfetch_preset(self) -> None:
        preset = str(self.fastfetch_combo.currentData() or "main")
        self.run_operation(
            "Applying Fastfetch preset…",
            partial(noxforge_ctl.manage_fastfetch, preset=preset, action="apply"),
            lambda res: self.show_ecosystem_result(
                f"Fastfetch preset applied: {res.get('preset', preset).upper()}",
                sync_fastfetch=False,
            ),
        )

    def filter_ecosystem_table(self, query: str) -> None:
        needle = query.strip().lower()
        detected_only = bool(getattr(self, "chk_detected_only", None) and self.chk_detected_only.isChecked())
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            is_detected = bool(item.data(QtCore.Qt.ItemDataRole.UserRole)) if item else False
            haystack = ((item.text() if item else "") + " " + (item.toolTip() if item else "")).lower()
            hide = (bool(needle) and needle not in haystack) or (detected_only and not is_detected)
            self.table.setRowHidden(row, hide)

    def toggle_flatpak(self, action: str) -> None:
        self.run_operation(
            "Updating Flatpak override…",
            partial(noxforge_ctl.manage_flatpak, action),
            lambda res: self.show_ecosystem_result(f"Flatpak override {action}: {res.get('status')}"),
        )

    def repair_ecosystem_drift(self) -> None:
        self.run_operation(
            "Repairing drifted ecosystem configs…",
            partial(noxforge_ctl.run_repairs, only=["ecosystem-drift"], dry_run=False),
            lambda res: self.show_ecosystem_result(
                f"Ecosystem drift repair: {res.get('status')} ({len(res.get('applied', []))} action(s))"
            ),
        )

    def refresh_table(self, *, sync_fastfetch: bool = True) -> None:
        acc = getattr(self, "_active_accent", "#A3FF47")
        fp_info = noxforge_ctl.manage_flatpak("status") if hasattr(noxforge_ctl, "manage_flatpak") else {"status": "unknown", "enabled": False}
        fp_enabled = bool(fp_info.get("enabled"))
        self.flatpak_status_lbl.setText(
            f"Flatpak GTK/Libadwaita Override: {'● ENABLED (xdg-data/themes + gtk-3.0/4.0)' if fp_enabled else '○ NOT CONFIGURED'}"
        )
        self.flatpak_status_lbl.setStyleSheet(f"color: {acc if fp_enabled else '#A6B4B9'}; font-weight: 600;")

        if sync_fastfetch and hasattr(noxforge_ctl, "manage_fastfetch"):
            try:
                ff_st = noxforge_ctl.manage_fastfetch(action="status")
                ff_idx = self.fastfetch_combo.findData(ff_st.get("preset", "main"))
                if ff_idx >= 0:
                    self.fastfetch_combo.blockSignals(True)
                    self.fastfetch_combo.setCurrentIndex(ff_idx)
                    self.fastfetch_combo.blockSignals(False)
            except Exception:
                pass

        status = noxforge_ctl.ecosystem_status()
        self.table.setRowCount(len(status))
        for row, (app_id, info) in enumerate(status.items()):
            # Col 0: App Name + desc
            name_item = QtWidgets.QTableWidgetItem(f"{info['name']} ({app_id})")
            name_item.setToolTip(info["description"])
            name_item.setData(QtCore.Qt.ItemDataRole.UserRole, bool(info["detected"]))
            self.table.setItem(row, 0, name_item)

            # Col 1: Detected
            det_str = "● Detected" if info["detected"] else "○ Not Found"
            det_item = QtWidgets.QTableWidgetItem(det_str)
            det_item.setForeground(QtGui.QBrush(QtGui.QColor(acc if info["detected"] else "#748289")))
            det_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 1, det_item)

            # Col 2: Installed + Sync state
            synced_prof = info.get("syncedProfile")
            if info["installed"]:
                inst_str = f"✓ Synced ({synced_prof.capitalize()})" if synced_prof else "✓ Synced"
            else:
                inst_str = "○ Not Deployed"
            inst_item = QtWidgets.QTableWidgetItem(inst_str)
            inst_item.setForeground(QtGui.QBrush(QtGui.QColor("#22D3EE" if info["installed"] else "#748289")))
            inst_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 2, inst_item)

            # Col 3: Deploy Action button (centered inside cell with generous vertical room)
            deploy_cell = QtWidgets.QWidget()
            deploy_cell.setStyleSheet("background: transparent;")
            deploy_lay = QtWidgets.QHBoxLayout(deploy_cell)
            deploy_lay.setContentsMargins(6, 5, 6, 5)
            action_btn = QtWidgets.QPushButton("Re-sync" if info["installed"] else "Deploy")
            action_btn.setProperty("class", "tableBtn")
            action_btn.setAccessibleName(f"Deploy Theme to {info['name']}")
            action_btn.setToolTip(f"Deploy NoxForge theme to {info['name']} ({app_id})")
            action_btn.clicked.connect(lambda _, a=app_id: self.apply_app(a))
            deploy_lay.addWidget(action_btn)
            self.table.setCellWidget(row, 3, deploy_cell)

            # Col 4: Restore Backup vs Remove Theme button
            restore_cell = QtWidgets.QWidget()
            restore_cell.setStyleSheet("background: transparent;")
            restore_lay = QtWidgets.QHBoxLayout(restore_cell)
            restore_lay.setContentsMargins(6, 5, 6, 5)
            has_orig = bool(info.get("hasOriginalBackup"))
            revert_label = "Restore Backup" if has_orig else "Remove Theme"
            revert_tip = (
                f"Restore original .noxforge.bak backup for {info['name']} ({app_id})"
                if has_orig
                else f"Remove NoxForge-created theme files for {info['name']} ({app_id})"
            )
            restore_btn = QtWidgets.QPushButton(revert_label)
            restore_btn.setProperty("class", "tableBtn")
            restore_btn.setAccessibleName(f"{revert_label} for {info['name']}")
            restore_btn.setToolTip(revert_tip)
            restore_btn.setEnabled(bool(info.get("hasBackup") or info.get("installed")))
            restore_btn.clicked.connect(lambda _, a=app_id: self.restore_app(a))
            restore_lay.addWidget(restore_btn)
            self.table.setCellWidget(row, 4, restore_cell)
        self.filter_ecosystem_table(self.search_input.text() if hasattr(self, "search_input") else "")

    def show_ecosystem_result(self, message: str, *, sync_fastfetch: bool = True) -> None:
        self.refresh_table(sync_fastfetch=sync_fastfetch)
        self.statusChanged.emit(message)

    def apply_app(self, app_id: str) -> None:
        def done(res: dict[str, Any]) -> None:
            if res.get("errors"):
                message = f"Error deploying to {app_id}: {res['errors'].get(app_id)}"
            elif app_id in res.get("applied", []):
                message = f"Successfully deployed theme to {app_id}!"
            else:
                message = f"Skipped {app_id} (target configuration not detected)."
            self.show_ecosystem_result(message)

        self.run_operation(f"Deploying theme to {app_id}…", partial(noxforge_ctl.ecosystem_apply, [app_id]), done)

    def restore_app(self, app_id: str) -> None:
        def done(res: dict[str, Any]) -> None:
            if res.get("errors"):
                message = f"Error restoring {app_id}: {res['errors'].get(app_id)}"
            elif app_id in res.get("restored", []):
                message = f"Restored original configuration for {app_id}."
            else:
                message = f"No backup to restore for {app_id}."
            self.show_ecosystem_result(message)

        self.run_operation(f"Restoring {app_id}…", partial(noxforge_ctl.ecosystem_restore, [app_id]), done)

    def apply_all_detected(self) -> None:
        self.run_operation(
            "Deploying ecosystem themes…", noxforge_ctl.ecosystem_apply,
            lambda res: self.show_ecosystem_result(
                f"Ecosystem themes applied: {len(res.get('applied', []))} applications updated."
            ),
        )

    def restore_all_backups(self) -> None:
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            reply = QtWidgets.QMessageBox.question(
                self,
                "Restore All Ecosystem Backups",
                "Restore original .noxforge.bak backups and remove NoxForge-created theme files across all tracked apps?",
                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                QtWidgets.QMessageBox.StandardButton.No,
            )
            if reply != QtWidgets.QMessageBox.StandardButton.Yes:
                return
        self.run_operation(
            "Restoring ecosystem backups…", noxforge_ctl.ecosystem_restore,
            lambda res: self.show_ecosystem_result(f"Restored backups for {len(res.get('restored', []))} applications."),
        )
