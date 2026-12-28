"""Safe, reversible opt-in repair engine for NoxForge V22 (noxforge-ctl repair)."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from .desktop import (
    get_active_accent_hex,
    get_current_status,
    get_kde_config_dir,
    get_xdg_data_home,
    manage_decoration,
    manage_flatpak,
    reload_running_apps,
    sync_aurorae_accent,
    sync_desktop,
    sync_gtk_config,
)
from .ecosystem import ecosystem_apply

SAFE_REPAIR_IDS = (
    "gtk-import-order",
    "palette-sync",
    "ecosystem-drift",
    "flatpak-overrides",
    "decoration-fallback",
    "stale-user-overrides",
    "stale-svg-cache",
)

REPAIR_DESCRIPTIONS: dict[str, str] = {
    "gtk-import-order": "Repair broken or misordered user GTK 3/4 @import directives (preserves @charset)",
    "palette-sync": "Align mixed Graphite and Obsidian active desktop configuration",
    "ecosystem-drift": "Re-deploy tracked Ecosystem v4 app configs that drifted from active profile/accent",
    "flatpak-overrides": "Restore read-only Flatpak GTK/icon/cursor theme access overrides",
    "decoration-fallback": "Switch window decoration engine safely to Aurorae v2 when KDecoration3 is missing",
    "stale-user-overrides": "Refresh stale user-local Plasma/Aurorae customization overrides to match installed system package",
    "stale-svg-cache": "Purge stale Plasma SVG/icon caches and notify running session",
}

REPAIR_BACKUP_TARGETS = (
    "kdeglobals",
    "kwinrc",
    "plasmarc",
    "noxforgerc",
    "gtk-3.0/gtk.css",
    "gtk-4.0/gtk.css",
)


def list_repairs() -> list[dict[str, str]]:
    """Return canonical list of supported safe repair IDs and descriptions."""
    return [{"id": rid, "description": REPAIR_DESCRIPTIONS[rid]} for rid in SAFE_REPAIR_IDS]


def rollback_repairs(*, dry_run: bool = False) -> dict[str, Any]:
    """Restore user KDE/GTK config files from .noxforge.bak backups created by run_repairs()."""
    cfg_dir = get_kde_config_dir()
    restored: list[str] = []
    missing: list[str] = []
    for rel in REPAIR_BACKUP_TARGETS:
        target = cfg_dir / rel
        bak_file = Path(str(target) + ".noxforge.bak")
        if bak_file.is_file() or bak_file.is_symlink():
            if not dry_run:
                target.parent.mkdir(parents=True, exist_ok=True)
                if bak_file.is_symlink():
                    link_dst = os.readlink(bak_file)
                    if target.is_file() or target.is_symlink():
                        target.unlink()
                    os.symlink(link_dst, target)
                    bak_file.unlink()
                else:
                    shutil.copy2(bak_file, target)
                    bak_file.unlink()
            restored.append(str(target))
        else:
            missing.append(rel)
    if restored and not dry_run:
        reload_running_apps(dry_run=False)
    status = "dry-run" if dry_run else ("rolled-back" if restored else "nothing-to-rollback")
    return {
        "status": status,
        "dryRun": dry_run,
        "restored": restored,
        "withoutBackup": missing,
    }


def _find_doctor_binary() -> Path | None:
    root = Path(__file__).resolve().parents[2]
    data_home = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
    candidates = [
        root / "tools/noxforge-doctor",
        data_home / "noxforge/bin/noxforge-doctor",
        Path(shutil.which("noxforge-doctor") or "/usr/bin/noxforge-doctor"),
        Path.home() / ".local/bin/noxforge-doctor",
        Path("/usr/bin/noxforge-doctor"),
    ]
    return next((p for p in candidates if p.is_file()), None)


def collect_doctor_report() -> dict[str, Any]:
    doctor_bin = _find_doctor_binary()
    if not doctor_bin:
        raise FileNotFoundError("Could not find noxforge-doctor executable")
    res = subprocess.run(
        [sys.executable, str(doctor_bin), "--json"],
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    if res.returncode not in (0, 1) or not res.stdout.strip():
        raise RuntimeError(res.stderr.strip() or f"noxforge-doctor failed with status {res.returncode}")
    data = json.loads(res.stdout)
    if not isinstance(data, dict):
        raise ValueError("noxforge-doctor returned invalid JSON")
    return data


def plan_repairs(
    doctor_report: dict[str, Any],
    only: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Return filtered safe auto-fixable remediation items from a Doctor Schema 15 report."""
    remediations = doctor_report.get("remediations", [])
    if not isinstance(remediations, list):
        remediations = []
    planned = [
        item
        for item in remediations
        if isinstance(item, dict) and item.get("safeAutoFix") and item.get("id") in SAFE_REPAIR_IDS
    ]
    if only:
        wanted = {item.strip() for item in only if item.strip()}
        unknown = sorted(wanted - set(SAFE_REPAIR_IDS))
        if unknown:
            raise ValueError(f"Unknown repair ID(s): {', '.join(unknown)}. Valid: {', '.join(SAFE_REPAIR_IDS)}")
        planned = [item for item in planned if item.get("id") in wanted]
        # Allow explicit cache refresh and user-override refresh even when doctor didn't flag them.
        if "stale-svg-cache" in wanted and not any(item.get("id") == "stale-svg-cache" for item in planned):
            planned.append(
                {
                    "id": "stale-svg-cache",
                    "severity": "info",
                    "title": "Purge stale Plasma SVG/icon caches and notify running session",
                    "safeAutoFix": True,
                    "command": "noxforge-ctl repair --only stale-svg-cache",
                }
            )
        if "stale-user-overrides" in wanted and not any(item.get("id") == "stale-user-overrides" for item in planned):
            planned.append(
                {
                    "id": "stale-user-overrides",
                    "severity": "info",
                    "title": REPAIR_DESCRIPTIONS["stale-user-overrides"],
                    "safeAutoFix": True,
                    "command": "noxforge-ctl repair --only stale-user-overrides",
                }
            )
    return planned


def _read_override_version(directory: Path) -> str:
    meta_json = directory / "metadata.json"
    if meta_json.is_file():
        try:
            ver = json.loads(meta_json.read_text(encoding="utf-8")).get("KPlugin", {}).get("Version")
            if isinstance(ver, str) and ver.strip():
                return ver.strip()
        except (OSError, ValueError, TypeError):
            pass
    meta_desktop = directory / "metadata.desktop"
    if meta_desktop.is_file():
        try:
            for line in meta_desktop.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.strip().startswith("X-KDE-PluginInfo-Version="):
                    return line.split("=", 1)[1].strip()
        except OSError:
            pass
    return ""


def _load_opacity_module() -> Any | None:
    tool_candidates = [
        Path(__file__).resolve().parents[1] / "noxforge-opacity",
        get_xdg_data_home() / "noxforge/bin/noxforge-opacity",
        Path("/usr/bin/noxforge-opacity"),
    ]
    tool_path = next((p for p in tool_candidates if p.is_file()), None)
    if tool_path is None:
        return None
    loader = importlib.machinery.SourceFileLoader("noxforge_opacity_repair", str(tool_path))
    spec = importlib.util.spec_from_loader("noxforge_opacity_repair", loader)
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["noxforge_opacity_repair"] = mod
    spec.loader.exec_module(mod)
    return mod


def refresh_stale_user_overrides(
    *,
    active_profile: str,
    active_accent: str,
    accent_mode: str = "lime",
    system_share_root: Path = Path("/usr/share"),
) -> dict[str, list[str]]:
    """Refresh or prune stale NoxForge-tool-managed user-local Plasma/Aurorae override copies."""
    data_home = get_xdg_data_home()
    portable_manifest = data_home / "noxforge/.owned-files"
    owned_prefixes: set[str] = set()
    if portable_manifest.is_file():
        try:
            owned_prefixes = set(portable_manifest.read_text(encoding="utf-8").splitlines())
        except OSError:
            pass

    targets = (
        ("plasma", "graphite", "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"),
        ("plasma", "obsidian", "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"),
        ("aurorae", "graphite", "aurorae/themes/io.github.loofiboss.noxforge.desktop"),
        ("aurorae", "obsidian", "aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop"),
    )
    refreshed: list[str] = []
    removed: list[str] = []
    opacity_mod: Any | None = None

    for kind, variant, rel_subpath in targets:
        user_dir = data_home / rel_subpath
        sys_dir = system_share_root / rel_subpath
        if not user_dir.is_dir() or user_dir.is_symlink() or not sys_dir.is_dir():
            continue
        # Never touch portable-installer-owned directories.
        if any(entry == rel_subpath or entry.startswith(rel_subpath + "/") for entry in owned_prefixes):
            continue
        receipt_path = user_dir / ".noxforge-customization.json"
        base_svg_path = user_dir / ".decoration.base.svg"
        if not (receipt_path.is_file() or base_svg_path.is_file()):
            continue

        user_ver = _read_override_version(user_dir)
        sys_ver = _read_override_version(sys_dir)
        if not sys_ver or user_ver == sys_ver:
            continue

        saved_recipe: dict[str, Any] = {}
        if receipt_path.is_file():
            try:
                raw_receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                if isinstance(raw_receipt, dict) and isinstance(raw_receipt.get("recipe"), dict):
                    saved_recipe = raw_receipt["recipe"]
            except (OSError, ValueError, TypeError):
                pass

        if kind == "plasma":
            p_val = float(saved_recipe.get("panel", 0.94))
            d_val = float(saved_recipe.get("dialog", 0.94))
            w_val = float(saved_recipe.get("widget", 0.92))
            t_val = float(saved_recipe.get("tooltip", 0.96))
            is_default_opacity = (
                abs(p_val - 0.94) < 0.005
                and abs(d_val - 0.94) < 0.005
                and abs(w_val - 0.92) < 0.005
                and (abs(t_val - 0.96) < 0.005 or abs(t_val - 1.0) < 0.005)
            )
            shutil.rmtree(user_dir)
            if is_default_opacity:
                removed.append(rel_subpath)
            else:
                shutil.copytree(sys_dir, user_dir)
                if opacity_mod is None:
                    opacity_mod = _load_opacity_module()
                if opacity_mod is not None:
                    recipe_obj = opacity_mod.OpacityRecipe(
                        panel=p_val,
                        dialog=d_val,
                        widget=w_val,
                        tooltip=t_val,
                        aurorae_active=float(saved_recipe.get("aurorae_active", 1.0)),
                        aurorae_inactive=float(saved_recipe.get("aurorae_inactive", 0.9)),
                    )
                    opacity_mod.apply_opacity(
                        recipe=recipe_obj,
                        theme_filter=variant,
                        custom_theme_dir=user_dir,
                        include_root=True,
                        include_aurorae=False,
                        dry_run=False,
                    )
                refreshed.append(rel_subpath)
        else:
            a_act = saved_recipe.get("aurorae_active")
            a_inact = saved_recipe.get("aurorae_inactive")
            if a_act is None and (user_dir / "decoration.svg").is_file():
                try:
                    svg_txt = (user_dir / "decoration.svg").read_text(encoding="utf-8", errors="ignore")
                    m_act = re.search(r'class="ColorScheme-Raised"[^>]*?fill-opacity="([0-9.]+)"', svg_txt)
                    m_inact = re.search(r'class="ColorScheme-Sunken"[^>]*?fill-opacity="([0-9.]+)"', svg_txt)
                    if m_act:
                        a_act = float(m_act.group(1))
                    if m_inact:
                        a_inact = float(m_inact.group(1))
                except (OSError, ValueError):
                    pass
            has_custom_opacity = (
                (isinstance(a_act, (int, float)) and abs(float(a_act) - 1.0) >= 0.005)
                or (isinstance(a_inact, (int, float)) and abs(float(a_inact) - 0.90) >= 0.015)
            )
            has_custom_accent = (
                accent_mode not in ("system", "default", "lime")
                and bool(active_accent)
                and active_accent.upper() != "#A3FF47"
            )
            shutil.rmtree(user_dir)
            if not has_custom_opacity and not has_custom_accent:
                removed.append(rel_subpath)
            else:
                shutil.copytree(sys_dir, user_dir)
                if has_custom_opacity:
                    if opacity_mod is None:
                        opacity_mod = _load_opacity_module()
                    if opacity_mod is not None:
                        recipe_obj = opacity_mod.OpacityRecipe(
                            panel=0.94,
                            dialog=0.94,
                            widget=0.92,
                            tooltip=0.96,
                            aurorae_active=float(a_act if a_act is not None else 1.0),
                            aurorae_inactive=float(a_inact if a_inact is not None else 0.90),
                        )
                        opacity_mod.apply_opacity(
                            recipe=recipe_obj,
                            theme_filter=variant,
                            custom_aurorae_dir=user_dir,
                            include_root=False,
                            include_aurorae=True,
                            dry_run=False,
                        )
                if has_custom_accent:
                    sync_aurorae_accent(active_accent, profile=variant, dry_run=False)
                refreshed.append(rel_subpath)

    return {"refreshed": refreshed, "removed": removed}


def run_repairs(
    doctor_report: dict[str, Any] | None = None,
    *,
    only: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute safe, user-scoped, reversible NoxForge repairs based on Doctor Schema 15 findings."""
    report = doctor_report if doctor_report is not None else collect_doctor_report()
    planned = plan_repairs(report, only=only)

    if not planned:
        return {
            "status": "clean",
            "dryRun": dry_run,
            "planned": [],
            "applied": [],
            "skipped": [],
        }

    status = get_current_status()
    active_profile = status.get("profile") if status.get("profile") in ("graphite", "obsidian") else "graphite"
    active_accent = status.get("accentHex") or get_active_accent_hex()

    applied: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []

    def _backup_config_files(rel_paths: tuple[str, ...]) -> None:
        cfg_dir = get_kde_config_dir()
        for rel in rel_paths:
            target = cfg_dir / rel
            bak_file = Path(str(target) + ".noxforge.bak")
            if target.is_file() and not bak_file.exists() and not bak_file.is_symlink():
                shutil.copy2(target, bak_file)

    for item in planned:
        rid = str(item["id"])
        if dry_run:
            applied.append({"id": rid, "status": "dry-run", "title": item.get("title", rid)})
            continue

        try:
            if rid == "gtk-import-order":
                _backup_config_files(("gtk-3.0/gtk.css", "gtk-4.0/gtk.css"))
                written = sync_gtk_config(profile=active_profile, accent_hex=active_accent, dry_run=False)
                applied.append({"id": rid, "status": "repaired", "files": written})

            elif rid == "palette-sync":
                _backup_config_files(("kdeglobals", "kwinrc", "plasmarc", "noxforgerc"))
                sync_res = sync_desktop(profile=active_profile, dry_run=False)
                applied.append({"id": rid, "status": "repaired", "profile": sync_res.get("profile", active_profile)})

            elif rid == "ecosystem-drift":
                eco_state = report.get("ecosystemState", {})
                drifted = (
                    eco_state.get("configDrift")
                    or eco_state.get("driftedApps")
                    or []
                    if isinstance(eco_state, dict)
                    else []
                )
                apps = list(
                    dict.fromkeys(
                        str(entry["app"]) if isinstance(entry, dict) and entry.get("app") else str(entry)
                        for entry in drifted
                        if (isinstance(entry, dict) and entry.get("app")) or isinstance(entry, str)
                    )
                )
                if apps:
                    eco_res = ecosystem_apply(
                        app_names=apps, profile=active_profile, accent_hex=active_accent, dry_run=False
                    )
                    applied.append({"id": rid, "status": "repaired", "apps": eco_res.get("applied", [])})
                else:
                    skipped.append({"id": rid, "reason": "no drifted apps reported"})

            elif rid == "flatpak-overrides":
                fp_res = manage_flatpak(action="enable", dry_run=False)
                applied.append({"id": rid, "status": "repaired", "flatpak": fp_res.get("status")})

            elif rid == "decoration-fallback":
                _backup_config_files(("kwinrc", "noxforgerc"))
                deco_res = manage_decoration(mode="aurorae", profile=active_profile, dry_run=False)
                applied.append({"id": rid, "status": "repaired", "mode": deco_res.get("mode")})

            elif rid == "stale-user-overrides":
                ovr_res = refresh_stale_user_overrides(
                    active_profile=active_profile,
                    active_accent=active_accent,
                    accent_mode=str(status.get("accent") or "lime"),
                )
                if ovr_res["refreshed"] or ovr_res["removed"]:
                    reload_running_apps(profile=active_profile, accent_hex=active_accent, dry_run=False)
                    applied.append({"id": rid, "status": "repaired", **ovr_res})
                else:
                    skipped.append({"id": rid, "reason": "no stale user-local overrides found"})

            elif rid == "stale-svg-cache":
                rel_res = reload_running_apps(profile=active_profile, accent_hex=active_accent, dry_run=False)
                if rel_res.get("status") == "skipped":
                    skipped.append({"id": rid, "reason": rel_res.get("reason", "live reload skipped")})
                else:
                    applied.append({"id": rid, "status": "repaired", "reloaded": rel_res.get("reloaded", [])})

            else:
                skipped.append({"id": rid, "reason": "unsupported repair id"})
        except Exception as err:
            failed.append({"id": rid, "status": "failed", "error": str(err)})

    if dry_run:
        final_status = "dry-run"
    elif failed and applied:
        final_status = "partial"
    elif failed:
        final_status = "failed"
    elif not applied and skipped:
        final_status = "skipped"
    else:
        final_status = "repaired"
    return {
        "status": final_status,
        "dryRun": dry_run,
        "planned": planned,
        "applied": applied,
        "skipped": skipped,
        "failed": failed,
    }
