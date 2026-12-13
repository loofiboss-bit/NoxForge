"""Artwork/v6/v7 evidence, CLI tooling, and generated-source verification."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from .common import (
    ROOT,
    THEME_ID,
    V6_RELEASE_VERSION,
    ValidationError,
    load_colors,
    load_json,
    png_dimensions,
)


def validate_artwork_evidence(version: str) -> None:
    manifest_path = ROOT / json.loads((ROOT / "distribution/release-manifest.json").read_text())["evidence"]["activeRoot"] / "artwork/artwork-contact-sheets.json"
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


def validate_v6_brand_previews(version: str) -> None:
    manifest = load_json(ROOT / "docs/evidence/v6/brand/preview-manifest.json")
    if (
        not isinstance(manifest, dict)
        or manifest.get("schemaVersion") != 1
        or manifest.get("release") != version
        or manifest.get("phase") != 2
        or manifest.get("kind") != "authentic-offscreen-preview"
        or manifest.get("liveEvidence") is not False
    ):
        raise ValidationError("v6 brand preview identity is invalid")
    sources = manifest.get("sources")
    outputs = manifest.get("outputs")
    if not isinstance(sources, dict) or not isinstance(outputs, dict):
        raise ValidationError("v6 brand preview lineage is incomplete")
    for relative, expected in sources.items():
        path = ROOT / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValidationError(f"v6 brand preview source drift: {relative}")
    expected_outputs = {
        "globalTheme": (
            f"look-and-feel/{THEME_ID}/contents/previews/preview.png",
            (480, 380),
        ),
        "sddm": ("sddm/NoxForge/preview.png", (960, 540)),
    }
    if set(outputs) != set(expected_outputs):
        raise ValidationError("v6 brand preview outputs are incomplete")
    for name, (relative, expected_size) in expected_outputs.items():
        details = outputs[name]
        path = ROOT / relative
        if (
            not isinstance(details, dict)
            or details.get("path") != relative
            or details.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest()
            or png_dimensions(path) != expected_size
        ):
            raise ValidationError(f"v6 brand preview is invalid: {name}")


def validate_v6_north_star(version: str) -> None:
    root = ROOT / "docs/evidence/v6/north-star"
    manifest = load_json(root / "manifest.json")
    if (
        not isinstance(manifest, dict)
        or manifest.get("schemaVersion") != 1
        or manifest.get("release") != version
        or manifest.get("phase") != 1
        or manifest.get("kind") != "rendered-north-star-prototype"
        or manifest.get("prototype") is not True
        or manifest.get("productionRuntime") is not False
        or manifest.get("liveEvidence") is not False
    ):
        raise ValidationError("v6 north-star evidence identity is invalid")
    comparisons = manifest.get("comparisons")
    expected_files = {
        "north-star-qt.png",
        "north-star-plasma.png",
        "north-star-session.png",
        "north-star-tabbox.png",
        "north-star-brand-wallpaper.png",
        "north-star-motion-storyboard.png",
    }
    if (
        not isinstance(comparisons, list)
        or {entry.get("file") for entry in comparisons if isinstance(entry, dict)}
        != expected_files
    ):
        raise ValidationError("v6 north-star comparison matrix is incomplete")
    for entry in comparisons:
        path = root / entry["file"]
        baseline = (root / entry["baseline"]).resolve()
        if (
            not path.is_file()
            or not baseline.is_file()
            or entry.get("status") != "passed"
            or entry.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest()
            or entry.get("baselineSha256")
            != hashlib.sha256(baseline.read_bytes()).hexdigest()
            or png_dimensions(path) != png_dimensions(baseline)
            or entry.get("rootMeanSquareDifference", 0) <= 0
        ):
            raise ValidationError(f"v6 north-star comparison is invalid: {entry['file']}")
    sources = manifest.get("sources")
    if not isinstance(sources, dict) or sources != {
        "tokensSha256": hashlib.sha256((ROOT / "design/tokens.json").read_bytes()).hexdigest(),
        "motionContractSha256": hashlib.sha256(
            (ROOT / "design/motion-contract.json").read_bytes()
        ).hexdigest(),
        "rendererSha256": hashlib.sha256(
            (ROOT / "tools/north_star_renderer.cpp").read_bytes()
        ).hexdigest(),
    }:
        raise ValidationError("v6 north-star source lineage is stale")
    scorecard = manifest.get("scorecard")
    scores = scorecard.get("scores") if isinstance(scorecard, dict) else None
    if (
        not isinstance(scores, dict)
        or scorecard.get("status") != "passed"
        or any(not isinstance(score, int) or score < 4 for score in scores.values())
    ):
        raise ValidationError("v6 north-star scorecard does not meet the phase-one floor")
    public_scorecard = load_json(ROOT / "docs/evidence/v6/visual-scorecard.json")
    categories = (
        public_scorecard.get("categories") if isinstance(public_scorecard, dict) else None
    )
    if (
        not isinstance(categories, dict)
        or set(categories) != set(scores)
        or any(
            category.get("v6Score") != scores[name]
            or category.get("status") != "reviewed-prototype"
            or category.get("evidence") != "north-star/manifest.json"
            for name, category in categories.items()
        )
    ):
        raise ValidationError("v6 visual scorecard is not linked to north-star evidence")


def validate_v6_motion_evidence(version: str) -> None:
    root = ROOT / "docs/evidence/v6/qt-motion"
    manifest = load_json(root / "manifest.json")
    if (
        not isinstance(manifest, dict)
        or manifest.get("schemaVersion") != 1
        or manifest.get("version") != version
        or manifest.get("phase") != 3
        or manifest.get("kind") != "authentic-offscreen-native-qt-motion"
        or manifest.get("liveEvidence") is not False
        or manifest.get("deterministicProgress") != [0, 50, 100]
    ):
        raise ValidationError("v6 native Qt motion evidence identity is invalid")
    renders = manifest.get("renders")
    if (
        not isinstance(renders, list)
        or [render.get("progressPercent") for render in renders] != [0, 50, 100]
    ):
        raise ValidationError("v6 native Qt motion evidence is incomplete")
    hashes = set()
    for render in renders:
        path = ROOT / render.get("path", "")
        if (
            not path.is_file()
            or render.get("width") != 960
            or render.get("height") != 540
            or render.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest()
        ):
            raise ValidationError("v6 native Qt motion render drift")
        hashes.add(render["sha256"])
    if len(hashes) != 3:
        raise ValidationError("v6 native Qt motion states are not visually distinct")
    sources = manifest.get("sources")
    if not isinstance(sources, dict) or len(sources) < 8:
        raise ValidationError("v6 native Qt motion evidence has incomplete source lineage")
    for relative, digest in sources.items():
        path = ROOT / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValidationError(f"v6 native Qt motion source drift: {relative}")
    performance = load_json(root / "performance.json")
    if (
        not isinstance(performance, dict)
        or performance.get("schemaVersion") != 1
        or performance.get("phase") != 3
        or performance.get("result") != "passed"
        or performance.get("baselineCommit")
        != "6a113e71980d106c38a2bbdece6df171c0ae9ed3"
        or performance.get("maximumRatio") != 1.1
        or performance.get("idleTimerExpected") is not False
    ):
        raise ValidationError("v6 native Qt performance evidence identity is invalid")
    metrics = performance.get("metrics")
    if not isinstance(metrics, dict) or set(metrics) != {
        "galleryStartup",
        "controlRendering",
    }:
        raise ValidationError("v6 native Qt performance metrics are incomplete")
    for name, metric in metrics.items():
        if (
            metric.get("result") != "passed"
            or metric.get("ratio", 99) > 1.1
            or len(metric.get("baselineSamplesMs", [])) != 11
            or len(metric.get("currentSamplesMs", [])) != 11
        ):
            raise ValidationError(f"v6 native Qt performance metric failed: {name}")


def validate_v6_session_evidence(version: str) -> None:
    root = ROOT / "docs/evidence/v6/session"
    contract = load_json(ROOT / "design/session-surface-contract.json")
    manifest = load_json(root / "manifest.json")
    if (
        not isinstance(contract, dict)
        or contract.get("schemaVersion") != 2
        or not isinstance(manifest, dict)
        or manifest.get("schemaVersion") != 1
        or manifest.get("release") != version
        or manifest.get("kind") != "authentic-offscreen-qml"
        or manifest.get("authenticQml") is not True
        or manifest.get("liveSession") is not False
        or manifest.get("reviewStatus") != "reviewed-offscreen"
        or manifest.get("captureCount") != 46
    ):
        raise ValidationError("v6 session evidence identity is invalid")

    captures = manifest.get("captures")
    if not isinstance(captures, list) or len(captures) != 46:
        raise ValidationError("v6 session evidence capture matrix is incomplete")
    expected_resolutions = {
        (size["width"], size["height"])
        for size in contract.get("v6ResolutionMatrix", [])
    }
    expected_scenarios = {
        (surface, scenario)
        for surface, scenarios in contract.get("v6ScenarioMatrix", {}).items()
        for scenario in scenarios
    }
    resolution_captures = set()
    scenario_captures = set()
    choreography: dict[str, set[str]] = {}
    choreography_hashes: dict[str, set[str]] = {}
    for capture in captures:
        if not isinstance(capture, dict):
            raise ValidationError("v6 session evidence contains an invalid capture")
        path = root / capture.get("file", "")
        width = capture.get("width")
        height = capture.get("height")
        digest = capture.get("sha256")
        if (
            not path.is_file()
            or not isinstance(width, int)
            or not isinstance(height, int)
            or png_dimensions(path) != (width, height)
            or digest != hashlib.sha256(path.read_bytes()).hexdigest()
        ):
            raise ValidationError(f"v6 session render drift: {capture.get('file')}")
        kind = capture.get("kind")
        surface = capture.get("surface")
        scenario = capture.get("scenario")
        if kind == "resolution":
            resolution_captures.add((surface, width, height))
        elif kind == "scenario":
            if not isinstance(scenario, str) or not scenario.endswith("-end"):
                raise ValidationError("v6 session scenario is not a settled frame")
            scenario_captures.add((surface, scenario.removesuffix("-end")))
        elif kind == "choreography":
            if not isinstance(scenario, str) or not scenario.startswith("standard-"):
                raise ValidationError("v6 session choreography scenario is invalid")
            frame = scenario.removeprefix("standard-")
            choreography.setdefault(surface, set()).add(frame)
            choreography_hashes.setdefault(surface, set()).add(digest)
        else:
            raise ValidationError(f"unknown v6 session evidence kind: {kind}")

    surfaces = set(contract.get("surfaces", {}))
    if resolution_captures != {
        (surface, width, height)
        for surface in surfaces
        for width, height in expected_resolutions
    }:
        raise ValidationError("v6 session four-resolution matrix is incomplete")
    if scenario_captures != expected_scenarios:
        raise ValidationError("v6 session scenario matrix is incomplete")
    for surface in surfaces:
        if choreography.get(surface) != {"start", "mid", "end"}:
            raise ValidationError(f"v6 session choreography is incomplete: {surface}")
        if len(choreography_hashes.get(surface, set())) != 3:
            raise ValidationError(f"v6 session choreography states are not distinct: {surface}")

    sources = manifest.get("sourceHashes")
    if not isinstance(sources, dict) or len(sources) < 18:
        raise ValidationError("v6 session evidence source lineage is incomplete")
    for relative, digest in sources.items():
        path = ROOT / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValidationError(f"v6 session evidence source drift: {relative}")

    performance = load_json(root / "performance.json")
    metric = performance.get("metric") if isinstance(performance, dict) else None
    if (
        not isinstance(performance, dict)
        or performance.get("schemaVersion") != 1
        or performance.get("phase") != 5
        or performance.get("result") != "passed"
        or performance.get("baselineCommit")
        != "6a113e71980d106c38a2bbdece6df171c0ae9ed3"
        or performance.get("maximumRatio") != 1.1
        or not isinstance(metric, dict)
        or metric.get("result") != "passed"
        or metric.get("ratio", 99) > 1.1
        or len(metric.get("baselineSamplesMs", [])) != 11
        or len(metric.get("currentSamplesMs", [])) != 11
    ):
        raise ValidationError("v6 session first-frame performance evidence is invalid")


def validate_v6_edge_evidence(version: str) -> None:
    contract = load_json(ROOT / "design/edge-polish-contract.json")
    root = ROOT / "docs/evidence/v6/edge-polish"
    manifest = load_json(root / "manifest.json")
    if (
        not isinstance(contract, dict)
        or contract.get("schemaVersion") != 1
        or contract.get("version") != version
        or contract.get("phase") != 6
        or not isinstance(manifest, dict)
        or manifest.get("schemaVersion") != 1
        or manifest.get("version") != version
        or manifest.get("phase") != 6
        or manifest.get("kind") != "deterministic-source-optical-review"
        or manifest.get("reviewStatus") != "reviewed-offscreen"
        or manifest.get("liveDecoration") is not False
        or manifest.get("liveDecorationRemainsPhase7") is not True
    ):
        raise ValidationError("v6 edge-polish evidence identity is invalid")

    aurorae = contract.get("aurorae")
    if (
        not isinstance(aurorae, dict)
        or aurorae.get("titleHeight") != 26
        or aurorae.get("buttonSize") != 26
        or aurorae.get("activeMaterial") != "surfaceRaised"
        or aurorae.get("inactiveMaterial") != "surfaceSunken"
        or aurorae.get("coloredGlow") is not False
        or aurorae.get("buttons") != ["menu", "minimize", "maximize", "restore", "close"]
    ):
        raise ValidationError("v6 Aurorae polish contract is invalid")
    theme = ROOT / f"aurorae/{THEME_ID}"
    settings = load_colors(theme / f"{THEME_ID}rc")
    layout = settings["Layout"]
    if (
        layout.get("titleheight") != "26"
        or layout.get("buttonheight") != "26"
        or any(layout.get(key) != "26" for key in (
            "buttonwidth",
            "buttonwidthmenu",
            "buttonwidthminimize",
            "buttonwidthmaximizerestore",
            "buttonwidthclose",
        ))
    ):
        raise ValidationError("v6 Aurorae title or button geometry drifted")
    decoration = (theme / "decoration.svg").read_text(encoding="utf-8")
    for required in (
        "ColorScheme-Raised",
        "ColorScheme-Sunken",
        "ColorScheme-Highlight",
    ):
        if required not in decoration:
            raise ValidationError(f"v6 Aurorae material is missing {required}")
    if "filter=" in decoration:
        raise ValidationError("v6 Aurorae must not use SVG glow or filters")

    icon_contract = contract.get("icons")
    icon_coverage = load_json(ROOT / "icons/NoxForge/coverage.json")
    if not isinstance(icon_contract, dict) or not isinstance(icon_coverage, dict):
        raise ValidationError("v6 icon polish contract is invalid")
    priority_groups = icon_contract.get("priority")
    if not isinstance(priority_groups, dict):
        raise ValidationError("v6 icon priority groups are missing")
    priority = [
        relative
        for group in ("panel", "systemSettings", "dolphin", "session")
        for relative in priority_groups.get(group, [])
    ]
    frozen = icon_contract.get("coverageFrozen")
    if (
        len(priority) != 56
        or len(set(priority)) != 56
        or icon_coverage.get("phase6Priority") != priority_groups
        or icon_coverage.get("phase6ReviewSizes") != [16, 22, 24, 32, 48]
        or not isinstance(frozen, dict)
        or icon_coverage.get("iconCount") != frozen.get("scalable")
        or icon_coverage.get("opticalCount") != frozen.get("optical")
        or len(icon_coverage.get("runtimeFixture", [])) != frozen.get("runtimeFixture")
        or not set(priority).issubset(icon_coverage.get("runtimeFixture", []))
    ):
        raise ValidationError("v6 priority icon inventory or frozen coverage drifted")

    cursor_contract = contract.get("cursors")
    cursor_coverage = load_json(ROOT / "cursors/NoxForge-Cursors/coverage.json")
    if (
        not isinstance(cursor_contract, dict)
        or not isinstance(cursor_coverage, dict)
        or cursor_contract.get("physicalSizes") != [24, 32, 48]
        or cursor_contract.get("outlineWidth") != 1.75
        or cursor_contract.get("hotspotsFrozen") is not True
        or cursor_coverage.get("sizes") != cursor_contract.get("physicalSizes")
        or cursor_coverage.get("animations", {}).get("wait")
        != cursor_contract.get("animation")
        or cursor_coverage.get("animations", {}).get("progress")
        != cursor_contract.get("animation")
    ):
        raise ValidationError("v6 cursor optical contract drifted")

    sound_contract = contract.get("sound")
    sound_root = ROOT / "sounds/NoxForge"
    sound_digest = hashlib.sha256()
    for path in sorted(candidate for candidate in sound_root.rglob("*") if candidate.is_file()):
        sound_digest.update(path.relative_to(sound_root).as_posix().encode())
        sound_digest.update(b"\0")
        sound_digest.update(path.read_bytes())
    if (
        not isinstance(sound_contract, dict)
        or sound_contract.get("policy") != "unchanged"
        or sound_digest.hexdigest() != sound_contract.get("treeSha256")
    ):
        raise ValidationError("Phase 6 must keep the qualified sound theme unchanged")

    expected_outputs = set(contract.get("evidence", {}).get("outputs", []))
    outputs = manifest.get("outputs")
    if not isinstance(outputs, dict) or set(outputs) != expected_outputs:
        raise ValidationError("v6 edge-polish output matrix is incomplete")
    for relative, details in outputs.items():
        path = ROOT / relative
        if (
            not path.is_file()
            or details.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest()
            or png_dimensions(path) != (details.get("width"), details.get("height"))
        ):
            raise ValidationError(f"v6 edge-polish output drift: {relative}")

    sources = manifest.get("sourceHashes")
    if not isinstance(sources, dict) or len(sources) < 100:
        raise ValidationError("v6 edge-polish evidence source lineage is incomplete")
    for relative, digest in sources.items():
        path = ROOT / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValidationError(f"v6 edge-polish source drift: {relative}")


def validate_v6_phase7_evidence(version: str) -> None:
    accessibility = load_json(ROOT / "docs/evidence/v6/accessibility-review.json")
    if (
        not isinstance(accessibility, dict)
        or accessibility.get("schemaVersion") != 1
        or accessibility.get("version") != version
        or accessibility.get("phase") != 7
        or accessibility.get("reviewStatus") != "passed"
        or accessibility.get("liveInteraction") is not False
        or accessibility.get("hardcodedRuntimeFontFamilies") != []
    ):
        raise ValidationError("v6 Phase 7 accessibility evidence identity is invalid")
    reviews = accessibility.get("reviews")
    if not isinstance(reviews, dict) or not reviews or not all(reviews.values()):
        raise ValidationError("v6 Phase 7 accessibility review is incomplete")
    preference = accessibility.get("highContrastPreference")
    if (
        not isinstance(preference, dict)
        or preference.get("preference") not in {"NoPreference", "HighContrast"}
        or preference.get("result") not in {"passed", "not-exposed"}
        or (preference.get("preference") == "NoPreference"
            and preference.get("result") != "not-exposed")
    ):
        raise ValidationError("v6 Phase 7 high-contrast observation is not truthful")
    for pair in accessibility.get("contrastPairs", {}).values():
        if pair.get("actual", 0) < pair.get("minimum", 999):
            raise ValidationError("v6 Phase 7 contrast evidence contains a failed pair")

    performance = load_json(ROOT / "docs/evidence/v6/performance.json")
    if (
        not isinstance(performance, dict)
        or performance.get("schemaVersion") != 1
        or performance.get("version") != version
        or performance.get("phase") != 7
        or performance.get("result") != "passed"
        or performance.get("baselineCommit")
        != "6a113e71980d106c38a2bbdece6df171c0ae9ed3"
        or performance.get("maximumRatio") != 1.1
    ):
        raise ValidationError("v6 Phase 7 performance evidence identity is invalid")
    metrics = performance.get("metrics")
    if (
        not isinstance(metrics, dict)
        or set(metrics) != {"galleryStartup", "controlRendering", "qmlFirstFrame"}
    ):
        raise ValidationError("v6 Phase 7 performance metrics are incomplete")
    for metric in metrics.values():
        if metric.get("result") != "passed" or metric.get("ratio", 99) > 1.1:
            raise ValidationError("v6 Phase 7 performance metric failed")
    stress = performance.get("motionStress")
    if (
        not isinstance(stress, dict)
        or stress.get("result") != "passed"
        or stress.get("cycles") != 500
        or stress.get("failedCases") != 0
        or stress.get("idleTimerActive") is not False
        or stress.get("trackedWidgetsAfterCleanup") != 0
        or stress.get("heapGrowthBytes", -1) < 0
        or stress.get("heapGrowthBytes", 999999999)
        > stress.get("heapGrowthLimitBytes", -1)
    ):
        raise ValidationError("v6 Phase 7 motion stress evidence failed")


def validate_historical_v7_tooling(version: str) -> None:
    required = (
        ROOT / "scripts/build.py",
        ROOT / "scripts/release-check.py",
        ROOT / "scripts/sync_version.py",
        ROOT / "scripts/generate_design_system.py",
        ROOT / "scripts/check_v7_aurorae.py",
        ROOT / "scripts/check_v7_icons.py",
        ROOT / "scripts/check_v7_style.py",
        ROOT / "scripts/check_v7_sessions.py",
        ROOT / "scripts/check_v7_assets.py",
        ROOT / "scripts/check_v7_diagnostics.py",
        ROOT / "scripts/check_v7_candidate.py",
        ROOT / "scripts/prepare_v7_candidate.py",
        ROOT / "scripts/run_python_tests.py",
        ROOT / "scripts/render_v6_north_star.py",
        ROOT / "scripts/render_v6_previews.py",
        ROOT / "scripts/render_v6_motion_evidence.py",
        ROOT / "scripts/check_v6_phase3_sanitizers.py",
        ROOT / "scripts/measure_v6_phase3_performance.py",
        ROOT / "scripts/render_v6_session_evidence.py",
        ROOT / "scripts/measure_v6_phase5_performance.py",
        ROOT / "scripts/render_v6_edge_evidence.py",
        ROOT / "scripts/check_v6_accessibility.py",
        ROOT / "scripts/measure_v6_phase7_performance.py",
        ROOT / "scripts/install.sh",
        ROOT / "scripts/uninstall.sh",
        ROOT / "scripts/install-system.sh",
        ROOT / "scripts/uninstall-system.sh",
        ROOT / "docs/QUICKSTART.md",
        ROOT / "docs/INSTALL_FEDORA.md",
        ROOT / "docs/TROUBLESHOOTING.md",
        ROOT / "docs/MANUAL_TESTING.md",
        ROOT / "docs/NOXFORGE_V7_PLAN.md",
        ROOT / "docs/releases/v7.0.0.md",
        ROOT / "docs/evidence/v5/qualification.json",
        ROOT / "docs/evidence/v6/qualification.json",
        ROOT / "docs/evidence/v6/baseline/manifest.json",
        ROOT / "docs/evidence/v6/north-star/manifest.json",
        ROOT / "docs/evidence/v6/brand/preview-manifest.json",
        ROOT / "docs/evidence/v6/qt-motion/manifest.json",
        ROOT / "docs/evidence/v6/qt-motion/performance.json",
        ROOT / "docs/evidence/v6/session/manifest.json",
        ROOT / "docs/evidence/v6/session/performance.json",
        ROOT / "docs/evidence/v6/edge-polish/manifest.json",
        ROOT / "docs/evidence/v6/accessibility-review.json",
        ROOT / "docs/evidence/v6/performance.json",
        ROOT / "docs/evidence/v6/automated-gate.md",
        ROOT / "docs/evidence/v6/public-readback.json",
        ROOT / "docs/evidence/v7/phase0-baseline.json",
        ROOT / "docs/evidence/v7/qualification.json",
        ROOT / "docs/evidence/v7/aurorae/phase1.json",
        ROOT / "docs/evidence/v7/candidate/phase8.json",
        ROOT / "design/v7-candidate-contract.json",
        ROOT / "packaging/noxforge.spec",
        ROOT / "tools/noxforge-doctor",
    )
    missing = [path.relative_to(ROOT) for path in required if not path.is_file()]
    if missing:
        raise ValidationError(f"missing phase 4 tooling or documentation: {missing}")
    install_text = (ROOT / "scripts/install.sh").read_text(encoding="utf-8")
    uninstall_text = (ROOT / "scripts/uninstall.sh").read_text(encoding="utf-8")
    for option in ("--user", "--dry-run"):
        if option not in install_text or option not in uninstall_text:
            raise ValidationError(f"install and uninstall must support {option}")
    system_install = (ROOT / "scripts/install-system.sh").read_text(encoding="utf-8")
    system_uninstall = (ROOT / "scripts/uninstall-system.sh").read_text(encoding="utf-8")
    for option in ("--system", "--dry-run"):
        if option not in system_install or option not in system_uninstall:
            raise ValidationError(f"system install and uninstall must support {option}")
    forbidden = ("sudo", "kwriteconfig", "qdbus", "systemctl", "plasmashell --replace", "plasma-apply-")
    for command in forbidden:
        if command in install_text or command in uninstall_text:
            raise ValidationError(f"install tooling must not execute live-setting command {command!r}")
        if command in system_install or command in system_uninstall:
            raise ValidationError(f"system tooling must not execute live-setting command {command!r}")
    checklist = (ROOT / "docs/MANUAL_TESTING.md").read_text(encoding="utf-8")
    if (
        "docs/evidence/v7/qualification.json" not in checklist
        or "pending" not in checklist.lower()
    ):
        raise ValidationError("manual graphical checks must use the active structured v7 evidence manifest")
    evidence_root = ROOT / "docs/evidence/v5"
    evidence = load_json(evidence_root / "qualification.json")
    if not isinstance(evidence, dict) or evidence.get("schemaVersion") != 2:
        raise ValidationError("v5 evidence manifest must use schema version 2")
    release_state = evidence.get("releaseState")
    if release_state not in {"development", "release"}:
        raise ValidationError("v5 evidence manifest has an invalid release state")
    candidate = evidence.get("candidate")
    if not isinstance(candidate, dict) or candidate.get("version") != "5.0.0":
        raise ValidationError("historical v5 evidence candidate version drift")
    if not isinstance(candidate.get("worktreeDirty"), bool):
        raise ValidationError("v5 evidence candidate must record worktreeDirty")
    release_contract = evidence.get("releaseContract")
    expected_asset_kinds = {
        "source-archive",
        "source-rpm",
        "binary-rpm",
        "qualification",
        "automated-gate",
        "checksums",
    }
    if (
        not isinstance(release_contract, dict)
        or release_contract.get("assetCount") != 6
        or set(release_contract.get("assetKinds", [])) != expected_asset_kinds
    ):
        raise ValidationError("v5 evidence manifest must define the six-asset release contract")
    if release_state == "development":
        if not str(candidate["version"]).endswith("-dev"):
            raise ValidationError("development evidence requires a -dev version")
        if any(candidate.get(field) is not None for field in ("sourceCommit", "package")):
            raise ValidationError("development evidence must not invent a release commit or package")
        if candidate.get("sourceRef") != "main" or candidate.get("artifacts") != []:
            raise ValidationError("development evidence must target main with no release artifacts")
    else:
        source_commit = candidate.get("sourceCommit")
        if str(candidate["version"]).endswith("-dev"):
            raise ValidationError("release evidence requires a stable version")
        if candidate.get("sourceRef") != f"v{candidate['version']}":
            raise ValidationError("release evidence tag does not match its version")
        if not isinstance(source_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", source_commit):
            raise ValidationError("release evidence requires an exact source commit")
        if not isinstance(candidate.get("package"), str) or not candidate["package"]:
            raise ValidationError("release evidence requires a package description")
        if not isinstance(candidate.get("artifacts"), list) or len(candidate["artifacts"]) != 6:
            raise ValidationError("release evidence requires exactly six artifacts")
    cases = evidence.get("liveCases") if isinstance(evidence, dict) else None
    if not isinstance(cases, list) or len(cases) < 16:
        raise ValidationError("v5 evidence manifest does not contain the required live matrix")
    allowed_results = {"passed", "failed", "blocked", "not-applicable"}
    for case in cases:
        if not isinstance(case, dict) or case.get("result") not in allowed_results:
            raise ValidationError("v5 evidence manifest has an invalid live result")
        if case.get("result") == "blocked" and not case.get("blocker"):
            raise ValidationError("blocked live evidence must record its blocker")
        if case.get("result") == "passed":
            linked = case.get("evidence")
            if not isinstance(linked, str) or not (
                evidence_root / linked
            ).is_file():
                raise ValidationError("passed live evidence must link a real evidence file")
    automated = evidence.get("automatedEvidence")
    if not isinstance(automated, dict) or automated.get("result") not in allowed_results:
        raise ValidationError("v5 automated evidence has an invalid result")
    if automated.get("result") == "passed":
        linked = automated.get("evidence")
        if not isinstance(linked, str) or not (evidence_root / linked).is_file():
            raise ValidationError("passed automated evidence must link a real evidence file")
    elif automated.get("result") == "blocked" and not automated.get("blocker"):
        raise ValidationError("blocked automated evidence must record its blocker")

    v6 = load_json(ROOT / "docs/evidence/v6/qualification.json")
    v6_version = V6_RELEASE_VERSION
    if (
        not isinstance(v6, dict)
        or v6.get("schemaVersion") != 2
        or v6.get("releaseState") not in {"candidate", "release"}
    ):
        raise ValidationError("v6 qualification identity is invalid")
    v6_candidate = v6.get("candidate")
    expected_artifacts = {
        "automated-gate.md",
        f"noxforge-{v6_version}.tar.xz",
        f"noxforge-{v6_version}-1.fc44.src.rpm",
        f"noxforge-{v6_version}-1.fc44.x86_64.rpm",
        "qualification.json",
        "SHA256SUMS",
    }
    if (
        not isinstance(v6_candidate, dict)
        or v6_candidate.get("version") != v6_version
        or v6_candidate.get("sourceRef") != f"v{v6_version}"
        or v6_candidate.get("package") != f"noxforge-{v6_version}-1.fc44.x86_64.rpm"
        or set(v6_candidate.get("artifacts", [])) != expected_artifacts
    ):
        raise ValidationError("v6 candidate metadata is incomplete")
    v6_release_contract = v6.get("releaseContract")
    if (
        not isinstance(v6_release_contract, dict)
        or v6_release_contract.get("assetCount") != 6
        or set(v6_release_contract.get("assetKinds", [])) != expected_asset_kinds
    ):
        raise ValidationError("v6 qualification must preserve the six-asset contract")
    if v6["releaseState"] == "candidate":
        if (
            v6_candidate.get("sourceCommit") is not None
            or v6_candidate.get("worktreeDirty") is not None
            or not isinstance(v6.get("releaseBlockers"), list)
            or len(v6["releaseBlockers"]) < 4
        ):
            raise ValidationError("v6 local candidate must keep remote/tag state blocked")
    else:
        if (
            not isinstance(v6_candidate.get("sourceCommit"), str)
            or not re.fullmatch(r"[0-9a-f]{40}", v6_candidate["sourceCommit"])
            or v6_candidate.get("worktreeDirty") is not False
        ):
            raise ValidationError("v6 release evidence requires exact clean tag lineage")
    policy = v6.get("evidencePolicy")
    if (
        not isinstance(policy, dict)
        or policy.get("v5ResultsPromoted") is not False
        or policy.get("offscreenIsLiveEvidence") is not False
        or policy.get("unavailableCasesRemainBlocked") is not True
    ):
        raise ValidationError("v6 evidence policy is invalid")
    v6_automated = v6.get("automatedEvidence")
    if (
        not isinstance(v6_automated, dict)
        or v6_automated.get("result") != "passed"
        or not isinstance(v6_automated.get("evidence"), str)
        or not (
            ROOT / "docs/evidence/v6" / v6_automated["evidence"]
        ).is_file()
    ):
        raise ValidationError("v6 automated candidate evidence is invalid")
    automated_cases = v6.get("automatedCases")
    if not isinstance(automated_cases, list) or not automated_cases:
        raise ValidationError("v6 automatedCases are missing")
    for case in automated_cases:
        if (
            not isinstance(case, dict)
            or case.get("status") not in {"pending", "blocked", "passed"}
            or not case.get("reason")
        ):
            raise ValidationError("v6 automatedCases contain an invalid result")
        if case.get("status") == "passed":
            linked = case.get("evidence")
            if not isinstance(linked, str) or not (
                ROOT / "docs/evidence/v6" / linked
            ).is_file():
                raise ValidationError("passed v6 automated evidence must link a real file")
    live_cases = v6.get("liveCases")
    if not isinstance(live_cases, list) or not live_cases:
        raise ValidationError("v6 liveCases are missing")
    for case in live_cases:
        if (
            not isinstance(case, dict)
            or case.get("status") not in {"pending", "blocked", "passed"}
            or not case.get("reason")
        ):
            raise ValidationError("v6 liveCases contain an invalid result")
        if case.get("status") == "passed":
            linked = case.get("evidence")
            if not isinstance(linked, str) or not (
                ROOT / "docs/evidence/v6" / linked
            ).is_file():
                raise ValidationError("passed v6 live evidence must link a real file")

    v7 = load_json(ROOT / "docs/evidence/v7/qualification.json")
    if (
        not isinstance(v7, dict)
        or v7.get("schemaVersion") != 2
        or v7.get("releaseState") != "release"
        or v7.get("releaseReady") is not True
    ):
        raise ValidationError("v7 qualification identity is invalid")
    v7_candidate = v7.get("candidate")
    if (
        not isinstance(v7_candidate, dict)
        or v7_candidate.get("version") != version
        or not isinstance(v7_candidate.get("sourceCommit"), str)
        or not re.fullmatch(r"[0-9a-f]{40}", v7_candidate["sourceCommit"])
        or v7_candidate.get("sourceRef") != f"v{version}"
        or v7_candidate.get("worktreeDirty") is not False
        or v7_candidate.get("package") != f"noxforge-{version}-1.fc44.x86_64.rpm"
        or not isinstance(v7_candidate.get("artifacts"), list)
        or len(v7_candidate["artifacts"]) != 6
    ):
        raise ValidationError("v7 stable candidate metadata is invalid")
    v7_policy = v7.get("evidencePolicy")
    if (
        not isinstance(v7_policy, dict)
        or v7_policy.get("v6ResultsPromoted") is not False
        or v7_policy.get("offscreenIsLiveEvidence") is not False
        or v7_policy.get("mandatoryCasesRequireComposedEvidence") is not True
        or v7_policy.get("physicalLimitationsRemainUnclaimed") is not True
    ):
        raise ValidationError("v7 evidence policy is invalid")
    v7_live = v7.get("liveCases")
    if not isinstance(v7_live, list) or not v7_live:
        raise ValidationError("v7 live matrix is missing")
    allowed_v7 = {"pending", "blocked", "failed", "passed", "not-applicable"}
    for case in v7_live:
        if (
            not isinstance(case, dict)
            or case.get("status") not in allowed_v7
            or not case.get("reason")
        ):
            raise ValidationError("v7 live matrix contains an invalid result")
    required_live = {
        "aurorae-maximized-scaling",
        "core-icon-visibility",
        "application-cohesion",
        "plasma-shell-matrix",
        "session-surfaces",
        "accessibility-input",
    }
    live_by_id = {case.get("id"): case for case in v7_live}
    if not required_live <= set(live_by_id) or any(
        live_by_id[case_id].get("status") != "passed" for case_id in required_live
    ):
        raise ValidationError("v7 mandatory composed live cases must pass")
    if v7.get("releaseBlockers") != []:
        raise ValidationError("qualified v7 release must not retain release blockers")
    p0 = [case for case in v7_live if case.get("priority") == "P0"]
    if not p0 or any(case.get("status") != "passed" for case in p0):
        raise ValidationError("v7 P0 release cases must be closed by composed evidence")


def validate_tooling(version: str) -> None:
    """Validate active V8 tooling without reinterpreting historical evidence."""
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
        raise ValidationError(f"missing active V8 tooling or documentation: {missing}")
    issue_templates = sorted((ROOT / ".github/ISSUE_TEMPLATE").glob("*.yml"))
    if len(issue_templates) != 4:
        raise ValidationError("V8 requires exactly four focused issue templates")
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
        raise ValidationError("V8 evidence policy must keep offscreen separate from live")


def validate_historical_v7_generated_sources(version: str) -> None:
    scripts = [
        "scripts/sync_version.py",
        "scripts/generate_design_system.py",
        "scripts/generate_plasma_svgs.py",
        "scripts/generate_visual_assets.py",
        "scripts/generate_cursors.py",
        "scripts/generate_sound_theme.py",
        "scripts/render_wallpaper.py",
        "scripts/render_artwork_evidence.py",
        "scripts/check_v7_aurorae.py",
        "scripts/check_v7_icons.py",
        "scripts/check_v7_style.py",
        "scripts/check_v7_sessions.py",
        "scripts/check_v7_assets.py",
        "scripts/check_v7_diagnostics.py",
        "scripts/check_v7_candidate.py",
    ]
    if version == V6_RELEASE_VERSION:
        scripts.extend(
            [
                "scripts/capture_v6_baseline.py",
                "scripts/render_v6_north_star.py",
                "scripts/render_v6_previews.py",
                "scripts/render_v6_motion_evidence.py",
                "scripts/measure_v6_phase3_performance.py",
                "scripts/render_v6_session_evidence.py",
                "scripts/measure_v6_phase5_performance.py",
                "scripts/render_v6_edge_evidence.py",
                "scripts/check_v6_accessibility.py",
                "scripts/measure_v6_phase7_performance.py",
            ]
        )
    for script in scripts:
        result = subprocess.run(
            [sys.executable, str(ROOT / script), "--check"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise ValidationError(f"generated source drift in {script}: {detail}")
    raster = subprocess.run(
        [sys.executable, str(ROOT / "scripts/check_plasma_rasters.py")],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if raster.returncode != 0:
        raise ValidationError(f"Plasma raster matrix failed: {(raster.stderr or raster.stdout).strip()}")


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
