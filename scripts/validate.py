#!/usr/bin/env python3
"""Validate NoxForge sources and package contracts using the standard library."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from noxforge_checks import (  # noqa: E402,F401
    COLOR_KEYS,
    COLOR_SECTIONS,
    PACKAGE_ROOTS,
    PLASMA_STATES,
    POSITIONS,
    REPOSITORY_URL,
    ROOT,
    SEMVER,
    THEME_ID,
    V6_RELEASE_VERSION,
    ValidationError,
    contrast_ratio,
    frame_base_paint,
    load_colors,
    load_json,
    png_dimensions,
    relative_luminance,
    rgb_hex,
    svg_ids,
    validate_artwork_evidence,
    validate_aurorae,
    validate_color_scheme,
    validate_color_schemes,
    validate_css_and_svg_guards,
    validate_cursors,
    validate_generated_sources,
    validate_gtk_css_contracts,
    validate_historical_v7_generated_sources,
    validate_historical_v7_tooling,
    validate_icons,
    validate_json_and_xml,
    validate_kf6svg_and_svgz_contracts,
    validate_konsole,
    validate_look_and_feel,
    validate_metadata,
    validate_motion_contract,
    validate_no_package_symlinks,
    validate_plasma_style,
    validate_qml_design_consumers,
    validate_qml_variants,
    validate_repository_urls,
    validate_sddm,
    validate_sounds,
    validate_tabbox,
    validate_tokens,
    validate_tooling,
    validate_union_css_contracts,
    validate_v6_brand_previews,
    validate_v6_edge_evidence,
    validate_v6_motion_evidence,
    validate_v6_north_star,
    validate_v6_phase7_evidence,
    validate_v6_session_evidence,
    validate_version,
    validate_wallpaper,
)

VALIDATION_STEPS = (
    ("version", "Validate root VERSION semver", lambda ctx: ctx.setdefault("version", validate_version())),
    ("tokens", "Validate design/tokens.json schema and structure", lambda ctx: ctx.setdefault("tokens", validate_tokens(str(ctx.get("version") or validate_version())))),
    ("motion_contract", "Validate motion contracts and reduced-motion spec", lambda ctx: validate_motion_contract(dict(ctx.get("tokens") or validate_tokens(str(ctx.get("version") or validate_version()))), str(ctx.get("version") or validate_version()))),
    ("color_schemes", "Validate color schemes and parity", lambda _ctx: validate_color_schemes()),
    ("konsole", "Validate Konsole color schemes", lambda _ctx: validate_konsole()),
    ("metadata", "Validate desktop metadata and versions", lambda ctx: validate_metadata(str(ctx.get("version") or validate_version()))),
    ("repository_urls", "Validate repository URLs across manifests", lambda _ctx: validate_repository_urls()),
    ("plasma_style", "Validate plasma desktoptheme SVGs and states", lambda _ctx: validate_plasma_style()),
    ("look_and_feel", "Validate look-and-feel package structure", lambda ctx: validate_look_and_feel(str(ctx.get("version") or validate_version()))),
    ("qml_variants", "Validate QML variants against canonical qml/shared sources", lambda _ctx: validate_qml_variants()),
    ("tabbox", "Validate KWin TabBox switcher packages", lambda ctx: validate_tabbox(str(ctx.get("version") or validate_version()))),
    ("aurorae", "Validate Aurorae window decoration packages", lambda ctx: validate_aurorae(str(ctx.get("version") or validate_version()))),
    ("css_and_svg_guards", "Validate GTK/Union CSS syntax and KF6Svg/SVGZ parity", lambda _ctx: validate_css_and_svg_guards()),
    ("icons", "Validate icon themes and symlinks", lambda _ctx: validate_icons()),
    ("cursors", "Validate cursor theme definitions", lambda _ctx: validate_cursors()),
    ("sounds", "Validate sound theme index and audio formats", lambda _ctx: validate_sounds()),
    ("sddm", "Validate SDDM themes and metadata", lambda ctx: validate_sddm(str(ctx.get("version") or validate_version()))),
    ("wallpaper", "Validate wallpaper packages and resolutions", lambda ctx: validate_wallpaper(str(ctx.get("version") or validate_version()))),
    ("artwork_evidence", "Validate artwork evidence and render hashes", lambda ctx: validate_artwork_evidence(str(ctx.get("version") or validate_version()))),
    ("tooling", "Validate CLI tools and scripts", lambda ctx: validate_tooling(str(ctx.get("version") or validate_version()))),
    ("generated_sources", "Validate generated sources and build artifacts", lambda ctx: validate_generated_sources(str(ctx.get("version") or validate_version()))),
    ("json_and_xml", "Validate JSON and XML syntax across repository", lambda _ctx: validate_json_and_xml()),
    ("no_package_symlinks", "Validate absence of forbidden package symlinks", lambda _ctx: validate_no_package_symlinks()),
)


def validate(progress: bool = True, only: list[str] | tuple[str, ...] | None = None) -> None:
    if only:
        step_dict = {name: (desc, fn) for name, desc, fn in VALIDATION_STEPS}
        selected_names: list[str] = []
        for item in only:
            for sub in item.split(","):
                sub = sub.strip()
                if sub:
                    if sub not in step_dict:
                        raise ValidationError(f"unknown validation check: {sub!r}. Use --list to see available checks.")
                    selected_names.append(sub)
        active_steps = [(name, *step_dict[name]) for name in selected_names]
    else:
        active_steps = list(VALIDATION_STEPS)

    total = len(active_steps)
    ctx: dict[str, object] = {}
    t_start = time.perf_counter()

    for idx, (name, _desc, fn) in enumerate(active_steps, 1):
        t0 = time.perf_counter()
        if progress:
            print(f"[{idx:2d}/{total}] {name:<22} ... ", end="", flush=True)
        try:
            fn(ctx)
            dt = time.perf_counter() - t0
            if progress:
                print(f"ok ({dt:.2f}s)")
        except Exception as error:
            dt = time.perf_counter() - t0
            if progress:
                print(f"FAILED ({dt:.2f}s)")
            raise error

    if progress:
        total_time = time.perf_counter() - t_start
        print(f"All {total} validation checks passed in {total_time:.2f}s")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate NoxForge sources and package contracts.")
    parser.add_argument("--only", action="append", help="run only specified check(s), comma-separated or repeatable")
    parser.add_argument("--list", action="store_true", help="list all available check names and exit")
    parser.add_argument("-q", "--quiet", action="store_true", help="suppress step progress output")
    parsed = parser.parse_args(argv)

    if parsed.list:
        print("Available validation checks:")
        for name, desc, _ in VALIDATION_STEPS:
            print(f"  {name:<22} - {desc}")
        return 0

    try:
        validate(progress=not parsed.quiet, only=parsed.only)
    except (OSError, ValidationError) as error:
        print(f"validation failed: {error}", file=sys.stderr)
        return 1
    print("NoxForge validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
