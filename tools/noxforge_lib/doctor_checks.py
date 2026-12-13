"""Modular read-only diagnostic checks for noxforge-doctor."""

from __future__ import annotations

import configparser
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

THEME_ID = "io.github.loofiboss.noxforge.desktop"
THEME_OBSIDIAN_ID = "io.github.loofiboss.noxforge.obsidian.desktop"
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
GRAPHITE_SURFACE = "#141E25"
OBSIDIAN_SURFACE = "#000000"
V15_SIGNAL_SUITE = (
    "status/network-wireless-connected-00.svg",
    "status/network-wireless-connected-25.svg",
    "status/network-wireless-connected-50.svg",
    "status/network-wireless-connected-75.svg",
    "status/network-wireless-connected-100.svg",
    "status/network-wireless-acquiring.svg",
    "status/network-wireless-locked.svg",
    "status/network-wireless-hotspot.svg",
    "status/network-wireless-disconnected.svg",
    "status/battery-000.svg",
    "status/battery-100.svg",
)


def data_roots(root: Path) -> list[Path]:
    if root != Path("/"):
        if any((root / name).is_dir() for name in ("noxforge", "plasma", "color-schemes", "icons", "wallpapers", "sounds", "aurorae", "kwin")):
            return [root]
        return [root / "usr/local/share", root / "usr/share"]
    roots: list[Path] = []
    configured = os.environ.get("XDG_DATA_HOME")
    if configured:
        roots.append(Path(configured))
    else:
        roots.append(Path.home() / ".local/share")
    roots.extend(Path(value) for value in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":") if value and Path(value).is_absolute())
    return list(dict.fromkeys(roots))


def expected_version(root: Path) -> str | None:
    candidates = [root / "VERSION"]
    for data_root in data_roots(root):
        candidates.append(data_root / "noxforge/VERSION")
    for candidate in candidates:
        if scoped_file(candidate, root):
            try:
                value = candidate.read_text(encoding="utf-8").strip()
            except OSError:
                continue
            if SEMVER.fullmatch(value):
                return value
    return None


def read_config(paths: list[Path]) -> configparser.ConfigParser:
    """Read existing INI files in increasing precedence order."""
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    for path in paths:
        try:
            with path.open(encoding="utf-8") as handle:
                parser.read_file(handle)
        except (configparser.Error, OSError):
            continue
    return parser


def scoped_file(path: Path, root: Path = Path("/")) -> bool:
    """Reject missing files, broken links and links outside an isolated root."""
    try:
        return path.is_file() and (root == Path("/") or path.resolve().is_relative_to(root.resolve()))
    except (OSError, RuntimeError):
        return False


def display_path(path: Path, root: Path) -> str:
    if root == Path("/"):
        user_root = data_roots(root)[0]
        if path.is_relative_to(user_root):
            return "$XDG_DATA_HOME/" + path.relative_to(user_root).as_posix()
    return str(path)


def icon_diagnostics(roots: list[Path], root: Path = Path("/")) -> dict[str, Any]:
    theme_roots = [candidate / "icons/NoxForge" for candidate in roots]
    installed = next((candidate for candidate in theme_roots if scoped_file(candidate / "index.theme", root)), None)
    if installed is None:
        return {
            "inheritance": [],
            "manifestPresent": False,
            "requiredCount": 0,
            "unresolved": [],
            "status": "theme-missing",
        }
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(installed / "index.theme", encoding="utf-8")
        inheritance = [
            item.strip()
            for item in parser.get("Icon Theme", "Inherits", fallback="").split(",")
            if item.strip()
        ]
    except configparser.Error:
        inheritance = []
    coverage_path = installed / "coverage.json"
    try:
        if not scoped_file(coverage_path, root):
            raise OSError("coverage outside diagnostic root or missing")
        fixture = json.loads(coverage_path.read_text(encoding="utf-8"))["runtimeFixture"]
    except (KeyError, TypeError, json.JSONDecodeError, OSError):
        return {
            "inheritance": inheritance,
            "manifestPresent": False,
            "requiredCount": 0,
            "unresolved": [],
            "status": "manifest-unavailable",
        }
    unresolved = [
        relative
        for relative in fixture
        if not any(
            scoped_file(installed / directory / relative, root)
            for directory in ("scalable", "16x16", "22x22")
        )
    ]
    return {
        "inheritance": inheritance,
        "manifestPresent": True,
        "requiredCount": len(fixture),
        "unresolved": sorted(unresolved),
        "status": "ok" if not unresolved else "unresolved",
    }


def icon_adaptation_diagnostics(roots: list[Path], root: Path = Path("/")) -> dict[str, Any]:
    theme_roots = [candidate / "icons/NoxForge" for candidate in roots]
    installed = next((candidate for candidate in theme_roots if scoped_file(candidate / "index.theme", root)), None)
    if installed is None:
        return {
            "status": "theme-missing",
            "scalableAdaptiveCount": 0,
            "missingAdaptive": [],
            "v15SignalSuite": {
                "status": "theme-missing",
                "checked": len(V15_SIGNAL_SUITE),
                "missing": list(V15_SIGNAL_SUITE),
            },
        }

    scalable = installed / "scalable"
    adaptive_count = 0
    missing_adaptive: list[str] = []
    if scalable.is_dir():
        for svg_path in sorted(scalable.glob("*/*.svg")):
            if not scoped_file(svg_path, root):
                continue
            try:
                content = svg_path.read_text(encoding="utf-8")
                if 'id="current-color-scheme"' in content or "current-color-scheme" in content:
                    adaptive_count += 1
                else:
                    missing_adaptive.append(str(svg_path.relative_to(scalable)))
            except OSError:
                pass

    missing_v15 = [
        relative
        for relative in V15_SIGNAL_SUITE
        if not scoped_file(scalable / relative, root)
    ]

    ok = bool(adaptive_count > 0 and not missing_adaptive and not missing_v15)
    return {
        "status": "ok" if ok else "incomplete",
        "scalableAdaptiveCount": adaptive_count,
        "missingAdaptive": sorted(missing_adaptive),
        "v15SignalSuite": {
            "status": "ok" if not missing_v15 else "missing-icons",
            "checked": len(V15_SIGNAL_SUITE),
            "missing": sorted(missing_v15),
        },
    }


def icon_level_matrix_diagnostics(roots: list[Path], root: Path = Path("/")) -> dict[str, Any]:
    """Verify multi-level status icons, 16-frame sprite sheets, and Plasma icon sheets (Schema 13)."""
    theme_roots = [candidate / "icons/NoxForge" for candidate in roots]
    if root == Path("/"):
        theme_roots.append(Path(__file__).resolve().parents[1] / "icons/NoxForge")
    installed = next((candidate for candidate in theme_roots if scoped_file(candidate / "index.theme", root)), None)
    sheet_names = ("audio", "battery", "kdeconnect", "media", "network", "notification", "osd", "system")

    plasma_bases = [*roots]
    if root == Path("/"):
        plasma_bases.append(Path(__file__).resolve().parents[1])

    def count_plasma_sheets(theme_id: str) -> int:
        best = 0
        for base in plasma_bases:
            candidates = (
                base / f"plasma/desktoptheme/{theme_id}/icons",
                base / f"desktoptheme/{theme_id}/icons",
            )
            for icons_dir in candidates:
                count = sum(1 for name in sheet_names if scoped_file(icons_dir / f"{name}.svg", root))
                if count > best:
                    best = count
        return best

    std_sheets = count_plasma_sheets(THEME_ID)
    obs_sheets = count_plasma_sheets(THEME_OBSIDIAN_ID)

    if installed is None:
        return {
            "status": "theme-missing",
            "scalableCount": 0,
            "opticalCount": 0,
            "animationsPresent": False,
            "batteryLevels": 0,
            "wifiLevels": 0,
            "audioLevels": 0,
            "brightnessLevels": 0,
            "plasmaIconSheets": {"standard": std_sheets, "obsidian": obs_sheets},
        }

    scalable = installed / "scalable"
    scalable_count = len([p for p in scalable.glob("*/*.svg") if scoped_file(p, root)]) if scalable.is_dir() else 0
    optical_count = sum(
        len([p for p in (installed / f"{sz}x{sz}").glob("*/*.svg") if scoped_file(p, root)])
        for sz in (16, 22)
        if (installed / f"{sz}x{sz}").is_dir()
    )
    anim_ok = (
        scoped_file(scalable / "animations/process-working.svg", root)
        and scoped_file(installed / "16x16/animations/process-working.svg", root)
        and scoped_file(installed / "22x22/animations/process-working.svg", root)
    )
    battery_levels = sum(1 for pct in range(0, 101, 10) if scoped_file(scalable / f"status/battery-{pct:03d}.svg", root))
    wifi_levels = sum(1 for pct in (0, 20, 40, 60, 80, 100) if scoped_file(scalable / f"status/network-wireless-{pct}.svg", root))
    audio_levels = sum(
        1
        for suf in ("muted", "low", "medium", "high", "high-warning", "high-danger")
        if scoped_file(scalable / f"status/audio-volume-{suf}.svg", root)
    )
    brightness_levels = sum(
        1
        for suf in ("off", "low", "medium", "high")
        if scoped_file(scalable / f"status/display-brightness-{suf}.svg", root)
    )
    complete = (
        anim_ok
        and battery_levels == 11
        and wifi_levels == 6
        and audio_levels == 6
        and brightness_levels == 4
        and std_sheets == 8
        and obs_sheets == 8
    )
    return {
        "status": "ok" if complete else "incomplete",
        "scalableCount": scalable_count,
        "opticalCount": optical_count,
        "animationsPresent": anim_ok,
        "batteryLevels": battery_levels,
        "wifiLevels": wifi_levels,
        "audioLevels": audio_levels,
        "brightnessLevels": brightness_levels,
        "plasmaIconSheets": {"standard": std_sheets, "obsidian": obs_sheets},
    }


def _relative_luminance(hex_code: str) -> float:
    hex_clean = hex_code.lstrip("#")
    if len(hex_clean) != 6:
        return 0.0
    try:
        rgb = [int(hex_clean[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    except ValueError:
        return 0.0
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in rgb
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast_ratio(first: str, second: str) -> float:
    l1 = _relative_luminance(first)
    l2 = _relative_luminance(second)
    light, dark = max(l1, l2), min(l1, l2)
    return (light + 0.05) / (dark + 0.05)


def qml_variant_drift_diagnostics(roots: list[Path], root: Path = Path("/")) -> dict[str, Any]:
    variants_spec = root / "design/qml-variants.json"
    drift: list[str] = []
    checked = 0

    if variants_spec.is_file():
        try:
            spec = json.loads(variants_spec.read_text(encoding="utf-8"))
            for entry in spec.get("targets", []):
                source_rel = entry.get("source")
                source_path = root / source_rel
                if not source_path.is_file():
                    drift.append(f"missing-source:{source_rel}")
                    continue
                source_content = source_path.read_text(encoding="utf-8")
                header = f"// GENERATED from {source_rel} — do not edit directly\n"
                expected_content = header + source_content if not source_content.startswith(header) else source_content
                for out_rel in entry.get("outputs", []):
                    target_path = root / out_rel
                    checked += 1
                    if not target_path.is_file():
                        drift.append(f"missing:{out_rel}")
                        continue
                    content = target_path.read_text(encoding="utf-8")
                    if content != expected_content:
                        drift.append(f"content-drift:{out_rel}")
        except Exception as err:
            drift.append(f"spec-error:{err}")
    else:
        qml_targets = [
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/contents/lockscreen/LockScreen.qml", "qml/shared/lockscreen/LockScreen.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/lockscreen/LockScreen.qml", "qml/shared/lockscreen/LockScreen.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/contents/splash/Splash.qml", "qml/shared/splash/Splash.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/splash/Splash.qml", "qml/shared/splash/Splash.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/contents/logout/Logout.qml", "qml/shared/logout/Logout.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/logout/Logout.qml", "qml/shared/logout/Logout.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/contents/osd/Osd.qml", "qml/shared/osd/Osd.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/osd/Osd.qml", "qml/shared/osd/Osd.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/contents/osd/OsdItem.qml", "qml/shared/osd/OsdItem.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/osd/OsdItem.qml", "qml/shared/osd/OsdItem.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/contents/systemdialog/SystemDialog.qml", "qml/shared/systemdialog/SystemDialog.qml"),
            ("plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/systemdialog/SystemDialog.qml", "qml/shared/systemdialog/SystemDialog.qml"),
            ("sddm/themes/NoxForge/Main.qml", "qml/shared/sddm/Main.qml"),
            ("sddm/themes/NoxForgeObsidian/Main.qml", "qml/shared/sddm/Main.qml"),
            ("kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/main.qml", "qml/shared/tabbox/main.qml"),
            ("kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop/contents/ui/main.qml", "qml/shared/tabbox/main.qml"),
            ("kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml", "qml/shared/tabbox/Switcher.qml"),
            ("kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop/contents/ui/Switcher.qml", "qml/shared/tabbox/Switcher.qml"),
        ]
        exp_ver = expected_version(root)
        if exp_ver and int(exp_ver.split(".")[0]) >= 16:
            for rel_path, shared_source in qml_targets:
                for data_root in roots:
                    candidate = data_root / rel_path
                    if scoped_file(candidate, root):
                        try:
                            content = candidate.read_text(encoding="utf-8", errors="ignore")
                            if "import " in content or "pragma " in content:
                                checked += 1
                                if not content.startswith(f"// GENERATED from {shared_source}"):
                                    drift.append(f"header-drift:{rel_path}")
                        except OSError:
                            drift.append(f"unreadable:{rel_path}")

    status = "ok" if (checked > 0 and not drift) else ("not-applicable" if checked == 0 else "drift-detected")
    return {
        "status": status,
        "checked": checked,
        "drift": sorted(drift),
    }


def reduced_motion_diagnostics(roots: list[Path], root: Path = Path("/")) -> dict[str, Any]:
    env_override = os.environ.get("NOXFORGE_REDUCED_MOTION")
    animation_factor: float | None = None
    kdeglobals_path: Path | None = None

    if root == Path("/"):
        kdeglobals_path = Path.home() / ".config/kdeglobals"
    else:
        for candidate in (root / ".config/kdeglobals", root / "etc/xdg/kdeglobals"):
            if candidate.is_file():
                kdeglobals_path = candidate
                break

    if kdeglobals_path and kdeglobals_path.is_file():
        try:
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.read(kdeglobals_path, encoding="utf-8")
            if parser.has_option("KDE", "AnimationDurationFactor"):
                animation_factor = float(parser.get("KDE", "AnimationDurationFactor"))
        except (configparser.Error, ValueError, OSError):
            pass

    sddm_policy: str = "auto"
    for r in roots:
        theme_conf = r / "sddm/themes/NoxForge/theme.conf"
        if scoped_file(theme_conf, root):
            try:
                parser = configparser.ConfigParser(interpolation=None, strict=False)
                parser.read(theme_conf, encoding="utf-8")
                if parser.has_option("General", "reducedMotion"):
                    sddm_policy = parser.get("General", "reducedMotion")
            except (configparser.Error, OSError):
                pass
            break

    effective = "standard"
    if env_override in ("1", "true", "True", "on"):
        effective = "reduced"
    elif animation_factor is not None and animation_factor <= 0.0:
        effective = "reduced"

    return {
        "status": "ok",
        "effective": effective,
        "envOverride": env_override,
        "animationDurationFactor": animation_factor,
        "sddmPolicy": sddm_policy,
    }


def custom_accent_contrast_diagnostics(root: Path = Path("/")) -> dict[str, Any]:
    kdeglobals_path: Path | None = None
    if root == Path("/"):
        kdeglobals_path = Path.home() / ".config/kdeglobals"
    else:
        for candidate in (root / ".config/kdeglobals", root / "etc/xdg/kdeglobals"):
            if candidate.is_file():
                kdeglobals_path = candidate
                break

    hex_color: str | None = None
    if kdeglobals_path and kdeglobals_path.is_file():
        try:
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.read(kdeglobals_path, encoding="utf-8")
            raw_accent = None
            if parser.has_option("General", "AccentColor"):
                raw_accent = parser.get("General", "AccentColor").strip()
            elif parser.has_option("General", "LastUsedCustomAccentColor"):
                raw_accent = parser.get("General", "LastUsedCustomAccentColor").strip()
            if raw_accent:
                if raw_accent.startswith("#") and len(raw_accent) == 7:
                    hex_color = raw_accent.upper()
                elif "," in raw_accent:
                    parts = raw_accent.split(",")
                    if len(parts) >= 3:
                        r, g, b = (int(p.strip()) for p in parts[:3])
                        hex_color = f"#{r:02X}{g:02X}{b:02X}"
        except Exception:
            pass

    if not hex_color:
        return {
            "status": "not-configured",
            "activeAccent": None,
            "contrastGraphite": None,
            "contrastObsidian": None,
            "wcagCompliant": True,
        }

    c_g = _contrast_ratio(hex_color, GRAPHITE_SURFACE)
    c_o = _contrast_ratio(hex_color, OBSIDIAN_SURFACE)
    wcag_compliant = bool(c_g >= 4.5 and c_o >= 4.5)

    return {
        "status": "compliant" if wcag_compliant else "low-contrast",
        "activeAccent": hex_color,
        "contrastGraphite": round(c_g, 2),
        "contrastObsidian": round(c_o, 2),
        "wcagCompliant": wcag_compliant,
    }


def face_auth_diagnostics(roots: list[Path], root: Path = Path("/")) -> dict[str, Any]:
    theme_configured = False
    for r in roots:
        theme_conf = r / "sddm/themes/NoxForge/theme.conf"
        if scoped_file(theme_conf, root):
            try:
                content = theme_conf.read_text(encoding="utf-8")
                if "faceAuthenticationApi=1" in content or "faceAuthenticationApi = 1" in content:
                    theme_configured = True
            except OSError:
                pass
            break

    pam_present = False
    if root == Path("/"):
        pam_candidates = [
            Path("/usr/lib64/security/pam_loofifaceid.so"),
            Path("/usr/lib/security/pam_loofifaceid.so"),
            Path("/usr/lib/x86_64-linux-gnu/security/pam_loofifaceid.so"),
        ]
        pam_present = any(p.is_file() for p in pam_candidates) or (shutil.which("loofifaceid") is not None)

    return {
        "status": "available" if (theme_configured or pam_present) else "absent",
        "sddmThemeConfigured": theme_configured,
        "systemModulePresent": pam_present,
        "mode": "experimental-opt-in",
    }


def version_coherence_diagnostics(
    components: dict[str, dict[str, Any]],
    expected: str | None,
    root: Path = Path("/"),
) -> dict[str, Any]:
    deviations: list[dict[str, str]] = []
    detected_versions: set[str] = set()

    for name, state in components.items():
        if not state["found"]:
            continue
        for copy_idx, ver in enumerate(state.get("copyVersions", [])):
            if ver is not None:
                detected_versions.add(ver)
                if expected is not None and ver != expected:
                    path = state["paths"][copy_idx] if copy_idx < len(state["paths"]) else name
                    deviations.append({
                        "component": name,
                        "path": path,
                        "detectedVersion": ver,
                        "expectedVersion": expected,
                    })

    coherent = bool(not deviations) and (len(detected_versions) <= 1)

    return {
        "status": "coherent" if coherent else "divergent",
        "expectedVersion": expected,
        "detectedVersions": sorted(detected_versions),
        "deviations": deviations,
    }


def parse_kscreen_doctor(output: str) -> list[dict[str, Any]]:
    outputs: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw_line in output.splitlines():
        line = ANSI_ESCAPE.sub("", raw_line).strip()
        match = re.match(r"Output:\s+\d+\s+(\S+)", line)
        if match:
            current = {
                "name": match.group(1),
                "enabled": False,
                "connected": False,
                "scale": None,
            }
            outputs.append(current)
            continue
        if current is None:
            continue
        if line == "enabled":
            current["enabled"] = True
        elif line == "connected":
            current["connected"] = True
        elif line.startswith("Scale:"):
            try:
                current["scale"] = float(line.split(":", 1)[1].strip())
            except ValueError:
                current["scale"] = None
    return [item for item in outputs if item["scale"] is not None]


def output_scales(root: Path) -> dict[str, Any]:
    if root != Path("/"):
        return {"status": "not-applicable-staged-root", "source": None, "outputs": []}
    command = shutil.which("kscreen-doctor")
    if not command:
        return {"status": "unavailable", "source": None, "outputs": []}
    try:
        result = subprocess.run(
            [command, "-o"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"status": "unavailable", "source": None, "outputs": []}
    outputs = parse_kscreen_doctor(result.stdout) if result.returncode == 0 else []
    return {
        "status": "ok" if outputs else "unavailable",
        "source": "KScreen/KWin runtime" if outputs else None,
        "outputs": outputs,
    }


def noxforge_core_diagnostics(root: Path) -> str:
    candidates = [
        root / "tools/noxforge_core.py",
        root / "usr/share/noxforge/noxforge_core.py",
        root / ".local/share/noxforge/noxforge_core.py",
        root / ".local/share/noxforge/bin/noxforge_core.py",
        Path(__file__).resolve().parent / "noxforge_core.py",
        Path(__file__).resolve().parents[1] / "noxforge_core.py",
    ]
    return "ok" if any(c.is_file() for c in candidates) else "missing"


def gtk_chain_diagnostics(roots: list[Path], root: Path) -> dict[str, Any]:
    gtk_files: list[Path] = []
    for base in [root, *roots]:
        for rel in (
            "themes/NoxForge/gtk-3.0/gtk.css",
            "themes/NoxForge/gtk-4.0/gtk.css",
            "themes/NoxForgeObsidian/gtk-3.0/gtk.css",
            "themes/NoxForgeObsidian/gtk-4.0/gtk.css",
        ):
            cand = base / rel
            if cand.is_file():
                gtk_files.append(cand)
    dynamic_bound = True
    for gf in gtk_files:
        try:
            text = gf.read_text(encoding="utf-8", errors="ignore")
            if "@define-color" in text and "@accent_color" not in text:
                dynamic_bound = False
        except OSError:
            pass
    config_base = (
        Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
        if root == Path("/")
        else root / ".config"
    )
    gtk3_cfg = config_base / "gtk-3.0/gtk.css"
    gtk4_cfg = config_base / "gtk-4.0/gtk.css"
    return {
        "status": "ok" if dynamic_bound else "legacy",
        "dynamicAccentBinding": dynamic_bound,
        "gtk3Chained": (
            "NoxForge Dynamic Accent" in gtk3_cfg.read_text(encoding="utf-8", errors="ignore")
            if gtk3_cfg.is_file()
            else False
        ),
        "gtk4Chained": (
            "NoxForge Dynamic Accent" in gtk4_cfg.read_text(encoding="utf-8", errors="ignore")
            if gtk4_cfg.is_file()
            else False
        ),
    }


def ecosystem_state_diagnostics(root: Path) -> dict[str, Any]:
    config_base = (
        Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
        if root == Path("/")
        else root / ".config"
    )
    state_file = config_base / "noxforge/ecosystem-state.json"
    deployed_apps: list[str] = []
    config_drift: list[dict[str, str]] = []
    if state_file.is_file():
        try:
            data = json.loads(state_file.read_text(encoding="utf-8"))
            apps_map = data.get("apps", {})
            if isinstance(apps_map, dict):
                deployed_apps = sorted(apps_map.keys())
                for app_id, meta in sorted(apps_map.items()):
                    if not isinstance(meta, dict):
                        continue
                    for fmeta in meta.get("files", []):
                        if isinstance(fmeta, dict) and fmeta.get("target"):
                            tpath = Path(str(fmeta["target"]))
                            if root == Path("/") and not tpath.is_file():
                                config_drift.append({"app": app_id, "target": str(tpath), "reason": "missing"})
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "status": "drift-detected" if config_drift else "ok",
        "reversible": True,
        "backupSuffix": ".noxforge.bak",
        "stateFilePresent": state_file.is_file(),
        "deployedApps": deployed_apps,
        "configDrift": config_drift,
    }


def inspect_ecosystem(root: Path) -> dict[str, Any]:
    if root == Path("/"):
        override_file = data_roots(root)[0] / "flatpak/overrides/global"
    else:
        override_file = root / ".local/share/flatpak/overrides/global"
    if override_file.is_file():
        try:
            text = override_file.read_text(encoding="utf-8", errors="ignore")
            flatpak_override = (
                "configured"
                if "xdg-data/themes:ro" in text or "xdg-data/themes" in text
                else "not-configured"
            )
        except OSError:
            flatpak_override = "unreadable"
    else:
        flatpak_override = "absent"

    def _has_template(*rel_candidates: str) -> bool:
        for rel in rel_candidates:
            if (root / rel).is_file() or (root / "usr/share/noxforge" / rel).is_file():
                return True
            if root == Path("/"):
                repo_cand = Path(__file__).resolve().parents[1] / rel
                if repo_cand.is_file():
                    return True
        return False

    templates = {
        "zed": _has_template("editors/zed/themes/noxforge.json"),
        "btop": _has_template("terminals/btop/themes/noxforge.theme"),
        "discord": _has_template("apps/discord/noxforge.theme.css"),
        "firefox": _has_template("browsers/firefox/userChrome.css"),
        "starship": _has_template("terminals/starship/starship.toml"),
        "fastfetch": _has_template("tools/fastfetch/noxforge.jsonc", "fastfetch/noxforge.jsonc"),
        "systemmonitor": (
            _has_template("apps/systemmonitor/noxforge-telemetry.page")
            or (root / "usr/share/plasma-systemmonitor/noxforge-telemetry.page").is_file()
        ),
        "vscode": _has_template("editors/vscode/package.json"),
        "helix": _has_template("editors/helix/themes/noxforge.toml"),
        "neovim": _has_template("editors/neovim/colors/noxforge.lua"),
        "ghostty": _has_template("terminals/ghostty/noxforge"),
        "kitty": _has_template("terminals/kitty/noxforge.conf"),
        "alacritty": _has_template("terminals/alacritty/noxforge.toml"),
        "foot": _has_template("terminals/foot/noxforge.ini"),
        "obsidian": _has_template("apps/obsidian/noxforge.css"),
        "rofi": _has_template("apps/rofi/noxforge.rasi"),
        "yazi": _has_template("apps/yazi/theme.toml"),
        "lazygit": _has_template("apps/lazygit/config.yml"),
        "zellij": _has_template("terminals/zellij/noxforge.kdl"),
        "tmux": _has_template("terminals/tmux/noxforge.conf"),
        "bat": _has_template("terminals/bat/NoxForge.tmTheme"),
        "delta": _has_template("terminals/delta/noxforge.gitconfig"),
        "fzf": _has_template("terminals/fzf/noxforge.sh"),
        "eza": _has_template("terminals/eza/theme.yml"),
        "wofi": _has_template("apps/wofi/style.css"),
    }
    return {
        "flatpakThemesOverride": flatpak_override,
        "themeTemplates": templates,
    }


def qt_style_loadable_diagnostics(plugins: list[Path], root: Path = Path("/")) -> dict[str, Any]:
    if not plugins:
        return {"status": "missing", "loadable": False, "pluginPaths": []}
    readable = [str(p) for p in plugins if os.access(p, os.R_OK)]
    return {
        "status": "ok" if readable else "unreadable",
        "loadable": bool(readable),
        "pluginPaths": readable,
        "staged": root != Path("/"),
    }


def kwin_blur_diagnostics(root: Path = Path("/")) -> dict[str, Any]:
    config_base = (
        Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
        if root == Path("/")
        else root / ".config"
    )
    kwinrc = config_base / "kwinrc"
    if not kwinrc.is_file():
        return {"status": "default", "blurEnabled": True, "blurStrength": None, "noiseStrength": None}
    parser = read_config([kwinrc])
    raw_enabled = parser.get("Plugins", "blurEnabled", fallback="true").strip().lower()
    blur_enabled = raw_enabled not in ("false", "0", "no")
    strength = parser.get("Effect-blur", "BlurStrength", fallback="").strip() or None
    noise = parser.get("Effect-blur", "NoiseStrength", fallback="").strip() or None
    return {
        "status": "ok" if blur_enabled else "disabled",
        "blurEnabled": blur_enabled,
        "blurStrength": strength,
        "noiseStrength": noise,
    }


def gtk_import_integrity_diagnostics(root: Path = Path("/")) -> dict[str, Any]:
    config_base = (
        Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
        if root == Path("/")
        else root / ".config"
    )
    checked = 0
    broken: list[str] = []
    for rel in ("gtk-3.0/gtk.css", "gtk-4.0/gtk.css"):
        css = config_base / rel
        if not css.is_file():
            continue
        try:
            text = css.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in re.finditer(r'@import\s+url\(["\']?file://([^"\')\s]+)["\']?\)', text):
            checked += 1
            target = Path(match.group(1))
            if not target.is_file():
                broken.append(f"{rel} -> {target}")
    status = "broken" if broken else ("ok" if checked > 0 else "not-configured")
    return {
        "status": status,
        "checked": checked,
        "brokenImports": broken,
    }


def flatpak_icon_access_diagnostics(root: Path = Path("/")) -> dict[str, Any]:
    override_file = (
        data_roots(root)[0] / "flatpak/overrides/global"
        if root == Path("/")
        else root / ".local/share/flatpak/overrides/global"
    )
    if not override_file.is_file():
        return {"status": "absent", "themes": False, "icons": False, "cursors": False, "gtk": False}
    try:
        text = override_file.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return {"status": "unreadable", "themes": False, "icons": False, "cursors": False, "gtk": False}
    has_themes = "xdg-data/themes" in text
    has_icons = "xdg-data/icons" in text
    has_cursors = "xdg-data/cursors" in text
    has_gtk = "xdg-config/gtk-3.0" in text and "xdg-config/gtk-4.0" in text
    status = "ok" if (has_themes and has_icons and has_cursors and has_gtk) else ("partial" if (has_themes or has_icons) else "not-configured")
    return {
        "status": status,
        "themes": has_themes,
        "icons": has_icons,
        "cursors": has_cursors,
        "gtk": has_gtk,
    }


def day_night_timer_diagnostics(root: Path = Path("/")) -> dict[str, Any]:
    config_base = (
        Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
        if root == Path("/")
        else root / ".config"
    )
    systemd_dir = config_base / "systemd/user"
    timer_installed = (systemd_dir / "noxforge-daynight.timer").is_file()
    service_installed = (systemd_dir / "noxforge-daynight.service").is_file()
    active = False
    if root == Path("/") and timer_installed and shutil.which("systemctl"):
        try:
            res = subprocess.run(
                ["systemctl", "--user", "is-active", "noxforge-daynight.timer"],
                check=False,
                capture_output=True,
                text=True,
                timeout=2,
            )
            active = res.returncode == 0 and res.stdout.strip() == "active"
        except (OSError, subprocess.TimeoutExpired):
            pass
    status = "active" if active else ("configured" if (timer_installed and service_installed) else "inactive")
    return {
        "status": status,
        "timerInstalled": timer_installed,
        "serviceInstalled": service_installed,
        "active": active,
    }


def union_style_diagnostics(roots: list[Path], active: dict[str, str], root: Path = Path("/")) -> dict[str, Any]:
    search_bases = [*roots, root, root / "usr/share", root / ".local/share"]
    if root == Path("/"):
        search_bases.append(Path(__file__).resolve().parents[1])
    graphite_found = any(
        scoped_file(base / "union/styles/noxforge/metadata.json", root)
        and scoped_file(base / "union/styles/noxforge/contents/css/style.css", root)
        for base in search_bases
    )
    obsidian_found = any(
        scoped_file(base / "union/styles/noxforge-obsidian/metadata.json", root)
        and scoped_file(base / "union/styles/noxforge-obsidian/contents/css/style.css", root)
        for base in search_bases
    )
    engine_present = False
    if root == Path("/"):
        engine_present = bool(
            shutil.which("union-styletool")
            or Path("/usr/lib64/qt6/plugins/union/input/union-input-css.so").is_file()
            or Path("/usr/lib/qt6/plugins/union/input/union-input-css.so").is_file()
        )
    else:
        engine_present = any(
            scoped_file(root / rel, root)
            for rel in (
                "usr/lib64/qt6/plugins/union/input/union-input-css.so",
                "usr/lib/qt6/plugins/union/input/union-input-css.so",
            )
        )
    active_union = active.get("unionStyle", "")
    active_widget = active.get("qtStyle", "")
    return {
        "status": "ok" if (graphite_found and obsidian_found) else ("partial" if (graphite_found or obsidian_found) else "absent"),
        "engineAvailable": engine_present,
        "styles": {
            "noxforge": graphite_found,
            "noxforge-obsidian": obsidian_found,
        },
        "activeUnionStyle": active_union or None,
        "mode": "union-full" if active_widget.lower() == "union" else "hybrid",
    }


def wayland_compositor_diagnostics(root: Path = Path("/")) -> dict[str, Any]:
    if root != Path("/"):
        return {
            "status": "not-applicable-staged-root",
            "waylandNative": True,
            "sessionType": "not-applicable",
            "targetPlasma": ">=6.8",
            "csdRuleEnabled": False,
        }
    session_type = os.environ.get("XDG_SESSION_TYPE", "unknown").lower()
    wayland_display = bool(os.environ.get("WAYLAND_DISPLAY"))
    config_root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    kwinrules = config_root / "kwinrulesrc"
    csd_enabled = False
    if kwinrules.is_file():
        try:
            csd_enabled = "[noxforge-csd-harmonizer]" in kwinrules.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            pass
    return {
        "status": "ok" if (session_type == "wayland" or wayland_display) else "non-wayland",
        "waylandNative": bool(session_type == "wayland" or wayland_display),
        "sessionType": session_type,
        "targetPlasma": ">=6.8",
        "csdRuleEnabled": csd_enabled,
    }
