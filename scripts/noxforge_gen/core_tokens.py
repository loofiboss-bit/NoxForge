"""Canonical token loading, C++/QML emitters, brand marks, and KDE/Konsole schemes."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOKENS_PATH = ROOT / "design/tokens.json"
THEME_ID = "io.github.loofiboss.noxforge.desktop"
THEME_OBSIDIAN_ID = "io.github.loofiboss.noxforge.obsidian.desktop"

QML_TARGETS = (
    (ROOT / f"look-and-feel/{THEME_ID}/contents/splash/Tokens.qml", "standard"),
    (ROOT / f"look-and-feel/{THEME_ID}/contents/logout/Tokens.qml", "standard"),
    (ROOT / f"look-and-feel/{THEME_ID}/contents/lockscreen/Tokens.qml", "standard"),
    (ROOT / f"look-and-feel/{THEME_ID}/contents/osd/Tokens.qml", "standard"),
    (ROOT / f"look-and-feel/{THEME_ID}/contents/systemdialog/Tokens.qml", "standard"),
    (ROOT / f"kwin/tabbox/{THEME_ID}/contents/ui/Tokens.qml", "standard"),
    (ROOT / "sddm/NoxForge/Tokens.qml", "standard"),
    (ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/splash/Tokens.qml", "obsidian"),
    (ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/logout/Tokens.qml", "obsidian"),
    (ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/lockscreen/Tokens.qml", "obsidian"),
    (ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/osd/Tokens.qml", "obsidian"),
    (ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/systemdialog/Tokens.qml", "obsidian"),
    (ROOT / f"kwin/tabbox/{THEME_OBSIDIAN_ID}/contents/ui/Tokens.qml", "obsidian"),
    (ROOT / "sddm/NoxForgeObsidian/Tokens.qml", "obsidian"),
    (ROOT / "plasma/plasmoids/io.github.loofiboss.noxforge.applet/contents/ui/Tokens.qml", "standard"),
)

MOTION_POLICY_TARGETS = (
    ROOT / f"look-and-feel/{THEME_ID}/contents/splash/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_ID}/contents/logout/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_ID}/contents/lockscreen/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_ID}/contents/osd/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_ID}/contents/systemdialog/MotionPolicy.qml",
    ROOT / f"kwin/tabbox/{THEME_ID}/contents/ui/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/splash/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/logout/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/lockscreen/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/osd/MotionPolicy.qml",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/systemdialog/MotionPolicy.qml",
    ROOT / f"kwin/tabbox/{THEME_OBSIDIAN_ID}/contents/ui/MotionPolicy.qml",
    ROOT / "plasma/plasmoids/io.github.loofiboss.noxforge.applet/contents/ui/MotionPolicy.qml",
)

MARK_TARGETS = (
    ROOT / "design/brand/noxforge-mark.svg",
    ROOT / f"look-and-feel/{THEME_ID}/contents/splash/NoxForgeMark.svg",
    ROOT / f"look-and-feel/{THEME_ID}/contents/logout/NoxForgeMark.svg",
    ROOT / f"look-and-feel/{THEME_ID}/contents/lockscreen/NoxForgeMark.svg",
    ROOT / f"kwin/tabbox/{THEME_ID}/contents/ui/NoxForgeMark.svg",
    ROOT / "sddm/NoxForge/NoxForgeMark.svg",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/splash/NoxForgeMark.svg",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/logout/NoxForgeMark.svg",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/lockscreen/NoxForgeMark.svg",
    ROOT / f"kwin/tabbox/{THEME_OBSIDIAN_ID}/contents/ui/NoxForgeMark.svg",
    ROOT / "sddm/NoxForgeObsidian/NoxForgeMark.svg",
)

LOCKUP_TARGETS = (
    ROOT / "design/brand/noxforge-lockup.svg",
    ROOT / f"look-and-feel/{THEME_ID}/contents/splash/NoxForgeLockup.svg",
    ROOT / f"look-and-feel/{THEME_ID}/contents/lockscreen/NoxForgeLockup.svg",
    ROOT / "sddm/NoxForge/NoxForgeLockup.svg",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/splash/NoxForgeLockup.svg",
    ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/lockscreen/NoxForgeLockup.svg",
    ROOT / "sddm/NoxForgeObsidian/NoxForgeLockup.svg",
)

MONO_MARK_TARGET = ROOT / "design/brand/noxforge-mark-mono.svg"


def load_tokens() -> dict[str, object]:
    return json.loads(TOKENS_PATH.read_text(encoding="utf-8"))


def rgb(hex_color: str) -> str:
    return ",".join(str(int(hex_color[index : index + 2], 16)) for index in (1, 3, 5))


def canonical_tokens(tokens: dict[str, object]) -> str:
    return json.dumps(tokens, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def _variant_colors(tokens: dict[str, object], variant: str) -> tuple[dict[str, str], str]:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    assert isinstance(colors, dict)
    return colors, ("Obsidian OLED" if obsidian else "Graphite")


def cpp_header(tokens: dict[str, object]) -> str:
    colors = tokens["colors"]
    colors_obsidian = tokens.get("colorsObsidian", colors)
    geometry = tokens["geometry"]
    opacity = tokens["opacity"]
    overlay = tokens["overlay"]
    shadow = tokens["shadow"]
    states = tokens["states"]
    motion = tokens["motion"]
    assert all(
        isinstance(value, dict)
        for value in (colors, colors_obsidian, geometry, opacity, overlay, shadow, states, motion)
    )
    reduced_motion = motion["reducedMotion"]
    assert isinstance(reduced_motion, dict)
    functions = (
        ("background", "background"), ("surfaceSunken", "surfaceSunken"),
        ("surface", "surface"), ("surfaceRaised", "surfaceRaised"),
        ("surfaceOverlay", "surfaceOverlay"), ("surfaceHover", "surfaceHover"),
        ("surfaceSelected", "surfaceSelected"), ("border", "border"),
        ("borderStrong", "borderStrong"), ("edgeHighlight", "edgeHighlight"),
        ("outlineMuted", "outlineMuted"), ("textPrimary", "textPrimary"),
        ("textSecondary", "textSecondary"), ("textDisabled", "textDisabled"),
        ("accent", "accent"), ("accentPressed", "accentPressed"),
        ("accentSoft", "accentSoft"), ("accentMuted", "accentMuted"),
        ("cyan", "detailCyan"), ("violet", "detailViolet"),
        ("negative", "negative"), ("warning", "neutral"),
    )
    standard_lines = "\n".join(
        f'inline QColor {name}() {{ return QColor(QStringLiteral("{colors[key]}")); }}'
        for name, key in functions
    )
    obsidian_lines = "\n".join(
        f'inline QColor {name}() {{ return QColor(QStringLiteral("{colors_obsidian[key]}")); }}'
        for name, key in functions
    )
    struct_fields = "\n".join(
        f'    QColor {name};'
        for name, _ in functions
    ) + "\n    QColor accentInk;"

    struct_standard_init = "\n".join(
        f'        Standard::{name}(),'
        for name, _ in functions
    ) + "\n        Standard::accentInk()"

    struct_obsidian_init = "\n".join(
        f'        Obsidian::{name}(),'
        for name, _ in functions
    ) + "\n        Obsidian::accentInk()"

    compat_lines = "\n".join(
        f'inline QColor {name}(bool obsidian = false) {{ return obsidian ? Obsidian::{name}() : Standard::{name}(); }}'
        for name, _ in functions
    )

    accents = tokens.get("accents", {})
    crimson_hex = "#FF8FA3"
    ice_hex = "#93C5FD"
    accent_branches_surface = []
    accent_branches_soft = []
    accent_branches_pressed = []
    accent_by_name_branches = []
    if isinstance(accents, dict):
        if isinstance(accents.get("crimson"), dict) and accents["crimson"].get("accent"):
            crimson_hex = str(accents["crimson"]["accent"])
        if isinstance(accents.get("ice"), dict) and accents["ice"].get("accent"):
            ice_hex = str(accents["ice"]["accent"])
        for key, data in accents.items():
            if isinstance(data, dict) and "accent" in data and data["accent"]:
                acc = data.get("accent")
                acc_pressed = data.get("accentPressed")
                acc_soft = data.get("accentSoft")
                surf_std = data.get("surfaceSelected")
                surf_obs = data.get("surfaceSelectedObsidian", surf_std)
                accent_branches_surface.append(
                    f'    if (accent == QColor(QStringLiteral("{acc}"))) return obsidian ? QColor(QStringLiteral("{surf_obs}")) : QColor(QStringLiteral("{surf_std}"));'
                )
                accent_branches_soft.append(
                    f'    if (accent == QColor(QStringLiteral("{acc}"))) return QColor(QStringLiteral("{acc_soft}"));'
                )
                accent_branches_pressed.append(
                    f'    if (accent == QColor(QStringLiteral("{acc}"))) return QColor(QStringLiteral("{acc_pressed}"));'
                )
                accent_by_name_branches.append(
                    f'    if (lower == QLatin1String("{key}")) return QColor(QStringLiteral("{acc}"));'
                )
    accent_branches_surface_str = "\n".join(accent_branches_surface)
    accent_branches_soft_str = "\n".join(accent_branches_soft)
    accent_branches_pressed_str = "\n".join(accent_branches_pressed)
    accent_by_name_str = "\n".join(accent_by_name_branches)

    return f'''// SPDX-License-Identifier: MIT
// Generated by scripts/generate_design_system.py. Do not edit directly.
#pragma once

#include <QByteArray>
#include <QColor>
#include <QString>

namespace NoxForgePalette {{

namespace Standard {{
{standard_lines}
inline QColor accentInk() {{ return background(); }}
}} // namespace Standard

namespace Obsidian {{
{obsidian_lines}
inline QColor accentInk() {{ return background(); }}
}} // namespace Obsidian

struct PaletteColors {{
{struct_fields}
}};

inline PaletteColors standardColors()
{{
    return {{
{struct_standard_init}
    }};
}}

inline PaletteColors obsidianColors()
{{
    return {{
{struct_obsidian_init}
    }};
}}

inline PaletteColors palette(bool obsidian = false)
{{
    return obsidian ? obsidianColors() : standardColors();
}}

{compat_lines}
inline QColor accentInk(bool obsidian = false) {{ return background(obsidian); }}
inline QColor crimson() {{ return QColor(QStringLiteral("{crimson_hex}")); }}
inline QColor ice() {{ return QColor(QStringLiteral("{ice_hex}")); }}

inline QColor accentByName(const QString &name)
{{
    const QString lower = name.trimmed().toLower();
{accent_by_name_str}
    if (lower.startsWith(QLatin1Char('#')) && QColor::isValidColorName(lower)) {{
        return QColor(lower);
    }}
    return QColor();
}}

inline QColor surfaceSelectedForAccent(const QColor &accent, bool obsidian = false)
{{
{accent_branches_surface_str}
    const QColor bg = obsidian ? Obsidian::background() : Standard::surface();
    return QColor::fromRgbF(
        bg.redF() * 0.85 + accent.redF() * 0.15,
        bg.greenF() * 0.85 + accent.greenF() * 0.15,
        bg.blueF() * 0.85 + accent.blueF() * 0.15,
        1.0
    );
}}

inline QColor accentSoftForAccent(const QColor &accent, bool obsidian = false)
{{
{accent_branches_soft_str}
    const QColor bg = obsidian ? Obsidian::background() : Standard::surface();
    return QColor::fromRgbF(
        bg.redF() * 0.80 + accent.redF() * 0.20,
        bg.greenF() * 0.80 + accent.greenF() * 0.20,
        bg.blueF() * 0.80 + accent.blueF() * 0.20,
        1.0
    );
}}

inline QColor accentPressedForAccent(const QColor &accent)
{{
{accent_branches_pressed_str}
    return QColor::fromRgbF(
        accent.redF() * 0.8,
        accent.greenF() * 0.8,
        accent.blueF() * 0.8,
        accent.alphaF()
    );
}}

constexpr int radius = {geometry["cornerRadius"]};
constexpr int compactRadius = {geometry["compactRadius"]};
constexpr int overlayRadius = {geometry["overlayRadius"]};
constexpr int notch = {geometry["forgeNotch"]};
constexpr int borderWidth = {geometry["borderWidth"]};
constexpr int focusWidth = {geometry["focusWidth"]};
constexpr int controlHeight = {geometry["controlHeight"]};
constexpr int largeControlHeight = {geometry["largeControlHeight"]};
constexpr int activeMarkerWidth = {states["activeMarkerWidth"]};
constexpr qreal disabledOpacity = {opacity["disabled"]};
constexpr qreal enabledOpacity = {opacity["enabled"]};
constexpr qreal inactiveOpacity = {opacity["inactive"]};
constexpr qreal subtleOpacity = {opacity["subtle"]};
constexpr qreal scrimOpacity = {opacity["scrim"]};
constexpr qreal hoverOverlayOpacity = {overlay["hover"]["opacity"]};
constexpr qreal pressedOverlayOpacity = {overlay["pressed"]["opacity"]};
constexpr qreal busyOverlayOpacity = {overlay["busy"]["opacity"]};
constexpr int controlShadowOffsetY = {shadow["ambient"]["offsetY"]};
constexpr int controlShadowBlurRadius = {shadow["ambient"]["blurRadius"]};
constexpr qreal controlShadowOpacity = {shadow["ambient"]["opacity"]};
constexpr int popupShadowOffsetY = {shadow["overlay"]["offsetY"]};
constexpr int popupShadowBlurRadius = {shadow["overlay"]["blurRadius"]};
constexpr qreal popupShadowOpacity = {shadow["overlay"]["opacity"]};
constexpr int instantDuration = {motion["instantMs"]};
constexpr int pressDuration = {motion["pressMs"]};
constexpr int productiveDuration = {motion["productiveMs"]};
constexpr int selectionDuration = {motion["selectionMs"]};
constexpr int containerDuration = {motion["containerMs"]};
constexpr int expressiveDuration = {motion["expressiveMs"]};
constexpr int staggerDuration = {motion["staggerMs"]};
constexpr int busyCycleDuration = {motion["busyCycleMs"]};
constexpr int reducedMotionDuration = {reduced_motion["durationMs"]};
constexpr bool reducedSpatialMotion = {str(reduced_motion["spatialMotion"]).lower()};
constexpr bool reducedBusyIndicatorStatic = {str(reduced_motion["busyIndicatorStatic"]).lower()};

inline QByteArray canonicalTokensJson()
{{
    return QByteArrayLiteral(R"noxforge({canonical_tokens(tokens)})noxforge");
}}

}} // namespace NoxForgePalette
'''


def qml_tokens(tokens: dict[str, object], variant: str = "standard") -> str:
    colors = (
        tokens["colorsObsidian"]
        if variant == "obsidian" and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    geometry = tokens["geometry"]
    opacity = tokens["opacity"]
    overlay = tokens["overlay"]
    shadow = tokens["shadow"]
    states = tokens["states"]
    motion = tokens["motion"]
    typography = tokens["typography"]
    assert all(
        isinstance(value, dict)
        for value in (colors, geometry, opacity, overlay, shadow, states, motion, typography)
    )
    reduced_motion = motion["reducedMotion"]
    typography_roles = typography["roles"]
    curves = motion["curves"]
    assert all(
        isinstance(value, dict)
        for value in (reduced_motion, typography_roles, curves)
    )
    color_lines = "\n".join(
        f'    readonly property color {name}: "{value}"' for name, value in colors.items()
    )
    obsidian_colors = tokens.get("colorsObsidian", colors)
    assert isinstance(obsidian_colors, dict)
    obsidian_keys = (
        ("obsidianBackground", "background"),
        ("obsidianSurfaceSunken", "surfaceSunken"),
        ("obsidianSurface", "surface"),
        ("obsidianSurfaceRaised", "surfaceRaised"),
        ("obsidianSurfaceOverlay", "surfaceOverlay"),
        ("obsidianSurfaceHover", "surfaceHover"),
        ("obsidianSurfaceSelected", "surfaceSelected"),
        ("obsidianAccentInk", "accentInk"),
    )
    obsidian_color_lines = "\n".join(
        f'    readonly property color {prop}: "{obsidian_colors[key]}"'
        for prop, key in obsidian_keys
    )
    raw_accents = tokens.get("accents", {})
    accents_map = {
        key: {
            "name": str(entry.get("name", key)),
            "accent": str(entry["accent"]),
            "surfaceSelected": str(entry.get("surfaceSelected", colors["surfaceSelected"])),
            "surfaceSelectedObsidian": str(
                entry.get("surfaceSelectedObsidian", obsidian_colors["surfaceSelected"])
            ),
        }
        for key, entry in raw_accents.items()
        if isinstance(entry, dict) and entry.get("accent")
    } if isinstance(raw_accents, dict) else {}
    return f'''// SPDX-License-Identifier: MIT
// Generated by scripts/generate_design_system.py. Do not edit directly.
import QtQuick

QtObject {{
{color_lines}
{obsidian_color_lines}
    readonly property var accents: ({json.dumps(accents_map, ensure_ascii=True, sort_keys=True)})
    readonly property int radius: {geometry["cornerRadius"]}
    readonly property int compactRadius: {geometry["compactRadius"]}
    readonly property int overlayRadius: {geometry["overlayRadius"]}
    readonly property int notch: {geometry["forgeNotch"]}
    readonly property int compactSpacing: {geometry["compactSpacing"]}
    readonly property int standardSpacing: {geometry["standardSpacing"]}
    readonly property int borderWidth: {geometry["borderWidth"]}
    readonly property int focusWidth: {geometry["focusWidth"]}
    readonly property int controlHeight: {geometry["controlHeight"]}
    readonly property int largeControlHeight: {geometry["largeControlHeight"]}
    readonly property int activeMarkerWidth: {states["activeMarkerWidth"]}
    readonly property real disabledOpacity: {opacity["disabled"]}
    readonly property real enabledOpacity: {opacity["enabled"]}
    readonly property real inactiveOpacity: {opacity["inactive"]}
    readonly property real subtleOpacity: {opacity["subtle"]}
    readonly property real scrimOpacity: {opacity["scrim"]}
    readonly property color hoverOverlayColor: "{colors[overlay["hover"]["color"]]}"
    readonly property real hoverOverlayOpacity: {overlay["hover"]["opacity"]}
    readonly property color pressedOverlayColor: "{colors[overlay["pressed"]["color"]]}"
    readonly property real pressedOverlayOpacity: {overlay["pressed"]["opacity"]}
    readonly property color busyOverlayColor: "{colors[overlay["busy"]["color"]]}"
    readonly property real busyOverlayOpacity: {overlay["busy"]["opacity"]}
    readonly property int controlShadowOffsetY: {shadow["ambient"]["offsetY"]}
    readonly property int controlShadowBlurRadius: {shadow["ambient"]["blurRadius"]}
    readonly property real controlShadowOpacity: {shadow["ambient"]["opacity"]}
    readonly property int popupShadowOffsetY: {shadow["overlay"]["offsetY"]}
    readonly property int popupShadowBlurRadius: {shadow["overlay"]["blurRadius"]}
    readonly property real popupShadowOpacity: {shadow["overlay"]["opacity"]}
    readonly property int instantDuration: {motion["instantMs"]}
    readonly property int pressDuration: {motion["pressMs"]}
    readonly property int productiveDuration: {motion["productiveMs"]}
    readonly property int selectionDuration: {motion["selectionMs"]}
    readonly property int containerDuration: {motion["containerMs"]}
    readonly property int expressiveDuration: {motion["expressiveMs"]}
    readonly property int staggerDuration: {motion["staggerMs"]}
    readonly property int busyCycleDuration: {motion["busyCycleMs"]}
    readonly property int hoverDuration: productiveDuration
    readonly property int popupDuration: containerDuration
    readonly property int busyDuration: busyCycleDuration
    readonly property list<real> productiveEnterCurve: {json.dumps(curves["productiveEnter"])}
    readonly property list<real> standardCurve: {json.dumps(curves["standard"])}
    readonly property list<real> exitCurve: {json.dumps(curves["exit"])}
    readonly property list<real> expressiveCurve: {json.dumps(curves["expressive"])}
    readonly property int reducedMotionDuration: {reduced_motion["durationMs"]}
    readonly property bool reducedSpatialMotion: {str(reduced_motion["spatialMotion"]).lower()}
    readonly property bool reducedBusyIndicatorStatic: {str(reduced_motion["busyIndicatorStatic"]).lower()}
    readonly property bool reducedOpacityTransitions: {str(reduced_motion["opacityTransitions"]).lower()}
    readonly property int bodyWeight: {typography_roles["body"]["weight"]}
    readonly property int headingWeight: {typography_roles["sectionTitle"]["weight"]}
    readonly property int displayClockSize: {typography_roles["displayClock"]["pixelSize"]}
    readonly property int surfaceTitleSize: {typography_roles["surfaceTitle"]["pixelSize"]}
    readonly property int sectionTitleSize: {typography_roles["sectionTitle"]["pixelSize"]}
    readonly property int bodySize: {typography_roles["body"]["pixelSize"]}
    readonly property int controlLabelSize: {typography_roles["controlLabel"]["pixelSize"]}
    readonly property int metadataSize: {typography_roles["metadata"]["pixelSize"]}
    readonly property int microLabelSize: {typography_roles["microLabel"]["pixelSize"]}
    readonly property int brandTracking: {typography["brandTracking"]}
    readonly property string canonicalTokensJson: '{canonical_tokens(tokens)}'
}}
'''


def qml_motion_policy() -> str:
    return '''// SPDX-License-Identifier: MIT
// Generated by scripts/generate_design_system.py. Do not edit directly.
import QtQuick
import org.kde.kirigami as Kirigami

QtObject {
    readonly property real durationScale: (Kirigami.Units.shortDuration <= 0 || Kirigami.Units.longDuration <= 0)
        ? 0
        : Kirigami.Units.shortDuration / 150.0
    readonly property bool reducedMotion: durationScale <= 0

    function duration(baseDuration) {
        return reducedMotion ? 0 : Math.max(1, Math.round(baseDuration * durationScale))
    }

    function segment(progress, start, end) {
        if (end <= start) {
            return progress >= end ? 1 : 0
        }
        return Math.max(0, Math.min(1, (progress - start) / (end - start)))
    }
}
'''


def brand_mark(tokens: dict[str, object]) -> str:
    colors = tokens["colors"]
    assert isinstance(colors, dict)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="192" height="144" viewBox="0 0 192 144">
  <title>NoxForge Kinetic Precision N/F mark</title>
  <g fill="none" stroke-linecap="square" stroke-linejoin="miter">
    <path d="M18 116L46 28l62 88 28-88h48M123 70h45"
          stroke="{colors['textPrimary']}" stroke-width="14"/>
    <path d="M47 30l59 84M136 28h48"
          stroke="{colors['accent']}" stroke-width="4"/>
  </g>
</svg>
'''


def monochrome_brand_mark(tokens: dict[str, object]) -> str:
    colors = tokens["colors"]
    assert isinstance(colors, dict)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="192" height="144" viewBox="0 0 192 144">
  <title>NoxForge Kinetic Precision monochrome N/F mark</title>
  <path d="M18 116L46 28l62 88 28-88h48M123 70h45"
        fill="none" stroke="{colors['textPrimary']}" stroke-width="14"
        stroke-linecap="square" stroke-linejoin="miter"/>
</svg>
'''


def brand_lockup(tokens: dict[str, object]) -> str:
    colors = tokens["colors"]
    assert isinstance(colors, dict)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="144" viewBox="0 0 600 144">
  <title>NoxForge Kinetic Precision horizontal lockup</title>
  <g fill="none" stroke-linecap="square" stroke-linejoin="miter">
    <path d="M18 116L46 28l62 88 28-88h48M123 70h45"
          stroke="{colors['textPrimary']}" stroke-width="14"/>
    <path d="M47 30l59 84M136 28h48"
          stroke="{colors['accent']}" stroke-width="4"/>
  </g>
  <g transform="translate(216 46)" fill="none" stroke="{colors['textPrimary']}"
     stroke-width="5" stroke-linecap="square" stroke-linejoin="miter">
    <path d="M0 52V0l28 52V0"/>
    <path d="M44 0h28v52H44z"/>
    <path d="M88 0l28 52M116 0L88 52"/>
    <path d="M132 52V0h30M132 25h24"/>
    <path d="M178 0h28v52h-28z"/>
    <path d="M222 52V0h28l8 8v14l-8 8h-28M244 30l16 22"/>
    <path d="M304 8l-8-8h-20v52h28V30h-14"/>
    <path d="M320 0h30M320 0v52h30M320 25h24"/>
  </g>
</svg>
'''


def color_scheme_for_palette(
    colors: dict[str, object], scheme_id: str, display_name: str, version: str = "21.0.0"
) -> str:
    roles = {
        "BackgroundAlternate": colors["surface"],
        "BackgroundNormal": colors["surfaceRaised"],
        "DecorationFocus": colors["accent"],
        "DecorationHover": colors["detailCyan"],
        "ForegroundActive": colors["accent"],
        "ForegroundInactive": colors["textSecondary"],
        "ForegroundLink": colors["detailCyan"],
        "ForegroundNegative": colors["negative"],
        "ForegroundNeutral": colors["neutral"],
        "ForegroundNormal": colors["textPrimary"],
        "ForegroundPositive": colors["accent"],
        "ForegroundVisited": colors["detailViolet"],
    }

    def section(
        name: str,
        background: str,
        alternate: str | None = None,
        overrides: dict[str, str] | None = None,
    ) -> str:
        section_roles = dict(roles)
        section_roles["BackgroundNormal"] = background
        section_roles["BackgroundAlternate"] = alternate or colors["surface"]
        if overrides:
            section_roles.update(overrides)
        body = "\n".join(f"{key}={rgb(str(value))}" for key, value in section_roles.items())
        return f"[{name}]\n{body}\n"

    selection_bg = str(colors["accentPressed"])
    selection_ink = str(colors["background"])
    selection_overrides = {
        "ForegroundActive": selection_ink,
        "ForegroundInactive": str(colors["surfaceRaised"]),
        "ForegroundLink": selection_ink,
        "ForegroundNegative": "#5C0814",
        "ForegroundNeutral": "#3B2500",
        "ForegroundNormal": selection_ink,
        "ForegroundPositive": selection_ink,
        "ForegroundVisited": "#2D1458",
    }

    return f'''# SPDX-FileCopyrightText: 2026 Loofi
# SPDX-License-Identifier: MIT
# @noxforge-version: {version}

[ColorEffects:Disabled]
Color=70,79,86
ColorAmount=0
ColorEffect=0
ContrastAmount=0.55
ContrastEffect=1
IntensityAmount=0.1
IntensityEffect=2

[ColorEffects:Inactive]
ChangeSelectionColor=true
Color={rgb(str(colors["textSecondary"]))}
ColorAmount=0.025
ColorEffect=2
ContrastAmount=0.1
ContrastEffect=2
Enable=false
IntensityAmount=0
IntensityEffect=0

{section("Colors:Button", str(colors["surfaceRaised"]))}
{section("Colors:Complementary", str(colors["background"]))}
{section("Colors:Header", str(colors["surfaceRaised"]))}
{section("Colors:Header][Inactive", str(colors["background"]))}
{section("Colors:Selection", selection_bg, selection_bg, selection_overrides)}
{section("Colors:Tooltip", str(colors["surfaceRaised"]))}
{section("Colors:View", str(colors["background"]))}
{section("Colors:Window", str(colors["surface"]), str(colors["surfaceRaised"]))}
[General]
ColorScheme={scheme_id}
Name={display_name}
shadeSortColumn=true

[KDE]
contrast=4

[WM]
activeBackground={rgb(str(colors["surface"]))}
activeBlend={rgb(str(colors["accent"]))}
activeForeground={rgb(str(colors["textPrimary"]))}
inactiveBackground={rgb(str(colors["background"]))}
inactiveBlend={rgb(str(colors["textSecondary"]))}
inactiveForeground={rgb(str(colors["textSecondary"]))}
'''


def color_scheme(tokens: dict[str, object]) -> str:
    colors = tokens["colors"]
    assert isinstance(colors, dict)
    return color_scheme_for_palette(colors, "NoxForgeDark", "NoxForge Dark", str(tokens.get("version", "21.0.0")))


def obsidian_color_scheme(tokens: dict[str, object]) -> str:
    base = tokens["colors"]
    variants = tokens["variants"]
    assert isinstance(base, dict) and isinstance(variants, dict)
    obsidian = tokens.get("colorsObsidian", variants["obsidian"])
    assert isinstance(obsidian, dict)
    palette = dict(base)
    palette.update(obsidian)
    return color_scheme_for_palette(palette, "NoxForgeObsidian", "NoxForge Obsidian", str(tokens.get("version", "21.0.0")))


def konsole_scheme(tokens: dict[str, object], variant: str) -> str:
    terminal = tokens["terminal"]
    assert isinstance(terminal, dict)
    backgrounds = terminal["backgrounds"]
    foreground = terminal["foreground"]
    ansi = terminal["ansi"]
    assert isinstance(backgrounds, dict)
    assert isinstance(foreground, dict)
    assert isinstance(ansi, dict)
    background = backgrounds[variant]
    assert isinstance(background, dict)
    version = str(tokens.get("version", "21.0.0"))
    names = ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")
    lines = [
        f"# @noxforge-version: {version}",
        "[General]",
        f"Description={'NoxForge' if variant == 'standard' else 'NoxForge Obsidian'}",
        "Opacity=1",
        "Blur=false",
        "ColorRandomization=false",
        "",
        "[Background]",
        f"Color={rgb(str(background['background']))}",
        "",
        "[BackgroundFaint]",
        f"Color={rgb(str(background['faint']))}",
        "",
        "[BackgroundIntense]",
        f"Color={rgb(str(background['intense']))}",
        "",
    ]
    for index, name in enumerate(names):
        value = ansi[name]
        assert isinstance(value, dict)
        lines.extend(
            [
                f"[Color{index}]",
                f"Color={rgb(str(value['normal']))}",
                "",
                f"[Color{index}Faint]",
                f"Color={rgb(str(value['faint']))}",
                "",
                f"[Color{index}Intense]",
                f"Color={rgb(str(value['intense']))}",
                "",
            ]
        )
    lines.extend(
        [
            "[Foreground]",
            f"Color={rgb(str(foreground['normal']))}",
            "",
            "[ForegroundFaint]",
            f"Color={rgb(str(foreground['faint']))}",
            "",
            "[ForegroundIntense]",
            f"Color={rgb(str(foreground['intense']))}",
            "",
        ]
    )
    return "\n".join(lines)
