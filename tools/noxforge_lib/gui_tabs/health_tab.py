"""System Health, Diagnostics, and Doctor Schema tab."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from PySide6 import QtCore, QtWidgets

from .runtime import ROOT, SCRIPT_DIR, noxforge_ctl
from .workers import OperationRunner, OperationTab


class HealthTab(OperationTab):
    themeChanged = QtCore.Signal(str, str)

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
        layout.setSpacing(14)

        header = QtWidgets.QLabel("NoxForge System Health && Ecosystem Status")
        header.setStyleSheet("font-size: 15px; font-weight: bold; color: #E8F0F2;")
        layout.addWidget(header)

        # Visual Health Summary Badges (responsive 2x5 grid)
        self.badges_grid = QtWidgets.QGridLayout()
        self.badges_grid.setSpacing(8)
        self.badge_core = QtWidgets.QLabel("Core: Checking")
        self.badge_palette = QtWidgets.QLabel("Palette: Checking")
        self.badge_gtk = QtWidgets.QLabel("GTK/Libadwaita: Checking")
        self.badge_flatpak = QtWidgets.QLabel("Flatpak: Checking")
        self.badge_eco = QtWidgets.QLabel("Ecosystem: Checking")
        self.badge_union = QtWidgets.QLabel("Union 6.8.4: Checking")
        self.badge_kdec3 = QtWidgets.QLabel("KDecoration3: Checking")
        self.badge_plasmoid = QtWidgets.QLabel("Plasmoid: Checking")
        self.badge_wayland = QtWidgets.QLabel("Wayland 6.8: Checking")
        self.badge_icons = QtWidgets.QLabel("Icons: Checking")
        for idx, b in enumerate((
            self.badge_core,
            self.badge_palette,
            self.badge_gtk,
            self.badge_flatpak,
            self.badge_eco,
            self.badge_union,
            self.badge_kdec3,
            self.badge_plasmoid,
            self.badge_wayland,
            self.badge_icons,
        )):
            b.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            b.setStyleSheet(
                "background-color: #141E25; border: 1px solid #2F414B; border-radius: 5px; "
                "padding: 6px 10px; font-size: 11px; font-weight: 700; color: #A6B4B9;"
            )
            self.badges_grid.addWidget(b, idx // 5, idx % 5)
        for col in range(5):
            self.badges_grid.setColumnStretch(col, 1)
        layout.addLayout(self.badges_grid)

        self.info_text = QtWidgets.QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMinimumHeight(240)
        layout.addWidget(self.info_text)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_refresh = QtWidgets.QPushButton("Run Health Check (Doctor)")
        self.btn_refresh.clicked.connect(self.run_doctor)
        self.btn_preview_repair = QtWidgets.QPushButton("Preview Repair (Dry-Run)")
        self.btn_preview_repair.setAccessibleName("Preview Safe Repair Dry-Run")
        self.btn_preview_repair.clicked.connect(lambda: self.run_safe_repair(dry_run=True))
        self.btn_safe_repair = QtWidgets.QPushButton("1-Click Safe Repair")
        self.btn_safe_repair.setAccessibleName("Run 1-Click Safe Repair")
        self.btn_safe_repair.clicked.connect(lambda: self.run_safe_repair(dry_run=False))
        self.btn_sync = QtWidgets.QPushButton("Synchronize && Remediate Desktop")
        self.btn_sync.setObjectName("applyButton")
        self.btn_sync.clicked.connect(self.align_desktop)

        btn_row.addWidget(self.btn_refresh)
        btn_row.addWidget(self.btn_preview_repair)
        btn_row.addWidget(self.btn_safe_repair)
        btn_row.addWidget(self.btn_sync)
        layout.addLayout(btn_row)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

        self.doctor_requested = False

    @staticmethod
    def _style_health_badge(badge: QtWidgets.QLabel, text: str, ok: bool) -> None:
        color = "#A3FF47" if ok else "#FBBF24"
        bg = "#192D1E" if ok else "#261D0E"
        badge.setText(text)
        badge.setStyleSheet(
            f"background-color: {bg}; border: 1px solid {color}; border-radius: 5px; "
            f"padding: 6px 10px; font-size: 11px; font-weight: 700; color: {color};"
        )

    @staticmethod
    def read_doctor_report() -> dict[str, Any]:
        doctor_candidates = [
            ROOT / "tools/noxforge-doctor",
            SCRIPT_DIR / "noxforge-doctor",
            Path(shutil.which("noxforge-doctor") or "/usr/bin/noxforge-doctor"),
            Path.home() / ".local/bin/noxforge-doctor",
            Path("/usr/bin/noxforge-doctor"),
        ]
        tool_doctor = next((p for p in doctor_candidates if p.is_file()), None)
        if tool_doctor is None:
            raise FileNotFoundError("Could not find noxforge-doctor utility.")
        try:
            result = subprocess.run(
                [sys.executable, str(tool_doctor), "--json"],
                capture_output=True, text=True, check=False, timeout=15,
            )
        except subprocess.TimeoutExpired as err:
            raise RuntimeError("Health check timed out after 15 seconds.") from err
        # Doctor returns 1 with a valid JSON report when it detects issues.
        if result.returncode not in (0, 1) or not result.stdout:
            raise RuntimeError(result.stderr.strip() or f"Doctor exited with status {result.returncode}.")
        data = json.loads(result.stdout)
        if not isinstance(data, dict):
            raise ValueError("Doctor returned an invalid JSON report.")
        return data

    def run_doctor(self) -> None:
        if self.run_operation(
            "Running Doctor…", self.read_doctor_report, self.show_doctor_report, self.show_doctor_error,
        ):
            self.doctor_requested = True
            self.info_text.setPlainText("Running NoxForge Doctor…")

    def show_doctor_error(self, error: str) -> None:
        message = f"Could not execute noxforge-doctor: {error}"
        self.info_text.setPlainText(message)
        self.statusChanged.emit(message)

    def _update_health_badges(self, data: dict[str, Any]) -> None:
        eco = data.get("ecosystem", {})
        flatpak = eco.get("flatpakThemesOverride", "ok")
        palette_sync = data.get("paletteSynchronization", {}).get("status", "synchronized")
        gtk_chain = data.get("gtkChainStatus", {}).get("status", "ok")
        core_status = data.get("noxforgeCoreStatus", "ok")
        eco_state = data.get("ecosystemState", {})

        self._style_health_badge(self.badge_core, f"● Core: {core_status.upper()}", core_status == "ok")
        self._style_health_badge(self.badge_palette, f"● Palette: {palette_sync.upper()}", palette_sync != "desynchronized")
        self._style_health_badge(self.badge_gtk, f"● GTK/Adw: {gtk_chain.upper()}", gtk_chain == "ok")
        self._style_health_badge(self.badge_flatpak, f"● Flatpak: {flatpak.upper()}", flatpak in ("ok", "configured"))
        self._style_health_badge(self.badge_eco, "● Ecosystem: REVERSIBLE", bool(eco_state.get("reversible", True)))
        union_info = data.get("unionStyleStatus", {})
        union_cov = data.get("unionStyleCoverage", {})
        union_ok = union_info.get("status") == "ok" and union_cov.get("status", "ok") == "ok"
        union_mode = union_info.get("mode", "hybrid").upper()
        self._style_health_badge(self.badge_union, f"● Union 6.8.4: {union_mode}", union_ok)
        kdec_info = data.get("kdecoration3Status", {})
        kdec_ok = kdec_info.get("status", "ok") in ("ok", "aurorae-fallback")
        self._style_health_badge(
            self.badge_kdec3,
            f"● KDec3: {str(kdec_info.get('mode', 'aurorae')).upper()}",
            kdec_ok,
        )
        plasmoid_info = data.get("plasmoidStatus", {})
        plasmoid_ok = plasmoid_info.get("status", "ok") in ("ok", "absent")
        self._style_health_badge(
            self.badge_plasmoid,
            f"● Plasmoid: {'READY' if plasmoid_info.get('installed') else 'OPT-IN'}",
            plasmoid_ok,
        )
        wayland_info = data.get("waylandCompositor", {})
        wayland_ok = bool(wayland_info.get("waylandNative", True))
        self._style_health_badge(self.badge_wayland, f"● Wayland 6.8: {'OK' if wayland_ok else 'CHECK'}", wayland_ok)
        icon_matrix = data.get("iconLevelMatrix", {})
        icons_ok = icon_matrix.get("status") == "ok"
        self._style_health_badge(self.badge_icons, f"● Icons: {'Verified' if icons_ok else 'CHECK'}", icons_ok)

    def show_doctor_report(self, data: dict[str, Any]) -> None:
        self._update_health_badges(data)
        status = data.get("status", "ok")
        missing = data.get("missing", [])
        edition = data.get("edition", {}).get("kind", "complete-system")
        eco = data.get("ecosystem", {})
        flatpak = eco.get("flatpakThemesOverride", "ok")
        palette_sync = data.get("paletteSynchronization", {}).get("status", "synchronized")
        gtk_chain = data.get("gtkChainStatus", {}).get("status", "ok")
        core_status = data.get("noxforgeCoreStatus", "ok")
        union_info = data.get("unionStyleStatus", {})
        union_mode = union_info.get("mode", "hybrid").upper()
        wayland_info = data.get("waylandCompositor", {})
        icon_matrix = data.get("iconLevelMatrix", {})

        text = "=== NOXFORGE DOCTOR REPORT ===\n"
        text += f"Schema Version: {data.get('schemaVersion', 15)}\n"
        text += f"Status: {status.upper()}\n"
        text += f"Edition: {edition}\n"
        text += f"Package Version: {data.get('packageVersion') or 'local / source'}\n"
        text += f"Core Library (noxforge_core.py): {core_status.upper()}\n"
        text += f"Palette Synchronization: {palette_sync.upper()}\n"
        sheets_info = icon_matrix.get("plasmaIconSheets", {})
        sheets_count = sheets_info.get("standard", 0) if isinstance(sheets_info, dict) else sheets_info
        text += (
            f"Kinetic Icon Matrix: {icon_matrix.get('status', 'unknown').upper()} "
            f"(Battery {icon_matrix.get('batteryLevels', 0)}, "
            f"Wi-Fi {icon_matrix.get('wifiLevels', 0)}, "
            f"Sheets {sheets_count})\n"
        )
        text += f"Union Style Engine (Plasma 6.8): {union_info.get('status', 'ok').upper()} ({union_mode})\n"
        text += f"Wayland Compositor Target: {wayland_info.get('targetPlasma', '>=6.8')} ({wayland_info.get('sessionType', 'wayland')})\n"
        text += f"GTK 3/4 & Libadwaita Chain: {gtk_chain.upper()}\n"
        text += f"Flatpak Themes Override: {flatpak}\n"
        if "qtStyleLoadable" in data:
            text += f"Qt 6 Native Style Loadable: {data['qtStyleLoadable'].get('status', 'unknown').upper()}\n"
        if "kwinBlurStatus" in data:
            text += f"KWin Blur Status: {data['kwinBlurStatus'].get('status', 'unknown').upper()}\n"
        if "dayNightTimerStatus" in data:
            text += f"Day/Night Timer: {data['dayNightTimerStatus'].get('status', 'unknown').upper()}\n"
        if "kdecoration3Status" in data:
            kd = data["kdecoration3Status"]
            text += f"KDecoration3 Engine: {kd.get('status', 'unknown').upper()} (mode={kd.get('mode')})\n"
        if "unionStyleCoverage" in data:
            uc = data["unionStyleCoverage"]
            text += f"Union 6.8.4 Coverage: {uc.get('status', 'unknown').upper()} ({uc.get('modulesExpected', 16)} modules, RTL={len(uc.get('rtlVariantsFound', []))}/2)\n"
        if "plasmoidStatus" in data:
            ps = data["plasmoidStatus"]
            text += f"Panel-Plasmoid: {ps.get('status', 'unknown').upper()} (backend={'yes' if ps.get('backendAvailable') else 'no'})\n"
        remediations = data.get("remediations", [])
        text += f"Safe Auto-Repairs Available: {sum(1 for r in remediations if r.get('safeAutoFix'))}\n"
        for rem in remediations:
            text += f"  * [{rem.get('id')}] {rem.get('title')}\n"
        text += f"Missing Components: {len(missing)}\n"
        if missing:
            text += "  - " + "\n  - ".join(missing) + "\n"
        self.info_text.setPlainText(text)
        self.statusChanged.emit("Health check completed.")

    def align_desktop(self) -> None:
        def work() -> tuple[str, str, dict[str, Any] | str]:
            profile = noxforge_ctl.get_current_status().get("profile", "graphite")
            if profile not in ("graphite", "obsidian"):
                profile = "graphite"
            noxforge_ctl.sync_desktop(profile)
            accent = noxforge_ctl.get_current_status().get("accentHex", "#A3FF47")
            try:
                return profile, accent, self.read_doctor_report()
            except Exception as err:
                return profile, accent, str(err)

        def done(result: tuple[str, str, dict[str, Any] | str]) -> None:
            profile, accent, report = result
            self.themeChanged.emit(profile, accent)
            self.doctor_requested = True
            if isinstance(report, str):
                self.show_doctor_error(report)
            else:
                self.show_doctor_report(report)
                self.statusChanged.emit(f"Desktop successfully synchronized to {profile.upper()}!")

        self.run_operation("Synchronizing desktop…", work, done)

    def run_safe_repair(self, *, dry_run: bool = False) -> None:
        def work() -> tuple[dict[str, Any], str | None, str | None, dict[str, Any] | None]:
            report = self.read_doctor_report()
            res = noxforge_ctl.run_repairs(doctor_report=report, dry_run=dry_run)
            if dry_run:
                return res, None, None, None
            cur = noxforge_ctl.get_current_status()
            prof = cur.get("profile", "graphite")
            if prof not in ("graphite", "obsidian"):
                prof = "graphite"
            acc = cur.get("accentHex", "#A3FF47")
            try:
                refreshed = self.read_doctor_report()
            except Exception:
                refreshed = None
            return res, prof, acc, refreshed

        def done(payload: tuple[dict[str, Any], str | None, str | None, dict[str, Any] | None]) -> None:
            res, prof, acc, refreshed = payload
            status = res.get("status", "clean")
            applied = res.get("applied", [])
            failed = res.get("failed", [])
            lines = [f"=== NOXFORGE SAFE REPAIR ({status.upper()}) ==="]
            if not applied and not failed:
                lines.append("No safe auto-repairs needed.")
            for item in applied:
                lines.append(f"  - [{item.get('id')}] {item.get('status')}: {item.get('title', '')}")
            for item in failed:
                lines.append(f"  ! [{item.get('id')}] FAILED: {item.get('error', '')}")
            if not dry_run and prof is not None and acc is not None:
                self.themeChanged.emit(prof, acc)
            if refreshed is not None:
                self.doctor_requested = True
                self._update_health_badges(refreshed)
                lines.append(f"\nPost-repair Doctor Status: {str(refreshed.get('status', 'ok')).upper()}")
            self.info_text.setPlainText("\n".join(lines))
            self.statusChanged.emit(f"Repair {status}: {len(applied)} applied, {len(failed)} failed.")

        def on_error(error: str) -> None:
            message = f"Safe repair failed: {error}"
            self.info_text.setPlainText(message)
            self.statusChanged.emit(message)
            if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
                QtWidgets.QMessageBox.warning(self, "Safe Repair Error", message)

        label = "Previewing safe repairs…" if dry_run else "Applying safe repairs…"
        self.run_operation(label, work, done, on_error)
