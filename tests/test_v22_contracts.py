# SPDX-License-Identifier: MIT
"""Automated contracts and regression tests for NoxForge v22.0.0 (Native Plasma 6.8 / Qt 6.12 Craft & Zero-Hotfix Quality)."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import re
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HAVE_PYSIDE6 = bool(importlib.util.find_spec("PySide6"))

from scripts import build_store_packages as bsp  # noqa: E402
from scripts.noxforge_checks import css_validators  # noqa: E402
from tests.test_doctor import DOCTOR_FUNCTIONS as doctor_fn, stage_complete  # noqa: E402
from tools import noxforge_core  # noqa: E402


class NoxForgeV22ContractsTests(unittest.TestCase):
    def test_v22_plan_manifest_and_tokens_schema_18(self) -> None:
        plan = ROOT / "docs/NOXFORGE_V22_PLAN.md"
        self.assertTrue(plan.is_file(), "docs/NOXFORGE_V22_PLAN.md is missing")
        plan_text = plan.read_text(encoding="utf-8")
        self.assertIn("NoxForge 22.0.0", plan_text)
        self.assertIn("KDecoration3", plan_text)
        self.assertIn("Union", plan_text)
        self.assertIn("Plasmoid", plan_text)

        impl_plan = (ROOT / "docs/IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")
        self.assertIn("NOXFORGE_V22_PLAN.md", impl_plan)

        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, r"^22\.0\.\d+$")
        self.assertEqual(noxforge_core.get_app_version(), version)

        manifest = json.loads((ROOT / "distribution/release-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["release"]["version"], version)
        self.assertEqual(manifest["release"]["activePlan"], "docs/NOXFORGE_V22_PLAN.md")
        self.assertEqual(manifest["evidence"]["activeRoot"], "docs/evidence/v22")
        self.assertEqual(manifest["release"]["baseline"]["version"], "21.0.6")
        self.assertEqual(manifest["editions"]["complete-system"]["windowDecoration"]["library"], "io.github.loofiboss.noxforge")
        self.assertEqual(manifest["editions"]["portable"]["windowDecoration"]["library"], "org.kde.kwin.aurorae")
        self.assertEqual(manifest["editions"]["store"]["windowDecoration"]["library"], "org.kde.kwin.aurorae")

        tokens = json.loads((ROOT / "design/tokens.json").read_text(encoding="utf-8"))
        self.assertEqual(tokens["schemaVersion"], 18)
        self.assertEqual(tokens["version"], version)
        self.assertEqual(tokens["kdecoration3"]["pluginId"], "io.github.loofiboss.noxforge")
        self.assertEqual(tokens["kdecoration3"]["portableFallback"], "aurorae-v2")
        self.assertEqual(len(tokens["unionV2"]["modules"]), 16)
        self.assertEqual(tokens["unionV2"]["rtlVariants"], ["noxforge-rtl", "noxforge-obsidian-rtl"])
        self.assertEqual(tokens["unionV2"]["imageAssets"], ["checkmark.svg", "indeterminate.svg", "radio.svg"])
        self.assertEqual(tokens["plasmoid"]["id"], "io.github.loofiboss.noxforge.applet")
        self.assertFalse(tokens["plasmoid"]["usesPlasma5Support"])
        self.assertTrue(tokens["plasmoid"]["optInOnly"])

    def test_python_monolith_modularization_structure(self) -> None:
        expected_dirs = (
            ROOT / "scripts/noxforge_gen",
            ROOT / "scripts/noxforge_checks",
            ROOT / "tools/noxforge_lib",
            ROOT / "tools/noxforge_lib/gui_tabs",
        )
        for d in expected_dirs:
            self.assertTrue(d.is_dir(), f"Missing modular package directory: {d}")
            self.assertTrue((d / "__init__.py").is_file(), f"Missing __init__.py in {d}")

        # Entrypoints stay lean orchestrators
        self.assertLess(len((ROOT / "scripts/generate_design_system.py").read_text(encoding="utf-8").splitlines()), 300)
        self.assertLess(len((ROOT / "scripts/validate.py").read_text(encoding="utf-8").splitlines()), 250)
        self.assertLess(len((ROOT / "tools/control_center.py").read_text(encoding="utf-8").splitlines()), 350)
        self.assertLess(len((ROOT / "tools/noxforge-ctl").read_text(encoding="utf-8").splitlines()), 900)

    def test_kdecoration3_sources_and_edition_defaults_rewrite(self) -> None:
        meta = json.loads((ROOT / "src/decoration/noxforgedecoration.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["KPlugin"]["Id"], "io.github.loofiboss.noxforge")
        self.assertTrue(meta["org.kde.kdecoration3"]["themes"])
        self.assertFalse(meta["org.kde.kdecoration3"]["kcmodule"])

        # Complete-system Look-and-Feel defaults to native KDecoration3
        for theme_id, expected_theme in (
            ("io.github.loofiboss.noxforge.desktop", "NoxForge"),
            ("io.github.loofiboss.noxforge.obsidian.desktop", "NoxForgeObsidian"),
        ):
            defaults = (ROOT / "look-and-feel" / theme_id / "contents/defaults").read_text(encoding="utf-8")
            self.assertIn("library=io.github.loofiboss.noxforge", defaults)
            self.assertIn(f"theme={expected_theme}", defaults)

        # Store and Portable archives automatically rewrite to Breeze + Aurorae v2
        manifest = bsp.load_manifest()
        with tempfile.TemporaryDirectory(prefix="noxforge-v22-editions-") as tmp:
            stage = Path(tmp) / "global-theme"
            bsp.assemble_package("global-theme", stage, manifest, edition="portable")
            portable_defaults = (stage / "contents/defaults").read_text(encoding="utf-8")
            self.assertIn("widgetStyle=Breeze", portable_defaults)
            self.assertIn("library=org.kde.kwin.aurorae", portable_defaults)
            self.assertIn("theme=__aurorae__svg__io.github.loofiboss.noxforge.desktop", portable_defaults)

            stage_obs = Path(tmp) / "global-theme-obsidian"
            bsp.assemble_package("global-theme-obsidian", stage_obs, manifest, edition="store")
            store_obs_defaults = (stage_obs / "contents/defaults").read_text(encoding="utf-8")
            self.assertIn("widgetStyle=Breeze", store_obs_defaults)
            self.assertIn("library=org.kde.kwin.aurorae", store_obs_defaults)
            self.assertIn("theme=__aurorae__svg__io.github.loofiboss.noxforge.obsidian.desktop", store_obs_defaults)

    def test_union_684_16_modules_rtl_and_css_kf6svg_guards(self) -> None:
        css_validators.validate_gtk_css_contracts()
        css_validators.validate_union_css_contracts()
        css_validators.validate_kf6svg_and_svgz_contracts()

        for style_id in ("noxforge", "noxforge-obsidian"):
            css_files = sorted(p.name for p in (ROOT / "union/styles" / style_id / "contents/css").glob("*.css"))
            self.assertEqual(len(css_files), 16)
            for img in ("checkmark.svg", "indeterminate.svg", "radio.svg"):
                self.assertTrue((ROOT / "union/styles" / style_id / "contents/images" / img).is_file())

        for rtl_id in ("noxforge-rtl", "noxforge-obsidian-rtl"):
            meta = json.loads((ROOT / "union/styles" / rtl_id / "metadata.json").read_text(encoding="utf-8"))
            self.assertTrue(meta["hidden"])
            self.assertTrue((ROOT / "union/styles" / rtl_id / "contents/css/overrides.css").is_file())

    def test_pure_qt6_panel_plasmoid_contract(self) -> None:
        applet_dir = ROOT / "plasma/plasmoids/io.github.loofiboss.noxforge.applet"
        self.assertTrue((applet_dir / "metadata.json").is_file())
        meta = json.loads((applet_dir / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["KPackageStructure"], "Plasma/Applet")
        self.assertEqual(meta["KPlugin"]["Id"], "io.github.loofiboss.noxforge.applet")
        self.assertFalse(meta["KPlugin"]["EnabledByDefault"])

        main_qml = (applet_dir / "contents/ui/main.qml").read_text(encoding="utf-8")
        self.assertNotIn("plasma5support", main_qml.lower())
        self.assertIsNone(re.search(r"#[0-9A-Fa-f]{6}", main_qml), "Raw hex literal forbidden in Plasmoid QML")
        self.assertIn("io.github.loofiboss.noxforge.applet", main_qml)
        self.assertTrue((applet_dir / "contents/ui/Tokens.qml").is_file())
        self.assertTrue((applet_dir / "contents/ui/MotionPolicy.qml").is_file())
        self.assertFalse(any(p.is_symlink() for p in applet_dir.rglob("*")))

    def test_doctor_schema_15_and_safe_cli_repair_flow(self) -> None:
        ctl_ns = runpy.run_path(str(ROOT / "tools/noxforge-ctl"), run_name="noxforge_ctl_v22_test")
        with tempfile.TemporaryDirectory(prefix="noxforge-v22-doc-") as temp:
            root = Path(temp)
            stage_complete(root)
            report = doctor_fn["build_report"](root)
            self.assertEqual(report["schemaVersion"], 15)
            for key in ("kdecoration3Status", "unionStyleCoverage", "plasmoidStatus", "remediations"):
                self.assertIn(key, report, f"Missing Doctor Schema 15 field: {key}")

        with tempfile.TemporaryDirectory(prefix="noxforge-v22-repair-") as temp:
            home = Path(temp)
            cfg = home / ".config"
            cfg.mkdir(parents=True)
            gtk3_dir = cfg / "gtk-3.0"
            gtk3_dir.mkdir(parents=True)
            gtk3_css = gtk3_dir / "gtk.css"
            gtk3_css.write_text('/* user custom */\nbutton { color: white; }\n@import url("file:///nonexistent/noxforge.css");\n', encoding="utf-8")

            env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(cfg), "NOXFORGE_SKIP_LIVE_RELOAD": "1"}
            with patch.dict(os.environ, env, clear=False):
                fake_report = {
                    "schemaVersion": 15,
                    "gtkImportIntegrity": {"status": "broken"},
                    "remediations": [
                        {
                            "id": "gtk-import-order",
                            "severity": "warning",
                            "title": "Repair GTK @import",
                            "safeAutoFix": True,
                            "command": "noxforge-ctl repair --only gtk-import-order",
                        }
                    ],
                }
                dry_res = ctl_ns["run_repairs"](doctor_report=fake_report, dry_run=True)
                self.assertEqual(dry_res["status"], "dry-run")
                self.assertEqual(len(dry_res["applied"]), 1)
                self.assertFalse((gtk3_dir / "gtk.css.noxforge.bak").exists())

                real_res = ctl_ns["run_repairs"](doctor_report=fake_report, dry_run=False)
                self.assertEqual(real_res["status"], "repaired")
                self.assertTrue((gtk3_dir / "gtk.css.noxforge.bak").is_file())
                repaired_text = gtk3_css.read_text(encoding="utf-8")
                self.assertIn("@import url(", repaired_text)

                deco_dry = ctl_ns["manage_decoration"](mode="aurorae", border_size="normal", opacity=95, dry_run=True)
                self.assertEqual(deco_dry["status"], "dry-run")
                self.assertEqual(deco_dry["borderSize"], "normal")
                self.assertEqual(deco_dry["titlebarOpacity"], 95)

                applet_info = ctl_ns["manage_applet"]("status")
                self.assertTrue(applet_info["installed"])
                self.assertTrue(applet_info["optInOnly"])

    def test_ecosystem_v4_6_accent_rendering_and_atomic_backup_restore(self) -> None:
        ctl_ns = runpy.run_path(str(ROOT / "tools/noxforge-ctl"), run_name="noxforge_ctl_v22_eco")
        sample = "accent=#A3FF47; pressed=#82D936; soft=#243528; muted=#71994F; sel=#223429; rgb=163, 255, 71;"
        for key, hex_val in (
            ("cyan", "#22D3EE"),
            ("violet", "#A78BFA"),
            ("amber", "#FBBF24"),
            ("crimson", "#FF8FA3"),
            ("ice", "#93C5FD"),
        ):
            out = ctl_ns["render_ecosystem_content"](sample, "graphite", hex_val)
            self.assertIn(hex_val, out, f"Accent {key} failed to propagate")
            self.assertNotIn("#A3FF47", out)
            self.assertNotIn("#243528", out)
            self.assertNotIn("163, 255, 71", out)

        with tempfile.TemporaryDirectory(prefix="noxforge-v22-eco-atomic-") as temp:
            home = Path(temp)
            cfg = home / ".config"
            (cfg / "yazi").mkdir(parents=True)
            orig_yazi = cfg / "yazi/theme.toml"
            original_bytes = "# user original yazi config\n"
            orig_yazi.write_text(original_bytes, encoding="utf-8")
            env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(cfg), "NOXFORGE_SKIP_LIVE_RELOAD": "1"}
            with patch.dict(os.environ, env, clear=False):
                ctl_ns["ecosystem_apply"](app_names=["yazi"], profile="graphite", accent_hex="#FF8FA3", dry_run=False)
                self.assertIn("#FF8FA3", orig_yazi.read_text(encoding="utf-8"))
                # Second apply with different profile & accent must NEVER overwrite .noxforge.bak
                ctl_ns["ecosystem_apply"](app_names=["yazi"], profile="obsidian", accent_hex="#93C5FD", dry_run=False)
                self.assertIn("#93C5FD", orig_yazi.read_text(encoding="utf-8"))
                self.assertEqual((cfg / "yazi/theme.toml.noxforge.bak").read_text(encoding="utf-8"), original_bytes)
                # Restore brings back exact user bytes
                ctl_ns["ecosystem_restore"](app_names=["yazi"], dry_run=False)
                self.assertEqual(orig_yazi.read_text(encoding="utf-8"), original_bytes)

    @unittest.skipUnless(HAVE_PYSIDE6, "PySide6 is required for Control Center v7 GUI test")
    def test_control_center_v7_kdec3_and_safe_repair_widgets(self) -> None:
        from PySide6 import QtWidgets

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(["test-v22-cc"])
        _ = app
        from tools import control_center

        with patch.object(control_center.HealthTab, "read_doctor_report", return_value={"status": "ok", "schemaVersion": 15}):
            win = control_center.ControlCenterWindow()
            try:
                self.assertTrue(hasattr(win.tab_profile, "deco_group"))
                self.assertTrue(hasattr(win.tab_profile, "btn_deco_kdec3"))
                self.assertTrue(hasattr(win.tab_profile, "deco_border_combo"))
                self.assertTrue(hasattr(win.tab_profile, "applet_status_lbl"))
                self.assertTrue(hasattr(win.tab_health, "badge_kdec3"))
                self.assertTrue(hasattr(win.tab_health, "badge_plasmoid"))
                self.assertTrue(hasattr(win.tab_health, "btn_preview_repair"))
                self.assertTrue(hasattr(win.tab_health, "btn_safe_repair"))
                self.assertTrue(hasattr(win.tab_eco, "btn_repair_drift"))
            finally:
                win.close()


if __name__ == "__main__":
    unittest.main()
