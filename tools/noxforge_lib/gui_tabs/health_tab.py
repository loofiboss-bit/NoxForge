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

from .runtime import ROOT, SCRIPT_DIR, noxforge_core, noxforge_ctl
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
        self._active_profile = "graphite"
        self._active_accent = "#A3FF47"
        self._last_report: dict[str, Any] | None = None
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

        header = QtWidgets.QLabel("NoxForge System Health & Ecosystem Status")
        header.setStyleSheet("font-size: 15px; font-weight: bold; color: #E8F0F2;")
        layout.addWidget(header)

        # Visual Health Summary Badges (compact 2-column / 5-column responsive grid; never clips at 880x640)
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
        self._all_badges = (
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
        )
        for idx, b in enumerate(self._all_badges):
            b.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            b.setWordWrap(True)
            b.setMinimumWidth(0)
            b.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Preferred)
            b.setStyleSheet(
                "background-color: #141E25; border: 1px solid #2F414B; border-radius: 5px; "
                "padding: 6px 8px; font-size: 11px; font-weight: 700; color: #A6B4B9;"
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
        btn_row.setSpacing(8)
        self.btn_refresh = QtWidgets.QPushButton("Run Health Check")
        self.btn_refresh.setAccessibleName("Run Health Check (Doctor)")
        self.btn_refresh.setToolTip("Run read-only NoxForge Doctor Schema 15 diagnostics")
        self.btn_refresh.clicked.connect(self.run_doctor)
        self.btn_preview_repair = QtWidgets.QPushButton("Preview Repair")
        self.btn_preview_repair.setAccessibleName("Preview Safe Repair Dry-Run")
        self.btn_preview_repair.setToolTip("Preview safe reversible Doctor remediations without modifying files (dry-run)")
        self.btn_preview_repair.clicked.connect(lambda: self.run_safe_repair(dry_run=True))
        self.btn_safe_repair = QtWidgets.QPushButton("1-Click Safe Repair")
        self.btn_safe_repair.setAccessibleName("Run 1-Click Safe Repair")
        self.btn_safe_repair.setToolTip(
            "Execute targeted, reversible fixes flagged by Doctor (GTK @import order, ecosystem drift, Flatpak, cache) with .noxforge.bak backups."
        )
        self.btn_safe_repair.clicked.connect(lambda: self.run_safe_repair(dry_run=False))
        self.btn_copy_report = QtWidgets.QPushButton("Copy Report")
        self.btn_copy_report.setAccessibleName("Copy Diagnostics Report")
        self.btn_copy_report.setToolTip("Copy diagnostic report to clipboard")
        self.btn_copy_report.clicked.connect(self.copy_report_to_clipboard)
        self.btn_sync = QtWidgets.QPushButton("Sync && Remediate Desktop")
        self.btn_sync.setAccessibleName("Synchronize and Remediate Desktop")
        self.btn_sync.setToolTip(
            "Re-synchronize all active desktop surfaces (KDE colors, Plasma style, KWin, GTK 3/4, Konsole, and tracked Ecosystem apps) to your active profile."
        )
        self.btn_sync.setObjectName("applyButton")
        self.btn_sync.clicked.connect(self.align_desktop)

        btn_row.addWidget(self.btn_refresh)
        btn_row.addWidget(self.btn_preview_repair)
        btn_row.addWidget(self.btn_safe_repair)
        btn_row.addWidget(self.btn_copy_report)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_sync)
        layout.addLayout(btn_row)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

        self.doctor_requested = False

    def refresh_theme(self, profile: str = "graphite", accent_hex: str = "#A3FF47") -> None:
        self._active_profile = profile.lower() if profile.lower() in ("graphite", "obsidian") else "graphite"
        pal = noxforge_core.resolve_accent_palette(accent_hex or "#A3FF47", is_obsidian=(self._active_profile == "obsidian"))
        self._active_accent = pal["accent"]
        if self._last_report is not None:
            self._update_health_badges(self._last_report)
        else:
            neutral_bg = "#0A0F13" if self._active_profile == "obsidian" else "#141E25"
            for b in self._all_badges:
                b.setStyleSheet(
                    f"background-color: {neutral_bg}; border: 1px solid #2F414B; border-radius: 5px; "
                    "padding: 6px 8px; font-size: 11px; font-weight: 700; color: #A6B4B9;"
                )

    def _style_health_badge(self, badge: QtWidgets.QLabel, text: str, ok: bool, tooltip: str = "") -> None:
        is_obs = getattr(self, "_active_profile", "graphite") == "obsidian"
        pal = noxforge_core.resolve_accent_palette(getattr(self, "_active_accent", "#A3FF47"), is_obsidian=is_obs)
        color = pal["accent"] if ok else "#FBBF24"
        bg = pal["surfaceSelected"] if ok else ("#1C1508" if is_obs else "#261D0E")
        badge.setText(text)
        if tooltip:
            badge.setToolTip(tooltip)
        badge.setStyleSheet(
            f"background-color: {bg}; border: 1px solid {color}; border-radius: 5px; "
            f"padding: 6px 8px; font-size: 11px; font-weight: 700; color: {color};"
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
        self._last_report = data
        eco = data.get("ecosystem", {})
        flatpak = eco.get("flatpakThemesOverride", "ok")
        palette_sync = data.get("paletteSynchronization", {}).get("status", "synchronized")
        gtk_chain = data.get("gtkChainStatus", {}).get("status", "ok")
        core_status = data.get("noxforgeCoreStatus", "ok")
        eco_state = data.get("ecosystemState", {})

        self._style_health_badge(
            self.badge_core,
            f"● Core: {core_status.upper()}",
            core_status == "ok",
            "Shared noxforge_core.py library availability.",
        )
        self._style_health_badge(
            self.badge_palette,
            f"● Palette: {palette_sync.upper()}",
            palette_sync != "desynchronized",
            "Checks whether active KDE color scheme, Plasma style, KWin, and decoration share one Graphite/Obsidian palette.",
        )
        self._style_health_badge(
            self.badge_gtk,
            f"● GTK/Adw: {gtk_chain.upper()}",
            gtk_chain == "ok",
            "GTK 3/4 and Libadwaita @import + @define-color synchronization status.",
        )
        self._style_health_badge(
            self.badge_flatpak,
            f"● Flatpak: {flatpak.upper()}",
            flatpak in ("ok", "configured"),
            "Read-only Flatpak global theme override status (optional; configure on Ecosystem tab).",
        )
        self._style_health_badge(
            self.badge_eco,
            "● Ecosystem: REVERSIBLE",
            bool(eco_state.get("reversible", True)),
            "Tracks whether deployed Ecosystem v4 app configs have atomic backup/restore state.",
        )
        union_info = data.get("unionStyleStatus", {})
        union_cov = data.get("unionStyleCoverage", {})
        union_ok = union_info.get("status") == "ok" and union_cov.get("status", "ok") == "ok"
        union_mode = union_info.get("mode", "hybrid").upper()
        self._style_health_badge(
            self.badge_union,
            f"● Union 6.8.4: {union_mode}",
            union_ok,
            "Plasma 6.8.4 Union 16-module + RTL CSS readiness and active Hybrid/Full mode.",
        )
        kdec_info = data.get("kdecoration3Status", {})
        kdec_ok = kdec_info.get("status", "ok") in ("ok", "aurorae-fallback")
        self._style_health_badge(
            self.badge_kdec3,
            f"● Decoration: {str(kdec_info.get('mode', 'aurorae')).upper()}",
            kdec_ok,
            "Active window decoration engine (native C++20 KDecoration3 or Aurorae v2 fallback).",
        )
        plasmoid_info = data.get("plasmoidStatus", {})
        plasmoid_ok = plasmoid_info.get("status", "ok") in ("ok", "absent")
        self._style_health_badge(
            self.badge_plasmoid,
            f"● Plasmoid: {'READY' if plasmoid_info.get('installed') else 'OPT-IN'}",
            plasmoid_ok,
            "Opt-in Plasma 6 Panel-Plasmoid status (OPT-IN means available to add manually; never auto-added to panels).",
        )
        wayland_info = data.get("waylandCompositor", {})
        wayland_ok = bool(wayland_info.get("waylandNative", True))
        self._style_health_badge(
            self.badge_wayland,
            f"● Wayland 6.8: {'OK' if wayland_ok else 'CHECK'}",
            wayland_ok,
            "Wayland compositor session check (CHECK appears on non-Wayland or offscreen sessions).",
        )
        icon_matrix = data.get("iconLevelMatrix", {})
        icons_ok = icon_matrix.get("status") == "ok"
        self._style_health_badge(
            self.badge_icons,
            f"● Icons: {'VERIFIED' if icons_ok else 'CHECK'}",
            icons_ok,
            "Verifies Duotone scalable icons, multi-level status ladders, and Plasma icon sheets.",
        )

    def copy_report_to_clipboard(self) -> None:
        text = self.info_text.toPlainText().strip()
        if not text:
            self.statusChanged.emit("No diagnostics report to copy yet.")
            return
        clipboard = QtWidgets.QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
            self.statusChanged.emit("Diagnostic report copied to clipboard.")

    @staticmethod
    def _format_doctor_report(data: dict[str, Any]) -> str:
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
        issues = data.get("issues", [])
        actionable_issues = [i for i in issues if str(i.get("severity", "")).lower() != "info"]
        info_notes = [i for i in issues if str(i.get("severity", "")).lower() == "info"]

        sheets_info = icon_matrix.get("plasmaIconSheets", {})
        sheets_count = sheets_info.get("standard", 0) if isinstance(sheets_info, dict) else sheets_info

        lines = [
            "=== NOXFORGE DOCTOR REPORT ===",
            f"Schema Version: {data.get('schemaVersion', 15)}",
            f"Status: {status.upper()} (actionable issues: {len(actionable_issues)}, notes: {len(info_notes)})",
            f"Edition: {edition}",
            f"Package Version: {data.get('packageVersion') or 'local / source'}",
            f"Core Library: {core_status.upper()}",
            f"Palette Synchronization: {palette_sync.upper()}",
            (
                f"Kinetic Icon Matrix: {icon_matrix.get('status', 'unknown').upper()} "
                f"(Battery {icon_matrix.get('batteryLevels', 0)}, "
                f"Wi-Fi {icon_matrix.get('wifiLevels', 0)}, "
                f"Sheets {sheets_count})"
            ),
            f"Union Style Engine 6.8: {union_info.get('status', 'ok').upper()} ({union_mode})",
            f"Wayland Compositor: {wayland_info.get('targetPlasma', '>=6.8')} ({wayland_info.get('sessionType', 'wayland')})",
            f"GTK 3/4 & Libadwaita: {gtk_chain.upper()}",
            f"Flatpak Themes Override: {flatpak}",
        ]
        if "qtStyleLoadable" in data:
            lines.append(f"Qt 6 Native Style: {data['qtStyleLoadable'].get('status', 'unknown').upper()}")
        if "kwinBlurStatus" in data:
            lines.append(f"KWin Blur Status: {data['kwinBlurStatus'].get('status', 'unknown').upper()}")
        if "dayNightTimerStatus" in data:
            lines.append(f"Day/Night Timer: {data['dayNightTimerStatus'].get('status', 'unknown').upper()}")
        if "kdecoration3Status" in data:
            kd = data["kdecoration3Status"]
            lines.append(f"KDecoration3 Engine: {kd.get('status', 'unknown').upper()} (mode={kd.get('mode')})")
        if "unionStyleCoverage" in data:
            uc = data["unionStyleCoverage"]
            lines.append(
                f"Union 6.8.4 Coverage: {uc.get('status', 'unknown').upper()} "
                f"({uc.get('modulesExpected', 16)} modules, RTL={len(uc.get('rtlVariantsFound', []))}/2)"
            )
        if "plasmoidStatus" in data:
            ps = data["plasmoidStatus"]
            lines.append(
                f"Panel-Plasmoid: {ps.get('status', 'unknown').upper()} "
                f"(backend={'yes' if ps.get('backendAvailable') else 'no'})"
            )

        remediations = data.get("remediations", [])
        lines.append(f"Safe Auto-Repairs Ready: {sum(1 for r in remediations if r.get('safeAutoFix'))}")
        for rem in remediations:
            lines.append(f"  * [{rem.get('id')}] {rem.get('title')}")
        lines.append(f"Missing Components: {len(missing)}")
        for item in missing:
            lines.append(f"  - {item}")
        if actionable_issues:
            lines.append("\nActionable Issues:")
            for issue in actionable_issues:
                sev = str(issue.get("severity", "warning")).upper()
                lines.append(f"  ! [{sev}] {issue.get('message', issue.get('code', 'unknown'))}")
        if info_notes:
            lines.append("\nInformational Notes (Non-Blocking):")
            for note in info_notes:
                lines.append(f"  i {note.get('message', note.get('code', 'info'))}")
        return "\n".join(lines) + "\n"

    def show_doctor_report(self, data: dict[str, Any]) -> None:
        self._update_health_badges(data)
        self.info_text.setPlainText(self._format_doctor_report(data))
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
                return res, None, None, report
            cur = noxforge_ctl.get_current_status()
            prof = cur.get("profile", "graphite")
            if prof not in ("graphite", "obsidian"):
                prof = "graphite"
            acc = cur.get("accentHex", "#A3FF47")
            try:
                refreshed = self.read_doctor_report()
            except Exception:
                refreshed = report
            return res, prof, acc, refreshed

        def done(payload: tuple[dict[str, Any], str | None, str | None, dict[str, Any] | None]) -> None:
            res, prof, acc, refreshed = payload
            status = res.get("status", "clean")
            applied = res.get("applied", [])
            failed = res.get("failed", [])
            mode_label = "DRY-RUN PREVIEW" if dry_run else status.upper()
            lines = [f"=== NOXFORGE SAFE REPAIR ({mode_label}) ==="]
            if not applied and not failed:
                lines.append("No safe auto-repairs needed — system is already clean.")
            for item in applied:
                lines.append(f"  - [{item.get('id')}] {item.get('status')}: {item.get('title', '')}")
            for item in failed:
                lines.append(f"  ! [{item.get('id')}] FAILED: {item.get('error', '')}")
            if not dry_run and prof is not None and acc is not None:
                self.themeChanged.emit(prof, acc)
            if refreshed is not None:
                self.doctor_requested = True
                self._update_health_badges(refreshed)
                lines.append("")
                lines.append(self._format_doctor_report(refreshed).rstrip())
            self.info_text.setPlainText("\n".join(lines) + "\n")
            self.statusChanged.emit(f"Repair {status}: {len(applied)} applied, {len(failed)} failed.")

        def on_error(error: str) -> None:
            message = f"Safe repair failed: {error}"
            self.info_text.setPlainText(message)
            self.statusChanged.emit(message)
            if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
                QtWidgets.QMessageBox.warning(self, "Safe Repair Error", message)

        label = "Previewing safe repairs…" if dry_run else "Applying safe repairs…"
        self.run_operation(label, work, done, on_error)
