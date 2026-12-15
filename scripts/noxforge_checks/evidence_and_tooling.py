"""Artwork evidence, CLI tooling, and generated-source verification."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys

from .common import (
    ROOT,
    ValidationError,
    load_json,
    png_dimensions,
)


def validate_artwork_evidence(version: str) -> None:
    manifest_path = (
        ROOT
        / json.loads((ROOT / "distribution/release-manifest.json").read_text())["evidence"]["activeRoot"]
        / "artwork/artwork-contact-sheets.json"
    )
    manifest = load_json(manifest_path)
    if (
        not isinstance(manifest, dict)
        or manifest.get("schemaVersion") != 2
        or manifest.get("release") != version
        or manifest.get("phase") != 2
        or manifest.get("reviewStatus") != "reviewed-offscreen"
        or manifest.get("liveEvidence") is not False
        or manifest.get("originalEditable") is not True
    ):
        raise ValidationError("Phase 2 artwork contact-sheet manifest is invalid")
    assertions = manifest.get("reviewAssertions")
    if not isinstance(assertions, list) or len(assertions) < 4:
        raise ValidationError("Phase 2 artwork review assertions are incomplete")
    for section in ("sources", "sheets"):
        entries = manifest.get(section)
        if not isinstance(entries, dict) or not entries:
            raise ValidationError(f"Phase 2 artwork {section} hashes are missing")
        for relative, expected in entries.items():
            path = ROOT / relative
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValidationError(f"Phase 2 artwork evidence hash mismatch: {relative}")
    if len(manifest["sheets"]) != 4:
        raise ValidationError("Phase 2 requires four reviewed contact sheets")
    optical = manifest.get("brandOpticalRenders")
    if (
        not isinstance(optical, dict)
        or set(optical) != {"16", "24", "48", "128", "512"}
        or any(
            details.get("width") != int(size)
            or details.get("height") != round(int(size) * 0.75)
            or not re.fullmatch(r"[0-9a-f]{64}", details.get("sha256", ""))
            for size, details in optical.items()
        )
    ):
        raise ValidationError("Phase 2 optical-size render evidence is incomplete")
    for relative in manifest["sheets"]:
        width, height = png_dimensions(ROOT / relative)
        minimum_height = 120 if relative.endswith("artwork-brand-optical-sizes.png") else 200
        if width < 400 or height < minimum_height:
            raise ValidationError(f"Phase 2 artwork contact sheet is too small: {relative}")


def validate_tooling(version: str) -> None:
    """Validate active NoxForge tooling and documentation contracts."""
    required = (
        ROOT / "scripts/build.py",
        ROOT / "scripts/build_store_packages.py",
        ROOT / "scripts/check_store_kpackages.py",
        ROOT / "scripts/validate_store_packages.py",
        ROOT / "scripts/validate_release_manifest.py",
        ROOT / "scripts/release-check.py",
        ROOT / "scripts/sync_version.py",
        ROOT / "scripts/run_python_tests.py",
        ROOT / "scripts/install.sh",
        ROOT / "scripts/uninstall.sh",
        ROOT / "scripts/install-system.sh",
        ROOT / "scripts/uninstall-system.sh",
        ROOT / "docs/QUICKSTART.md",
        ROOT / "docs/INSTALL_FEDORA.md",
        ROOT / "docs/INSTALL_PORTABLE.md",
        ROOT / "docs/INSTALL_ARCH.md",
        ROOT / "docs/DOCTOR_MANUAL.md",
        ROOT / "docs/TROUBLESHOOTING.md",
        ROOT / "docs/MANUAL_TESTING.md",
        ROOT / json.loads((ROOT / "distribution/release-manifest.json").read_text())["release"]["activePlan"],
        ROOT / "distribution/release-manifest.json",
        ROOT / "distribution/kde-store/package-manifest.json",
        ROOT / "media/manifest.json",
        ROOT / "packaging/noxforge.spec",
        ROOT / "packaging/arch/PKGBUILD",
        ROOT / "packaging/arch/.SRCINFO",
        ROOT / "tools/noxforge-doctor",
    )
    missing = [path.relative_to(ROOT) for path in required if not path.is_file()]
    if missing:
        raise ValidationError(f"missing active NoxForge tooling or documentation: {missing}")
    issue_templates = sorted((ROOT / ".github/ISSUE_TEMPLATE").glob("*.yml"))
    if len(issue_templates) != 4:
        raise ValidationError("repository requires exactly four focused issue templates")
    install_text = (ROOT / "scripts/install.sh").read_text(encoding="utf-8")
    uninstall_text = (ROOT / "scripts/uninstall.sh").read_text(encoding="utf-8")
    for option in ("--user", "--dry-run"):
        if option not in install_text or option not in uninstall_text:
            raise ValidationError(f"install and uninstall must support {option}")
    for forbidden in ("sudo", "kwriteconfig", "qdbus", "systemctl", "plasmashell --replace", "plasma-apply-"):
        if forbidden in install_text or forbidden in uninstall_text:
            raise ValidationError(f"portable tooling must not execute live-setting command {forbidden!r}")
    manifest = load_json(ROOT / "distribution/release-manifest.json")
    if manifest.get("release", {}).get("version") != version:
        raise ValidationError("release manifest version drift")
    if manifest.get("evidence", {}).get("policy", {}).get("offscreenIsLiveEvidence") is not False:
        raise ValidationError("evidence policy must keep offscreen separate from live")


def validate_generated_sources(version: str) -> None:
    scripts = [
        ("scripts/sync_version.py", "--check"),
        ("scripts/generate_design_system.py", "--check"),
        ("scripts/generate_plasma_svgs.py", "--check"),
        ("scripts/generate_visual_assets.py", "--check"),
        ("scripts/generate_cursors.py", "--check"),
        ("scripts/generate_sound_theme.py", "--check"),
        ("scripts/render_wallpaper.py", "--check"),
        ("scripts/check_plasma_rasters.py",),
        ("scripts/validate_release_manifest.py",),
    ]
    for command in scripts:
        result = subprocess.run(
            [sys.executable, str(ROOT / command[0]), *command[1:]],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise ValidationError(f"generated source drift in {command[0]}: {detail}")
