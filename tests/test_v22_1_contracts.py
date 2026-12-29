#!/usr/bin/env python3
"""Regression & contract tests for NoxForge v22.1.0 craft, stability & UX fixes."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("NOXFORGE_SKIP_LIVE_RELOAD", "1")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import noxforge_core  # noqa: E402
from noxforge_lib import completions, desktop, doctor_checks, ecosystem, repair  # noqa: E402

HAVE_PYSIDE6 = bool(importlib.util.find_spec("PySide6"))


def _load_tool(name: str, rel_path: str):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT / rel_path))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


noxforge_ctl = _load_tool("noxforge_ctl_v221", "tools/noxforge-ctl")
noxforge_opacity = _load_tool("noxforge_opacity_v221", "tools/noxforge-opacity")
noxforge_doctor = _load_tool("noxforge_doctor_v221", "tools/noxforge-doctor")


class TestV221Contracts(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="noxforge-v221-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cfg = self.tmp / "config"
        self.data = self.tmp / "data"
        self.cache = self.tmp / "cache"
        self.cfg.mkdir(parents=True)
        self.data.mkdir(parents=True)
        self.cache.mkdir(parents=True)
        self._env_patch = patch.dict(
            os.environ,
            {
                "HOME": str(self.tmp),
                "XDG_CONFIG_HOME": str(self.cfg),
                "XDG_DATA_HOME": str(self.data),
                "XDG_CACHE_HOME": str(self.cache),
                "NOXFORGE_SKIP_LIVE_RELOAD": "1",
            },
        )
        self._env_patch.start()
        self.addCleanup(self._env_patch.stop)

    def test_decoration_status_is_strictly_read_only(self) -> None:
        kwinrc = self.cfg / "kwinrc"
        noxrc = self.cfg / "noxforgerc"
        kwinrc.write_text("[org.kde.kdecoration2]\nlibrary=io.github.loofiboss.noxforge\ntheme=NoxForge\n", encoding="utf-8")
        noxrc.write_text("[Decoration]\nBorderSize=tiny\nTitlebarOpacity=95\n", encoding="utf-8")
        kwin_before = (kwinrc.read_bytes(), kwinrc.stat().st_mtime_ns)
        nox_before = (noxrc.read_bytes(), noxrc.stat().st_mtime_ns)

        status = desktop.manage_decoration("status", profile="obsidian")
        self.assertEqual(status["mode"], "kdecoration3")
        self.assertEqual((kwinrc.read_bytes(), kwinrc.stat().st_mtime_ns), kwin_before)
        self.assertEqual((noxrc.read_bytes(), noxrc.stat().st_mtime_ns), nox_before)

    @unittest.skipUnless(HAVE_PYSIDE6, "PySide6 not installed")
    def test_profile_tab_refresh_state_does_not_mutate_kwinrc(self) -> None:
        from PySide6 import QtWidgets
        from tools import control_center

        _app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(["test"])
        kwinrc = self.cfg / "kwinrc"
        noxrc = self.cfg / "noxforgerc"
        kwinrc.write_text("[org.kde.kdecoration2]\nlibrary=io.github.loofiboss.noxforge\ntheme=NoxForge\n", encoding="utf-8")
        noxrc.write_text("[Decoration]\nBorderSize=tiny\nTitlebarOpacity=100\n", encoding="utf-8")
        kwin_before = (kwinrc.read_bytes(), kwinrc.stat().st_mtime_ns)
        nox_before = (noxrc.read_bytes(), noxrc.stat().st_mtime_ns)

        tab = control_center.ProfileAccentTab(defer_refresh=True)
        tab.refresh_state()
        self.assertEqual((kwinrc.read_bytes(), kwinrc.stat().st_mtime_ns), kwin_before)
        self.assertEqual((noxrc.read_bytes(), noxrc.stat().st_mtime_ns), nox_before)

    def test_accent_switch_preserves_custom_aurorae_opacity(self) -> None:
        aur_dir = self.data / "aurorae/themes/io.github.loofiboss.noxforge.desktop"
        plasma_dir = self.data / "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
        shutil.copytree(ROOT / "aurorae/io.github.loofiboss.noxforge.desktop", aur_dir)
        shutil.copytree(ROOT / "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop", plasma_dir)

        recipe = noxforge_opacity.OpacityRecipe(
            panel=0.78, dialog=0.78, widget=0.76, tooltip=0.88, aurorae_active=0.72, aurorae_inactive=0.58
        )
        noxforge_opacity.apply_opacity(
            recipe=recipe,
            theme_filter="graphite",
            custom_theme_dir=plasma_dir,
            custom_aurorae_dir=aur_dir,
            include_aurorae=True,
            dry_run=False,
        )
        res = desktop.sync_aurorae_accent("#22D3EE", profile="graphite")
        self.assertTrue(res)

        dec_text = (aur_dir / "decoration.svg").read_text(encoding="utf-8")
        self.assertIn("#22D3EE", dec_text.upper())
        act, inact = noxforge_opacity.extract_aurorae_opacity(dec_text)
        self.assertEqual(act, 0.72)
        self.assertEqual(inact, 0.58)

    def test_ecosystem_apply_all_skips_undetected_unless_opted_in(self) -> None:
        # Use two real Ecosystem v4 entries ('bat' detected, 'delta' undetected) for authentic end-to-end verification
        fake_apps = {
            "bat": {**ecosystem.SUPPORTED_ECOSYSTEM_APPS["bat"], "detect": lambda: True},
            "delta": {**ecosystem.SUPPORTED_ECOSYSTEM_APPS["delta"], "detect": lambda: False},
        }
        with patch.object(ecosystem, "SUPPORTED_ECOSYSTEM_APPS", fake_apps):
            res_default = ecosystem.ecosystem_apply(None)
            self.assertEqual(res_default["applied"], ["bat"])
            self.assertIn("delta", res_default["skipped"])

            res_all = ecosystem.ecosystem_apply(["all"])
            self.assertEqual(res_all["applied"], ["bat"])
            self.assertIn("delta", res_all["skipped"])

            res_explicit = ecosystem.ecosystem_apply(["delta"])
            self.assertEqual(res_explicit["applied"], ["delta"])

            res_optin = ecosystem.ecosystem_apply(["all"], include_undetected=True)
            self.assertEqual(sorted(res_optin["applied"]), ["bat", "delta"])

    def test_system_accent_survives_sync_preset_export_and_import(self) -> None:
        (self.cfg / "kdeglobals").write_text("[General]\nColorScheme=NoxForgeDark\n", encoding="utf-8")
        st = desktop.get_current_status()
        self.assertEqual(st["accent"], "system")

        desktop.sync_desktop(profile="graphite", dry_run=False, no_reload=True)
        self.assertEqual(desktop.get_current_status()["accent"], "system")

        saved = desktop.manage_presets("save", "sys-preset")
        self.assertEqual(saved["preset"]["accent"], "system")

        export_path = self.tmp / "exported.json"
        desktop.export_preset(str(export_path))
        exported_data = json.loads(export_path.read_text(encoding="utf-8"))
        self.assertEqual(exported_data["accent"], "system")

        # Switch away to cyan, then re-import and confirm "system" is restored (no hardcoded #A3FF47 written)
        desktop.set_accent("cyan", no_reload=True)
        self.assertEqual(desktop.get_current_status()["accent"], "cyan")
        desktop.import_preset(str(export_path))
        self.assertEqual(desktop.get_current_status()["accent"], "system")

    def test_sync_gtk_config_preserves_leading_charset(self) -> None:
        gtk3 = self.cfg / "gtk-3.0/gtk.css"
        gtk4 = self.cfg / "gtk-4.0/gtk.css"
        for target in (gtk3, gtk4):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('@charset "UTF-8";\nwindow { background: black; }\n', encoding="utf-8")

        desktop.sync_gtk_config("graphite", accent_hex="#22D3EE")
        for target in (gtk3, gtk4):
            lines = target.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0].strip(), '@charset "UTF-8";')
            import_idx = next(i for i, ln in enumerate(lines) if ln.startswith("@import "))
            rule_idx = next(i for i, ln in enumerate(lines) if "window {" in ln)
            self.assertLess(import_idx, rule_idx)

    def test_doctor_gtk_import_integrity_detects_misordered_imports(self) -> None:
        gtk4 = self.cfg / "gtk-4.0/gtk.css"
        gtk4.parent.mkdir(parents=True, exist_ok=True)
        theme_css = self.tmp / "fake-theme.css"
        theme_css.write_text("window {}\n", encoding="utf-8")
        gtk4.write_text(f'window {{ color: white; }}\n@import url("file://{theme_css}");\n', encoding="utf-8")

        diag = doctor_checks.gtk_import_integrity_diagnostics()
        self.assertEqual(diag["status"], "misordered")
        self.assertTrue(diag["misorderedImports"])

    def test_repair_list_rollback_and_honest_stale_svg_cache(self) -> None:
        listing = repair.list_repairs()
        ids = {item["id"] for item in listing}
        self.assertEqual(ids, set(repair.SAFE_REPAIR_IDS))
        self.assertTrue(all(item.get("description") for item in listing))

        # stale-svg-cache must report "skipped" (not "repaired") when NOXFORGE_SKIP_LIVE_RELOAD=1
        res = repair.run_repairs(only=["stale-svg-cache"], dry_run=False)
        self.assertEqual(res["status"], "skipped")
        self.assertEqual(res["applied"], [])
        self.assertTrue(any(item["id"] == "stale-svg-cache" for item in res["skipped"]))

        # Rollback restores .noxforge.bak files cleanly
        kdeglobals = self.cfg / "kdeglobals"
        kdeglobals_bak = self.cfg / "kdeglobals.noxforge.bak"
        kdeglobals.write_text("[General]\nColorScheme=Modified\n", encoding="utf-8")
        kdeglobals_bak.write_text("[General]\nColorScheme=Original\n", encoding="utf-8")
        rb_dry = repair.rollback_repairs(dry_run=True)
        self.assertIn(str(kdeglobals), rb_dry["restored"])
        self.assertIn("Modified", kdeglobals.read_text(encoding="utf-8"))

        rb = repair.rollback_repairs(dry_run=False)
        self.assertEqual(rb["status"], "rolled-back")
        self.assertIn("Original", kdeglobals.read_text(encoding="utf-8"))
        self.assertFalse(kdeglobals_bak.exists())

    def test_completions_match_safe_repair_ids_and_new_flags(self) -> None:
        for shell in ("bash", "zsh", "fish"):
            script = completions.generate_completion(shell)
            for rid in repair.SAFE_REPAIR_IDS:
                self.assertIn(rid, script, f"{shell} completion missing repair id {rid}")
            self.assertNotIn("reduced-motion-sync", script)
            self.assertNotIn("union-style-sync", script)
            prefix = "-l " if shell == "fish" else "--"
            self.assertIn(f"{prefix}list", script)
            self.assertIn(f"{prefix}rollback", script)
            self.assertIn(f"{prefix}include-undetected", script)

    def test_schedule_oncalendar_parsing_preset_preservation_and_percent_escaping(self) -> None:
        unit_dir = self.cfg / "systemd/user"
        unit_dir.mkdir(parents=True, exist_ok=True)
        (unit_dir / "noxforge-daynight.timer").write_text(
            "[Timer]\nOnCalendar=*-*-* 08:15:00\nOnCalendar=*-*-* 20:45:00\n",
            encoding="utf-8",
        )
        st = desktop.manage_schedule("status")
        self.assertEqual(st["dayTime"], "08:15")
        self.assertEqual(st["nightTime"], "20:45")

        # Save presets in service, then enable schedule with new times (without passing presets)
        with patch("subprocess.run"):
            desktop.manage_schedule(
                "enable", day_time="08:00", night_time="20:00", day_preset="work%day", night_preset="night%oled"
            )
            res = desktop.manage_schedule("enable", day_time="07:30", night_time="21:30")
        self.assertEqual(res["dayPreset"], "work%day")
        self.assertEqual(res["nightPreset"], "night%oled")
        svc = (unit_dir / "noxforge-daynight.service").read_text(encoding="utf-8")
        self.assertIn("work%%day", svc)

    def test_status_output_includes_extended_fields_and_doctor_apply_sync(self) -> None:
        import io
        from contextlib import redirect_stdout

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = noxforge_ctl.main(["status", "--json"])
        self.assertEqual(rc, 0)
        st = json.loads(buf.getvalue())
        for key in ("wallpaperVariant", "decorationMode", "reducedMotion", "fastfetchPreset", "schedule", "scheduleActive"):
            self.assertIn(key, st)

        with patch.object(desktop, "sync_desktop", return_value={"status": "synced", "profile": "obsidian"}) as mock_sync:
            noxforge_doctor.apply_sync("obsidian")
        mock_sync.assert_called_once()

    def test_opacity_cli_arg_stripping_and_gui_controls(self) -> None:
        if not HAVE_PYSIDE6:
            self.skipTest("PySide6 not installed")
        from PySide6 import QtWidgets
        from tools import opacity_gui

        self.assertEqual(
            opacity_gui._strip_opacity_cli_args(["--gui", "-t", "obsidian", "--preset=frost", "--aurorae", "--no-reload"]),
            [],
        )
        _app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(["test"])
        (self.cfg / "kwinrc").write_text(
            "[org.kde.kdecoration2]\nlibrary=io.github.loofiboss.noxforge\ntheme=NoxForge\n",
            encoding="utf-8",
        )
        win = opacity_gui.OpacityConfiguratorWindow()
        self.assertEqual(win.btn_reset.text(), "Reset Sliders")
        self.assertTrue(hasattr(win, "btn_reset_apply"))
        self.assertTrue(win._is_kdecoration3_active())
        self.assertFalse(win.kdec3_notice_lbl.isHidden())

        # 4-channel preset matching: diverging tooltip must resolve to custom (None)
        win._on_preset_clicked("frost")
        self.assertEqual(win._match_current_preset(), "frost")
        win.slider_tooltip.setValue(65)
        self.assertIsNone(win._match_current_preset())
        win.close()

    def test_dynamic_accent_surfaces_and_honest_lockscreen_contracts(self) -> None:
        # Plasma semantic contract binds selected & progress to live ColorScheme-Highlight
        contract = json.loads((ROOT / "design/plasma-semantic-contract.json").read_text(encoding="utf-8"))
        self.assertEqual(contract["semanticRecipes"]["selected"]["cssClass"], "ColorScheme-Highlight")
        self.assertEqual(contract["semanticRecipes"]["progress"]["cssClass"], "ColorScheme-Highlight")

        # Tokens.qml uses Qt6 import QtQuick and provides per-accent surfaceSelected
        tokens_qml = (ROOT / "plasma/plasmoids/io.github.loofiboss.noxforge.applet/contents/ui/Tokens.qml").read_text(encoding="utf-8")
        self.assertIn("import QtQuick\n", tokens_qml)
        self.assertIn("surfaceSelected", tokens_qml)
        self.assertIn("surfaceSelectedObsidian", tokens_qml)

        # OsdItem uses real value/maxValue
        osd_item = (ROOT / "qml/shared/osd/OsdItem.qml").read_text(encoding="utf-8")
        self.assertIn("property real value:", osd_item)
        self.assertIn("property real maxValue:", osd_item)

        # LockScreen keeps forgeStatusPill + kineticPulseDot, removes fake network/battery icons, adds RTL mirroring
        lock_qml = (ROOT / "qml/shared/lockscreen/LockScreen.qml").read_text(encoding="utf-8")
        self.assertIn("id: forgeStatusPill", lock_qml)
        self.assertIn("id: kineticPulseDot", lock_qml)
        self.assertNotIn("network-wireless-100", lock_qml)
        self.assertNotIn("battery-100", lock_qml)
        self.assertIn("LayoutMirroring.enabled", lock_qml)

        # SDDM uses ColumnLayout, hasSddm guard, activeSessionName, and showClockEnabled
        sddm_qml = (ROOT / "qml/shared/sddm/Main.qml").read_text(encoding="utf-8")
        self.assertIn("ColumnLayout", sddm_qml)
        self.assertIn("hasSddm", sddm_qml)
        self.assertIn("activeSessionName", sddm_qml)
        self.assertIn("showClockEnabled", sddm_qml)

        # noxforge_core INI fallback uses space_around_delimiters=False (no "key = val" corruption)
        with patch("shutil.which", return_value=None):
            noxforge_core.write_kconfig("testrc", "General", "ColorScheme", "NoxForgeObsidian")
        self.assertIn("ColorScheme=NoxForgeObsidian", (self.cfg / "testrc").read_text(encoding="utf-8"))

    def test_stale_user_overrides_remediation_and_opacity_refresh(self) -> None:
        # Stage mock /usr/share (22.1.0) and stale user-local overrides (22.0.0)
        sys_share = self.tmp / "sys_share"
        sys_plasma = sys_share / "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
        sys_plasma_obs = sys_share / "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
        sys_aur = sys_share / "aurorae/themes/io.github.loofiboss.noxforge.desktop"
        shutil.copytree(ROOT / "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop", sys_plasma)
        shutil.copytree(ROOT / "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop", sys_plasma_obs)
        shutil.copytree(ROOT / "aurorae/io.github.loofiboss.noxforge.desktop", sys_aur)

        user_plasma = self.data / "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
        user_plasma_obs = self.data / "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
        user_aur = self.data / "aurorae/themes/io.github.loofiboss.noxforge.desktop"
        shutil.copytree(sys_plasma, user_plasma)
        shutil.copytree(sys_plasma_obs, user_plasma_obs)
        shutil.copytree(sys_aur, user_aur)

        current_ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()

        # Downgrade metadata in user-local copies to 22.0.0 to simulate post-upgrade shadowing
        for ud in (user_plasma, user_plasma_obs, user_aur):
            mj = ud / "metadata.json"
            mj.write_text(mj.read_text(encoding="utf-8").replace(current_ver, "22.0.0"), encoding="utf-8")
            md = ud / "metadata.desktop"
            if md.is_file():
                md.write_text(md.read_text(encoding="utf-8").replace(current_ver, "22.0.0"), encoding="utf-8")

        # Graphite plasma has factory default opacity -> should be pruned cleanly
        (user_plasma / ".noxforge-customization.json").write_text(
            json.dumps({"tool": "noxforge-opacity", "version": "22.0.0", "recipe": {"panel": 0.94, "dialog": 0.94, "widget": 0.92, "tooltip": 0.96}}),
            encoding="utf-8",
        )
        # Obsidian plasma has custom frost 78% opacity -> must be refreshed to current_ver & keep 78% opacity!
        (user_plasma_obs / ".noxforge-customization.json").write_text(
            json.dumps({"tool": "noxforge-opacity", "version": "22.0.0", "recipe": {"panel": 0.78, "dialog": 0.78, "widget": 0.76, "tooltip": 0.88}}),
            encoding="utf-8",
        )
        # Aurorae has stale .decoration.base.svg with default opacity/accent -> should be pruned cleanly
        shutil.copy2(user_aur / "decoration.svg", user_aur / ".decoration.base.svg")

        # Verify build_remediations emits stale-user-overrides for the 3 stale overrides
        fake_report = {
            "components": {
                "plasma-style": {
                    "duplicateStatus": "conflict",
                    "copyVersions": ["22.0.0", current_ver],
                    "effectivePath": "$XDG_DATA_HOME/plasma/desktoptheme/io.github.loofiboss.noxforge.desktop/metadata.json",
                },
                "plasma-style-obsidian": {
                    "duplicateStatus": "conflict",
                    "copyVersions": ["22.0.0", current_ver],
                    "effectivePath": "$XDG_DATA_HOME/plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop/metadata.json",
                },
                "aurorae": {
                    "duplicateStatus": "conflict",
                    "copyVersions": ["22.0.0", current_ver],
                    "effectivePath": "$XDG_DATA_HOME/aurorae/themes/io.github.loofiboss.noxforge.desktop/metadata.desktop",
                },
            }
        }
        rems = doctor_checks.build_remediations(fake_report)
        self.assertTrue(any(r["id"] == "stale-user-overrides" and r["safeAutoFix"] for r in rems))

        # Verify noxforge-opacity refresh_stale_user_copy upgrades 22.0.0 -> current_ver
        self.assertTrue(noxforge_opacity.refresh_stale_user_copy(user_plasma, sys_plasma, dry_run=True))

        # Execute refresh_stale_user_overrides
        res = repair.refresh_stale_user_overrides(
            active_profile="graphite",
            active_accent="#A3FF47",
            accent_mode="lime",
            system_share_root=sys_share,
        )
        self.assertIn("plasma/desktoptheme/io.github.loofiboss.noxforge.desktop", res["removed"])
        self.assertIn("aurorae/themes/io.github.loofiboss.noxforge.desktop", res["removed"])
        self.assertIn("plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop", res["refreshed"])
        self.assertFalse(user_plasma.exists())
        self.assertFalse(user_aur.exists())
        # Obsidian override was upgraded to current_ver AND retained custom 78% opacity!
        self.assertIn(current_ver, (user_plasma_obs / "metadata.json").read_text(encoding="utf-8"))
        obs_panel_op = noxforge_opacity.extract_svg_opacity(
            (user_plasma_obs / "translucent/widgets/panel-background.svg").read_text(encoding="utf-8")
        )
        self.assertEqual(obs_panel_op, 0.78)


if __name__ == "__main__":
    unittest.main()
