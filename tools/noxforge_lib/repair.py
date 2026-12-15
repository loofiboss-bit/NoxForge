"""Safe, reversible opt-in repair engine for NoxForge V22 (noxforge-ctl repair)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from .desktop import (
    get_active_accent_hex,
    get_current_status,
    get_kde_config_dir,
    manage_decoration,
    manage_flatpak,
    reload_running_apps,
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
    "stale-svg-cache",
)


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
        # Allow explicit cache refresh even when doctor didn't flag it.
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
    return planned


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
            if target.is_file() and not bak_file.is_file():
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
                drifted = report.get("ecosystemState", {}).get("configDrift", [])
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

            elif rid == "stale-svg-cache":
                rel_res = reload_running_apps(profile=active_profile, accent_hex=active_accent, dry_run=False)
                applied.append({"id": rid, "status": "repaired", "reloaded": rel_res.get("reloaded", [])})

            else:
                skipped.append({"id": rid, "reason": "unsupported repair id"})
        except Exception as err:
            failed.append({"id": rid, "status": "failed", "error": str(err)})

    final_status = "dry-run" if dry_run else ("partial" if (failed and applied) else ("failed" if failed else "repaired"))
    return {
        "status": final_status,
        "dryRun": dry_run,
        "planned": planned,
        "applied": applied,
        "skipped": skipped,
        "failed": failed,
    }
