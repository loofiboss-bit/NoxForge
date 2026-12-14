#!/usr/bin/env python3
"""Headless GUI tests for NoxForge Control Center and Accessibility Tab."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from pathlib import Path
import unittest
from unittest.mock import patch

# Ensure headless offscreen platform for Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import importlib.util

HAVE_PYSIDE6 = bool(importlib.util.find_spec("PySide6"))
if HAVE_PYSIDE6:
    from PySide6 import QtCore, QtTest, QtWidgets  # noqa: E402
    from tools import control_center, opacity_gui  # noqa: E402


@unittest.skipUnless(HAVE_PYSIDE6, "PySide6 not installed in environment")
class TestControlCenterGUI(unittest.TestCase):
    """Test suite for the unified tabbed Control Center GUI."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(["test"])

    def test_window_tabs_instantiation(self) -> None:
        """ControlCenterWindow must instantiate 5 functional tabs."""
        win = control_center.ControlCenterWindow()
        self.assertEqual(win.tabs.count(), 5)
        self.assertIn("Profile", win.tabs.tabText(0))
        self.assertIn("Transparency", win.tabs.tabText(1))
        self.assertIn("Accessibility", win.tabs.tabText(2))
        self.assertIn("Health", win.tabs.tabText(3))
        self.assertIn("Ecosystem", win.tabs.tabText(4))
        win.close()

    def test_initial_tab_navigation(self) -> None:
        """Initial tab selection must activate the requested tab index."""
        win_profile = control_center.ControlCenterWindow(initial_tab="profile")
        self.assertEqual(win_profile.tabs.currentIndex(), 0)
        win_profile.close()

        win_opacity = control_center.ControlCenterWindow(initial_tab="opacity")
        self.assertEqual(win_opacity.tabs.currentIndex(), 1)
        win_opacity.close()

        win_a11y = control_center.ControlCenterWindow(initial_tab="a11y")
        self.assertEqual(win_a11y.tabs.currentIndex(), 2)
        win_a11y.close()

        with patch.object(control_center.HealthTab, "read_doctor_report", return_value={"status": "ok"}):
            win_health = control_center.ControlCenterWindow(initial_tab="health")
            self.assertEqual(win_health.tabs.currentIndex(), 3)
            self.wait_until(lambda: win_health.operations.worker is None)
            win_health.close()

        win_eco = control_center.ControlCenterWindow(initial_tab="ecosystem")
        self.assertEqual(win_eco.tabs.currentIndex(), 4)
        win_eco.close()

    def test_profile_accent_tab_setup_button(self) -> None:
        """ProfileAccentTab has working 1-click full setup button and profile buttons."""
        tab = control_center.ProfileAccentTab()
        self.assertTrue(hasattr(tab, "setup_full_btn"))
        self.assertTrue(tab.setup_full_btn.isEnabled())
        self.assertTrue(tab.btn_graphite.isEnabled())
        self.assertTrue(tab.btn_obsidian.isEnabled())
        self.assertEqual(tab.test_box.accessibleName(), "Kinetic Motion Test Input")
        self.assertEqual(tab.sched_check.accessibleName(), "Enable automatic profile switching")

    def test_ecosystem_tab_instantiation(self) -> None:
        """EcosystemTab instantiates with application table and action buttons."""
        tab = control_center.EcosystemTab()
        self.assertGreaterEqual(tab.table.rowCount(), 5)
        self.assertTrue(tab.btn_apply_all.isEnabled())
        self.assertTrue(tab.btn_refresh.isEnabled())

    def test_accessibility_tab_contrast_readout(self) -> None:
        """AccessibilityTab contrast readout validates high-contrast vs low-contrast hex."""
        tab = control_center.AccessibilityTab()
        self.assertEqual(tab.sim_input.accessibleName(), "Simulation preview box")
        self.assertEqual(tab.hex_input.accessibleName(), "Custom Hex Input")

        # Valid high-contrast Electric Lime
        tab.update_contrast_readout("#A3FF47")
        self.assertIn("PASS", tab.contrast_label.text())
        self.assertTrue(tab.btn_apply_custom.isEnabled())

        # Valid Molten Amber
        tab.update_contrast_readout("#FBBF24")
        self.assertIn("PASS", tab.contrast_label.text())
        self.assertTrue(tab.btn_apply_custom.isEnabled())

        # Low-contrast dark blue (#1A2B3C)
        tab.update_contrast_readout("#1A2B3C")
        self.assertIn("FAIL", tab.contrast_label.text())
        self.assertFalse(tab.btn_apply_custom.isEnabled())

        # Invalid format
        tab.update_contrast_readout("invalid")
        self.assertFalse(tab.btn_apply_custom.isEnabled())

    def test_accessibility_tab_simulations(self) -> None:
        """AccessibilityTab simulations trigger cleanly without exceptions."""
        tab = control_center.AccessibilityTab()
        tab.play_edge_flash()
        self.assertIn("border: 2px solid #FF5555", tab.sim_input.styleSheet())

        tab.play_kinetic_shake()
        self.assertIn("border: 2px solid #FF5555", tab.sim_input.styleSheet())

    def test_opacity_gui_shim(self) -> None:
        """opacity_gui.py provides compatibility main function delegating to opacity tab."""
        self.assertTrue(callable(opacity_gui.main))
        self.assertTrue(callable(opacity_gui.launch_gui))

    def test_header_banner_and_v18_gui_features(self) -> None:
        """ControlCenterWindow header banner, wallpaper selector, motion toggle, and opacity canvas accent sync."""
        win = control_center.ControlCenterWindow()
        self.assertTrue(hasattr(win, "header_banner"))
        self.assertTrue(hasattr(win, "header_profile_badge"))
        self.assertTrue(hasattr(win, "header_accent_badge"))
        self.assertTrue(hasattr(win, "btn_export_preset"))
        self.assertTrue(hasattr(win, "btn_import_preset"))

        # ProfileAccentTab wallpaper variant selector & accent button states
        self.assertTrue(hasattr(win.tab_profile, "wallpaper_combo"))
        self.assertEqual(win.tab_profile.wallpaper_combo.count(), 5)
        self.assertTrue(hasattr(win.tab_profile, "btn_apply_wallpaper"))
        self.assertTrue(hasattr(win.tab_profile, "wp_preview_lbl"))
        self.assertTrue(hasattr(win.tab_profile, "palette_swatch_card"))
        self.assertTrue(hasattr(win.tab_profile, "contrast_badge"))

        # ScrollArea responsivity checks across all tabs
        self.assertIsNotNone(win.tab_profile.findChild(QtWidgets.QScrollArea))
        self.assertIsNotNone(win.tab_a11y.findChild(QtWidgets.QScrollArea))
        self.assertIsNotNone(win.tab_health.findChild(QtWidgets.QScrollArea))
        self.assertIsNotNone(win.tab_eco.findChild(QtWidgets.QScrollArea))

        # AccessibilityTab reduced motion checkbox and color picker button
        self.assertTrue(hasattr(win.tab_a11y, "chk_reduced_motion"))
        self.assertTrue(hasattr(win.tab_a11y, "motion_status_badge"))
        self.assertTrue(hasattr(win.tab_a11y, "btn_pick_color"))

        # HealthTab visual badges
        self.assertTrue(hasattr(win.tab_health, "badge_core"))
        self.assertTrue(hasattr(win.tab_health, "badge_palette"))
        self.assertTrue(hasattr(win.tab_health, "badge_flatpak"))
        self.assertTrue(hasattr(win.tab_health, "badge_gtk"))
        self.assertTrue(hasattr(win.tab_health, "badge_eco"))
        self.assertTrue(hasattr(win.tab_health, "badge_union"))
        self.assertTrue(hasattr(win.tab_health, "badge_wayland"))

        # v19 Control Center v4 Plasma 6.8 Union and KWin CSD controls
        self.assertTrue(hasattr(win.tab_profile, "union_group"))
        self.assertTrue(hasattr(win.tab_profile, "btn_union_enable"))
        self.assertTrue(hasattr(win.tab_profile, "btn_union_disable"))
        self.assertTrue(hasattr(win.tab_profile, "chk_kwin_csd"))

        # Dynamic accent & profile propagation into OpacityConfiguratorWindow & PreviewCanvasWidget
        win.refresh_theme(profile="obsidian", accent_hex="#22D3EE")
        self.assertEqual(win.opacity_window.active_accent_hex, "#22D3EE")
        self.assertEqual(win.opacity_window.preview_canvas.accent_hex, "#22D3EE")
        self.assertEqual(win.opacity_window.preview_canvas.variant, "obsidian")
        self.assertIn("OBSIDIAN", win.header_profile_badge.text())
        self.assertIn("#22D3EE", win.header_accent_badge.text())
        win.close()


    def wait_until(self, predicate) -> None:
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QtTest.QTest.qWait(10)
        self.assertTrue(predicate(), "Qt operation did not reach its expected state")

    def test_profile_worker_serializes_writes_and_defers_close(self) -> None:
        win = control_center.ControlCenterWindow()
        win.show()
        started = threading.Event()
        release = threading.Event()
        worker_threads = []
        callback_threads = []

        def delayed_setup(_profile: str) -> None:
            worker_threads.append(QtCore.QThread.currentThread())
            started.set()
            if not release.wait(10):
                raise TimeoutError("test setup did not release the worker")

        def record_refresh(*_args) -> None:
            callback_threads.append(QtCore.QThread.currentThread())

        with (
            patch.object(control_center.noxforge_ctl, "apply_setup", side_effect=delayed_setup) as setup,
            patch.object(control_center.noxforge_ctl, "manage_fastfetch") as fastfetch,
            patch.object(opacity_gui, "apply_transparency") as opacity,
            patch.object(win.tab_profile, "refresh_state"),
        ):
            win.tab_profile.themeChanged.connect(record_refresh)
            try:
                win.tab_profile.btn_graphite.click()
                self.wait_until(started.is_set)
                self.assertFalse(win.tab_profile.btn_obsidian.isEnabled())
                self.assertIn("Applying desktop setup", win.statusBar().currentMessage())
                win.tab_profile.apply_profile("obsidian")
                win.tab_eco.apply_fastfetch_preset()
                win.opacity_window._on_apply_clicked()
                self.assertEqual(setup.call_count, 1)
                fastfetch.assert_not_called()
                opacity.assert_not_called()

                self.assertFalse(win.close())
                self.assertTrue(win.isVisible())
                self.assertIn("before closing", win.statusBar().currentMessage())
            finally:
                release.set()
                self.wait_until(lambda: win.operations.worker is None)
                win.close()

        self.assertFalse(win.isVisible())
        self.assertNotEqual(worker_threads, [self.app.thread()])
        self.assertEqual(callback_threads, [self.app.thread()])

    def test_failed_worker_releases_other_actions(self) -> None:
        win = control_center.ControlCenterWindow()
        with (
            patch.object(control_center.noxforge_ctl, "apply_setup", side_effect=RuntimeError("setup failed")),
            patch.object(control_center.noxforge_ctl, "manage_fastfetch", return_value={"preset": "main"}) as fastfetch,
        ):
            win.tab_profile.apply_profile("graphite")
            self.wait_until(lambda: win.operations.worker is None)
            self.assertIn("setup failed", win.statusBar().currentMessage())
            self.assertTrue(win.tab_profile.btn_graphite.isEnabled())
            win.tab_eco.search_input.setText("fastfetch")
            win.tab_eco.apply_fastfetch_preset()
            self.wait_until(lambda: win.operations.worker is None)
            fastfetch.assert_called_once_with(preset="main", action="apply")
            self.assertIn("Fastfetch preset applied", win.statusBar().currentMessage())
            self.assertEqual(
                sum(not win.tab_eco.table.isRowHidden(row) for row in range(win.tab_eco.table.rowCount())),
                1,
            )
        win.close()

    def test_transparency_worker_shares_busy_status(self) -> None:
        win = control_center.ControlCenterWindow()
        release = threading.Event()
        started = threading.Event()

        def delayed_transparency(**_kwargs) -> tuple[list[str], list[str], bool]:
            started.set()
            if not release.wait(10):
                raise TimeoutError("test setup did not release the worker")
            return ["test.svg"], [], True

        with (
            patch.object(opacity_gui, "apply_transparency", side_effect=delayed_transparency),
            patch.object(control_center.noxforge_ctl, "apply_setup") as setup,
        ):
            try:
                win.opacity_window._on_apply_clicked()
                self.wait_until(started.is_set)
                self.assertIn("Applying transparency", win.statusBar().currentMessage())
                self.assertFalse(win.tab_profile.btn_graphite.isEnabled())
                win.tab_profile.apply_profile("graphite")
                setup.assert_not_called()
            finally:
                release.set()
                self.wait_until(lambda: win.operations.worker is None)
                win.close()
        self.assertIn("Would update 1 file", win.opacity_window.status_lbl.text())

    def test_doctor_worker_is_bounded_and_accepts_a_valid_issue_report(self) -> None:
        win = control_center.ControlCenterWindow()
        threads = []

        def doctor(argv, **kwargs) -> subprocess.CompletedProcess:
            threads.append(QtCore.QThread.currentThread())
            self.assertEqual(kwargs["timeout"], 15)
            return subprocess.CompletedProcess(argv, 1, stdout='{"status": "degraded"}', stderr="")

        with patch.object(subprocess, "run", side_effect=doctor):
            win.tab_health.run_doctor()
            self.wait_until(lambda: win.operations.worker is None)
        self.assertEqual(len(threads), 1)
        self.assertNotEqual(threads[0], self.app.thread())
        self.assertIn("Status: DEGRADED", win.tab_health.info_text.toPlainText())

        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("doctor", 15)):
            win.tab_health.run_doctor()
            self.wait_until(lambda: win.operations.worker is None)
        self.assertIn("timed out", win.tab_health.info_text.toPlainText())
        self.assertTrue(win.tab_health.btn_refresh.isEnabled())
        win.close()

    def test_no_literal_double_ampersands_in_labels_and_post_repair_retains_report(self) -> None:
        """No QLabel should render literal '&&', and post-repair keeps the full Doctor report."""
        sample_report = {
            "status": "ok",
            "schemaVersion": 15,
            "issues": [{"code": "duplicate-customized", "severity": "info", "message": "User opacity override"}],
        }
        with (
            patch.object(control_center.HealthTab, "read_doctor_report", return_value=sample_report),
            patch.object(
                control_center.noxforge_ctl,
                "run_repairs",
                return_value={"status": "clean", "planned": [], "applied": [], "failed": []},
            ),
        ):
            win = control_center.ControlCenterWindow()
            for lbl in win.findChildren(QtWidgets.QLabel):
                self.assertNotIn("&&", lbl.text(), f"QLabel contains literal '&&': {lbl.text()!r}")
            self.assertTrue(hasattr(win.tab_health, "btn_copy_report"))

            win.tab_health.run_safe_repair(dry_run=False)
            self.wait_until(lambda: win.operations.worker is None)
            report_text = win.tab_health.info_text.toPlainText()
            self.assertIn("=== NOXFORGE SAFE REPAIR (CLEAN) ===", report_text)
            self.assertIn("=== NOXFORGE DOCTOR REPORT ===", report_text)
            self.assertIn("Informational Notes (Non-Blocking):", report_text)
            win.close()


if __name__ == "__main__":
    unittest.main()
