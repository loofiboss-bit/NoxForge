#!/usr/bin/env python3
"""Generate original NoxForge Plasma Style SVG assets."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME_STANDARD = ROOT / "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
THEME_OBSIDIAN = ROOT / "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
THEME = THEME_STANDARD
TOKENS = json.loads((ROOT / "design/tokens.json").read_text(encoding="utf-8"))
COLORS = TOKENS["colors"]
CURRENT_COLORS = COLORS
CURRENT_THEME = THEME_STANDARD
GLYPHS = json.loads((ROOT / "design/plasma-glyphs.json").read_text(encoding="utf-8"))
CONTRACT = json.loads((ROOT / "design/plasma-semantic-contract.json").read_text(encoding="utf-8"))
RECIPES = CONTRACT["semanticRecipes"]
FAMILY_RECIPES = CONTRACT["familyRecipes"]
CHECK_MODE = False
DRIFT: list[str] = []


def make_svg_header(colors: dict[str, str]) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480" viewBox="0 0 640 480">
  <defs>
    <style id="current-color-scheme" type="text/css"><![CDATA[
      .ColorScheme-Background {{ color: {colors['surface']}; }}
      .ColorScheme-ViewBackground {{ color: {colors['background']}; }}
      .ColorScheme-ButtonBackground {{ color: {colors['surfaceRaised']}; }}
      .ColorScheme-Text {{ color: {colors['textPrimary']}; }}
      .ColorScheme-Highlight {{ color: {colors['accent']}; }}
      .ColorScheme-ViewHover {{ color: {colors['detailCyan']}; }}
      .ColorScheme-ButtonHover {{ color: {colors['detailCyan']}; }}
      .ColorScheme-ButtonFocus {{ color: {colors['accent']}; }}
      .ColorScheme-PositiveText {{ color: {colors['accent']}; }}
      .ColorScheme-NeutralText {{ color: {colors['neutral']}; }}
      .ColorScheme-NegativeText {{ color: {colors['negative']}; }}
    ]]></style>
    <style id="noxforge-plasma-style" type="text/css"><![CDATA[
      .NoxForge-Sunken {{ color: {colors['surfaceSunken']}; }}
      .NoxForge-Overlay {{ color: {colors['surfaceOverlay']}; }}
      .NoxForge-Hover {{ color: {colors['surfaceHover']}; }}
      .NoxForge-Selected {{ color: {colors['surfaceSelected']}; }}
      .NoxForge-AccentSoft {{ color: {colors['accentSoft']}; }}
      .NoxForge-Attention {{ color: {colors['neutral']}; }}
      .NoxForge-Progress {{ color: {colors['accent']}; }}
      .NoxForge-Border {{ color: {colors['border']}; }}
      .NoxForge-EdgeHighlight {{ color: {colors['edgeHighlight']}; }}
      .NoxForge-OverlayShadow {{ color: {colors['shadowOverlay']}; }}
    ]]></style>
  </defs>
"""


@dataclass(frozen=True)
class Paint:
    css_class: str
    opacity: float = 1.0


def recipe(name: str, *, opacity: float | None = None) -> Paint:
    """Resolve one versioned Plasma semantic paint recipe."""
    value = RECIPES[name]
    return Paint(value["cssClass"], value["opacity"] if opacity is None else opacity)


def family_paint(relative: str, *, opacity: float | None = None) -> Paint:
    family = Path(relative).stem
    return recipe(FAMILY_RECIPES[family], opacity=opacity)


def element_id(prefix: str, suffix: str) -> str:
    return f"{prefix}-{suffix}" if prefix else suffix


def paint_attrs(paint: Paint) -> str:
    return f'class="{paint.css_class}" fill="currentColor" fill-opacity="{paint.opacity:g}"'


def frame(
    prefix: str,
    x: int,
    y: int,
    paint: Paint,
    *,
    notch: bool = False,
    marker: bool = False,
    marker_edge: str | None = None,
    edge_highlight: bool = False,
    overlay_shadow: bool = False,
) -> str:
    """Return a self-contained 6/12/6 frame with filter-free material depth."""
    attrs = paint_attrs(paint)
    marker_edge = marker_edge or ("left" if marker else None)
    parts = {
        "topleft": (
        f'<path d="M{x + 4} {y}H{x + 6}V{y + 6}H{x}V{y + 4}Z" {attrs}/>'
        if notch
        else f'<path d="M{x + 6} {y}V{y + 6}H{x}V{y + 6}A6 6 0 0 1 {x + 6} {y}Z" {attrs}/>'
        ),
        "top": f'<rect x="{x + 6}" y="{y}" width="12" height="6" {attrs}/>',
        "topright": f'<path d="M{x + 18} {y}A6 6 0 0 1 {x + 24} {y + 6}H{x + 18}Z" {attrs}/>',
        "left": f'<rect x="{x}" y="{y + 6}" width="6" height="12" {attrs}/>',
        "center": f'<rect x="{x + 6}" y="{y + 6}" width="12" height="12" {attrs}/>',
        "right": f'<rect x="{x + 18}" y="{y + 6}" width="6" height="12" {attrs}/>',
        "bottomleft": f'<path d="M{x} {y + 18}H{x + 6}V{y + 24}A6 6 0 0 1 {x} {y + 18}Z" {attrs}/>',
        "bottom": f'<rect x="{x + 6}" y="{y + 18}" width="12" height="6" {attrs}/>',
        "bottomright": f'<path d="M{x + 18} {y + 18}H{x + 24}A6 6 0 0 1 {x + 18} {y + 24}Z" {attrs}/>',
    }
    extras = {position: [] for position in parts}
    if edge_highlight:
        highlight = paint_attrs(recipe("edgeHighlight"))
        if notch:
            extras["topleft"].append(
                f'<path d="M{x} {y + 6}V{y + 4}L{x + 4} {y}H{x + 6}V{y + 1}H{x + 4.41}L{x + 1} {y + 4.41}V{y + 6}Z" {highlight}/>'
            )
        else:
            extras["topleft"].append(
                f'<path d="M{x} {y + 6}A6 6 0 0 1 {x + 6} {y}V{y + 1}A5 5 0 0 0 {x + 1} {y + 6}Z" {highlight}/>'
            )
        extras["top"].append(f'<rect x="{x + 6}" y="{y}" width="12" height="1" {highlight}/>')
        extras["topright"].append(
            f'<path d="M{x + 18} {y}A6 6 0 0 1 {x + 24} {y + 6}H{x + 23}A5 5 0 0 0 {x + 18} {y + 1}Z" {highlight}/>'
        )
        extras["left"].append(f'<rect x="{x}" y="{y + 6}" width="1" height="12" {highlight}/>')
    if overlay_shadow:
        shadow = paint_attrs(recipe("overlayShadow"))
        extras["right"].append(f'<rect x="{x + 22}" y="{y + 6}" width="2" height="12" {shadow}/>')
        extras["bottom"].append(f'<rect x="{x + 6}" y="{y + 22}" width="12" height="2" {shadow}/>')
        extras["bottomright"].append(f'<path d="M{x + 18} {y + 22}H{x + 22}V{y + 18}A4 4 0 0 1 {x + 18} {y + 22}Z" {shadow}/>')
    if marker_edge == "left":
        extras["left"].append(
            f'<rect x="{x}" y="{y + 7}" width="3" height="10" class="ColorScheme-Highlight" fill="currentColor"/>'
        )
    elif marker_edge == "right":
        extras["right"].append(
            f'<rect x="{x + 21}" y="{y + 7}" width="3" height="10" class="ColorScheme-Highlight" fill="currentColor"/>'
        )
    elif marker_edge == "top":
        extras["top"].append(
            f'<rect x="{x + 7}" y="{y}" width="10" height="3" class="ColorScheme-Highlight" fill="currentColor"/>'
        )
    elif marker_edge == "bottom":
        extras["bottom"].append(
            f'<rect x="{x + 7}" y="{y + 21}" width="10" height="3" class="ColorScheme-Highlight" fill="currentColor"/>'
        )
    elif marker_edge is not None:
        raise ValueError(f"unsupported frame marker edge: {marker_edge}")
    return "\n".join(
        f'<g id="{element_id(prefix, position)}">{parts[position]}{"".join(extras[position])}</g>'
        for position in ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")
    )


def margins(prefix: str, x: int, y: int, size: int = 6, *, inset: int = 0) -> str:
    hidden = 'fill="#000" fill-opacity="0"'
    step = max(size, inset, 2) + 2
    return "\n".join(
        [
            f'<rect id="{element_id(prefix, "hint-top-margin")}" x="{x}" y="{y}" width="1" height="{size}" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-right-margin")}" x="{x + step}" y="{y}" width="{size}" height="1" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-bottom-margin")}" x="{x + step * 2}" y="{y}" width="1" height="{size}" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-left-margin")}" x="{x + step * 3}" y="{y}" width="{size}" height="1" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-top-inset")}" x="{x + step * 4}" y="{y}" width="{1 if inset > 0 else 0}" height="{inset}" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-right-inset")}" x="{x + step * 5}" y="{y}" width="{inset}" height="{1 if inset > 0 else 0}" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-bottom-inset")}" x="{x + step * 6}" y="{y}" width="{1 if inset > 0 else 0}" height="{inset}" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-left-inset")}" x="{x + step * 7}" y="{y}" width="{inset}" height="{1 if inset > 0 else 0}" {hidden}/>',
            f'<rect id="{element_id(prefix, "hint-stretch-borders")}" x="{x + step * 8}" y="{y}" width="1" height="1" {hidden}/>',
        ]
    )


def svg(body: str) -> str:
    return make_svg_header(CURRENT_COLORS) + "  " + body.replace("\n", "\n  ") + "\n</svg>\n"


def background(
    paint: Paint,
    *,
    notch: bool = False,
    mask: bool = True,
    edge_highlight: bool = False,
    overlay_shadow: bool = False,
    margin_size: int = 8,
) -> str:
    parts = [
        frame(
            "",
            0,
            0,
            paint,
            notch=notch,
            edge_highlight=edge_highlight,
            overlay_shadow=overlay_shadow,
        ),
        margins("", 0, 32, margin_size),
        '<rect id="hint-compose-over-border" x="120" y="32" width="1" height="1" fill="#000" fill-opacity="0"/>',
    ]
    if mask:
        parts.extend([
            frame("mask", 40, 0, recipe("glyph"), notch=notch),
            margins("mask", 40, 48, margin_size),
        ])
    return svg("\n".join(parts))


def state_sheet(states: list[tuple[str, Paint]], *, notch_states: set[str] | None = None,
                marker_states: set[str] | None = None,
                marker_edges: dict[str, str] | None = None,
                edge_highlight_states: set[str] | None = None) -> str:
    parts: list[str] = []
    notch_states = notch_states or set()
    marker_states = marker_states or set()
    marker_edges = marker_edges or {}
    edge_highlight_states = edge_highlight_states or set()
    for index, (name, paint) in enumerate(states):
        x = (index % 8) * 64
        y = (index // 8) * 64
        parts.extend(
            [
                frame(
                    name,
                    x,
                    y,
                    paint,
                    notch=name in notch_states,
                    marker=name in marker_states,
                    marker_edge=marker_edges.get(name),
                    edge_highlight=name in edge_highlight_states,
                ),
                margins(name, x, y + 32, 4),
            ]
        )
    return svg("\n".join(parts))


def heading() -> str:
    return state_sheet(
        [
            ("header", family_paint("widgets/plasmoidheading.svg")),
            ("footer", family_paint("widgets/plasmoidheading.svg")),
        ],
        notch_states={"header"},
        edge_highlight_states={"header", "footer"},
    )


def symbols(items: list[tuple[str, str, str]]) -> str:
    """Return a symbol sheet of original 24px line geometry."""
    body = []
    for index, (name, path_data, css_class) in enumerate(items):
        x = (index % 12) * 32
        y = (index // 12) * 32
        body.append(
            f'<path id="{name}" d="{path_data}" transform="translate({x} {y})" '
            f'class="{css_class}" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="square" stroke-linejoin="miter"/>'
        )
    return svg("\n".join(body))


def control_sheet(states: list[tuple[str, Paint]]) -> str:
    return state_sheet(states, notch_states={name for name, _ in states if name in {"focus", "checked", "pressed"}})


def semantic_symbols(names: list[str]) -> str:
    """Draw compact original symbols from the versioned contract for shell-owned semantic element IDs."""
    body: list[str] = []
    for index, name in enumerate(names):
        x = (index % 12) * 32
        y = (index // 12) * 32
        css_class = (
            "ColorScheme-Highlight"
            if "busy" in name
            else "ColorScheme-Highlight"
            if any(word in name for word in ("active", "hover", "pressed", "event"))
            else "ColorScheme-Text"
        )
        path_d = GLYPHS.get(name, "M12 12l1 1")
        body.append(
            f'<g id="{name}" transform="translate({x} {y})" class="{css_class}" '
            'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="square" stroke-linejoin="miter">'
            f'<path d="{path_d}"/></g>'
        )
    return svg("\n".join(body))


def notes_svg() -> str:
    """Render 9 genuinely distinct dark-tinted Forge-notched sticky note backgrounds."""
    tints = (
        ("yellow-notes", "#2B2514", "#FBBF24"),
        ("green-notes", "#192A1E", "#A3FF47"),
        ("red-notes", "#2D181C", "#FF6B7A"),
        ("blue-notes", "#142731", "#22D3EE"),
        ("white-notes", "#202A30", "#E8F0F2"),
        ("pink-notes", "#2B1B28", "#FF8FA3"),
        ("orange-notes", "#2E2115", "#FB923C"),
        ("black-notes", "#0B1014", "#4B606A"),
        ("transluscent-notes", "#141E25", "#93C5FD"),
    )
    body: list[str] = []
    for idx, (name, bg_hex, stripe_hex) in enumerate(tints):
        x = (idx % 5) * 40
        y = (idx // 5) * 40
        opacity = "0.78" if name == "transluscent-notes" else "0.96"
        body.append(
            f'<g id="{name}" transform="translate({x} {y})">'
            f'<path d="M4 0H28A4 4 0 0 1 32 4V28A4 4 0 0 1 28 32H4A4 4 0 0 1 0 28V4Z" '
            f'fill="{bg_hex}" fill-opacity="{opacity}" stroke="{stripe_hex}" stroke-opacity="0.45" stroke-width="1"/>'
            f'<path d="M5 1H17" stroke="{stripe_hex}" stroke-width="2.2" stroke-linecap="round"/>'
            f'<path d="M1 4L4 1" stroke="{stripe_hex}" stroke-width="1.4" stroke-linecap="round"/>'
            f'</g>'
        )
    return svg("\n".join(body))


def clock_svg() -> str:
    """Render a precision analog clock widget with ticks, distinct hands, and highlight second hand."""
    import math

    cx, cy, r = 64.0, 64.0, 56.0
    ticks: list[str] = []
    for i in range(60):
        ang = math.radians(i * 6.0 - 90.0)
        is_major = i % 5 == 0
        inner = r - (8.0 if is_major else 3.5)
        outer = r - 1.5
        x1 = cx + inner * math.cos(ang)
        y1 = cy + inner * math.sin(ang)
        x2 = cx + outer * math.cos(ang)
        y2 = cy + outer * math.sin(ang)
        sw = "2.2" if is_major else "1.0"
        op = "0.88" if is_major else "0.38"
        ticks.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'class="ColorScheme-Text" stroke="currentColor" stroke-width="{sw}" stroke-opacity="{op}" stroke-linecap="round"/>'
        )
    clock_face = (
        '<g id="ClockFace">'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" class="ColorScheme-Background" fill="currentColor" fill-opacity="0.92"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" class="NoxForge-EdgeHighlight" fill="none" stroke="currentColor" stroke-width="1.5" stroke-opacity="0.72"/>'
        f'<circle cx="{cx}" cy="{cy}" r="42" class="NoxForge-Border" fill="none" stroke="currentColor" stroke-width="0.75" stroke-opacity="0.3"/>'
        + "".join(ticks)
        + '</g>'
    )
    hour_hand = (
        f'<g id="HourHand"><path d="M{cx - 2.2} {cy + 6}L{cx - 1.6} {cy - 30}L{cx} {cy - 34}L{cx + 1.6} {cy - 30}L{cx + 2.2} {cy + 6}Z" '
        'class="ColorScheme-Text" fill="currentColor"/></g>'
    )
    minute_hand = (
        f'<g id="MinuteHand"><path d="M{cx - 1.5} {cy + 8}L{cx - 1.1} {cy - 44}L{cx} {cy - 48}L{cx + 1.1} {cy - 44}L{cx + 1.5} {cy + 8}Z" '
        'class="ColorScheme-Text" fill="currentColor"/></g>'
    )
    second_hand = (
        f'<g id="SecondHand"><line x1="{cx}" y1="{cy + 12}" x2="{cx}" y2="{cy - 50}" '
        'class="ColorScheme-Highlight" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></g>'
    )
    center_screw = (
        f'<g id="HandCenterScrew"><circle cx="{cx}" cy="{cy}" r="3.6" class="ColorScheme-Highlight" fill="currentColor"/>'
        f'<circle cx="{cx}" cy="{cy}" r="1.4" class="ColorScheme-ViewBackground" fill="currentColor"/></g>'
    )
    glass = (
        f'<g id="Glass"><path d="M{cx - 38} {cy - 32}A48 48 0 0 1 {cx + 36} {cy - 34}" '
        'class="NoxForge-EdgeHighlight" fill="none" stroke="currentColor" stroke-width="1.2" stroke-opacity="0.28" stroke-linecap="round"/></g>'
    )
    return svg("\n".join([clock_face, hour_hand, minute_hand, second_hand, center_screw, glass]))


def glowbar_svg() -> str:
    """Render stepped gradient-feathered glowbars without runtime SVG filters."""
    parts: list[str] = []
    edges = (
        ("north", 0, 0, "top"),
        ("south", 40, 0, "bottom"),
        ("east", 80, 0, "right"),
        ("west", 120, 0, "left"),
    )
    for prefix, x, y, edge in edges:
        parts.append(frame(prefix, x, y, recipe("focus", opacity=0.22), notch=True, marker_edge=edge))
        parts.append(margins(prefix, x, y + 32, 4))
    return svg("\n".join(parts))


def calendar_svg() -> str:
    return svg(
        '<g id="event">'
        '<path d="M18 4L22 4V8Z" class="ColorScheme-Highlight" fill="currentColor"/>'
        '<circle cx="12" cy="18" r="2.2" class="ColorScheme-Highlight" fill="currentColor"/>'
        '<rect x="4" y="4" width="16" height="16" rx="2" class="NoxForge-EdgeHighlight" fill="none" stroke="currentColor" stroke-opacity="0.45"/>'
        '</g>'
    )


def analog_meter_svg() -> str:
    return svg(
        '<g id="background" transform="translate(0 0)">'
        '<path d="M6 26A20 20 0 1 1 42 26" class="NoxForge-Sunken" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/>'
        '<path d="M10 26A16 16 0 1 1 38 26" class="NoxForge-EdgeHighlight" fill="none" stroke="currentColor" stroke-width="1" stroke-opacity="0.5"/>'
        '</g>\n'
        '<g id="label1" transform="translate(56 0)"><path d="M8 16v-4" class="ColorScheme-Text" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></g>\n'
        '<g id="label0" transform="translate(88 0)"><path d="M16 16v-4" class="ColorScheme-Text" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></g>\n'
        '<g id="pointer" transform="translate(120 0)"><line x1="24" y1="24" x2="14" y2="9" class="ColorScheme-Highlight" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></g>\n'
        '<g id="rotateminmax" transform="translate(176 0)"><circle cx="12" cy="12" r="2" class="ColorScheme-Text" fill="currentColor"/></g>\n'
        '<g id="rotatecenter" transform="translate(208 0)"><circle cx="12" cy="12" r="2" class="ColorScheme-Text" fill="currentColor"/></g>\n'
        '<g id="foreground" transform="translate(240 0)"><circle cx="12" cy="12" r="3" class="ColorScheme-Highlight" fill="currentColor"/></g>\n'
        '<g id="pointer-shadow" transform="translate(272 0)"><line x1="25" y1="25" x2="15" y2="10" class="NoxForge-OverlayShadow" stroke="currentColor" stroke-opacity="0.4" stroke-width="2.4" stroke-linecap="round"/></g>'
    )


def write(relative: str, content: str) -> None:
    if relative.startswith("widgets/"):
        family = Path(relative).stem
        if family not in FAMILY_RECIPES:
            raise RuntimeError(f"Plasma family lacks a semantic recipe: {family}")
    path = CURRENT_THEME / relative
    if CHECK_MODE:
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            DRIFT.append(f"{CURRENT_THEME.name}/{relative}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def generate_plasma_assets() -> None:
    write(
        "dialogs/background.svg",
        background(recipe("overlay"), notch=True, edge_highlight=True, overlay_shadow=True),
    )
    write(
        "widgets/panel-background.svg",
        background(
            family_paint("widgets/panel-background.svg"),
            edge_highlight=True,
            margin_size=CONTRACT["shellMetrics"]["surfaceMargins"]["panel"],
        ),
    )
    write(
        "widgets/background.svg",
        background(
            family_paint("widgets/background.svg"),
            notch=True,
            edge_highlight=True,
            overlay_shadow=True,
        ),
    )
    write(
        "widgets/tooltip.svg",
        background(
            family_paint("widgets/tooltip.svg"),
            edge_highlight=True,
            overlay_shadow=True,
        ),
    )
    write(
        "widgets/button.svg",
        state_sheet(
            [
                ("normal", family_paint("widgets/button.svg", opacity=0.18)),
                ("hover", recipe("hoverQuiet", opacity=0.5)),
                ("focus", recipe("selected")),
                ("pressed", recipe("sunken")),
                ("toolbutton-hover", recipe("hoverQuiet", opacity=0.44)),
                ("toolbutton-focus", recipe("selected")),
                ("toolbutton-pressed", recipe("sunken")),
            ],
            notch_states={"focus", "pressed", "toolbutton-focus", "toolbutton-pressed"},
            marker_states={"focus", "pressed", "toolbutton-focus", "toolbutton-pressed"},
        ),
    )
    task_marker_edges = {
        f"{orientation}-{state}": edge
        for orientation, edge in (
            ("north", "bottom"),
            ("south", "top"),
            ("east", "left"),
            ("west", "right"),
        )
        for state in ("focus", "progress")
    }
    write(
        "widgets/tasks.svg",
        state_sheet(
            [
                ("normal", family_paint("widgets/tasks.svg", opacity=0.08)),
                ("hover", recipe("hoverQuiet", opacity=0.46)),
                ("focus", recipe("selected")),
                ("attention", recipe("attention", opacity=0.22)),
                ("minimized", recipe("controlQuiet", opacity=0.05)),
                ("progress", recipe("selected")),
            ] + [
                (f"{orientation}-{state}", paint)
                for orientation in ("north", "south", "east", "west")
                for state, paint in (
                    ("normal", family_paint("widgets/tasks.svg", opacity=0.08)),
                    ("hover", recipe("hoverQuiet", opacity=0.46)),
                    ("focus", recipe("selected")),
                    ("attention", recipe("attention", opacity=0.22)),
                    ("minimized", recipe("controlQuiet", opacity=0.05)),
                    ("progress", recipe("selected")),
                )
            ],
            notch_states={"focus", "progress"} | set(task_marker_edges),
            marker_states={"focus", "progress"} | {
                f"{orientation}-{state}" for orientation in ("north", "south", "east", "west")
                for state in ("focus", "progress")
            },
            marker_edges=task_marker_edges,
        ),
    )
    write(
        "widgets/viewitem.svg",
        state_sheet(
            [
                ("normal", family_paint("widgets/viewitem.svg")),
                ("hover", recipe("hoverQuiet", opacity=0.42)),
                ("selected", recipe("selected")),
                ("selected+hover", recipe("selected")),
            ],
            notch_states={"selected", "selected+hover"},
            marker_states={"selected", "selected+hover"},
            edge_highlight_states={"selected+hover"},
        ),
    )
    write(
        "widgets/lineedit.svg",
        state_sheet(
            [
                ("base", family_paint("widgets/lineedit.svg", opacity=0.96)),
                ("hover", recipe("hoverQuiet", opacity=0.38)),
                ("focus", recipe("selected")),
            ],
            notch_states={"focus"},
            marker_states={"focus"},
        ),
    )
    write("widgets/plasmoidheading.svg", heading())
    write(
        "widgets/toolbar.svg",
        background(
            family_paint("widgets/toolbar.svg", opacity=0.12),
            notch=False,
            mask=False,
            margin_size=CONTRACT["shellMetrics"]["surfaceMargins"]["toolbar"],
        ),
    )
    write(
        "widgets/listitem.svg",
        control_sheet(
            [
                ("normal", family_paint("widgets/listitem.svg", opacity=0.02)),
                ("hover", recipe("hoverQuiet", opacity=0.36)),
                ("pressed", recipe("sunken", opacity=0.72)),
                ("section", recipe("controlQuiet", opacity=0.08)),
            ]
        ),
    )
    write(
        "widgets/menubaritem.svg",
        control_sheet(
            [
                ("normal", family_paint("widgets/menubaritem.svg", opacity=0.02)),
                ("hover", recipe("hoverQuiet", opacity=0.34)),
                ("pressed", recipe("sunken", opacity=0.72)),
            ]
        ),
    )
    write(
        "widgets/frame.svg",
        control_sheet(
            [
                ("plain", family_paint("widgets/frame.svg", opacity=0.1)),
                ("raised", recipe("controlRaised")),
                ("sunken", recipe("sunken")),
            ]
        ),
    )
    write(
        "widgets/tabbar.svg",
        state_sheet(
            [
                ("north-active-tab", recipe("selected")),
                ("south-active-tab", recipe("selected")),
                ("east-active-tab", recipe("selected")),
                ("west-active-tab", recipe("selected")),
            ],
            notch_states={"north-active-tab", "south-active-tab", "east-active-tab", "west-active-tab"},
            marker_states={"north-active-tab", "south-active-tab", "east-active-tab", "west-active-tab"},
            marker_edges={
                "north-active-tab": "bottom",
                "south-active-tab": "top",
                "east-active-tab": "left",
                "west-active-tab": "right",
            },
        ),
    )
    write(
        "widgets/scrollbar.svg",
        control_sheet(
            [
                ("background-horizontal", recipe("sunken", opacity=0.28)),
                ("background-vertical", recipe("sunken", opacity=0.28)),
                ("slider", family_paint("widgets/scrollbar.svg", opacity=0.3)),
                ("mouseover-slider", recipe("progress", opacity=0.7)),
                ("sunken-slider", recipe("progress", opacity=0.92)),
            ]
        ).replace("</svg>", '<rect id="hint-scrollbar-size" x="220" y="220" width="12" height="12" fill="#000" fill-opacity="0"/></svg>'),
    )
    write(
        "widgets/slider.svg",
        control_sheet(
            [
                ("groove", recipe("sunken", opacity=0.72)),
                ("groove-highlight", recipe("progress")),
            ]
        )
        .replace("</svg>", '<rect id="hint-handle-size" x="160" y="160" width="16" height="16" fill="#000" fill-opacity="0"/><circle id="horizontal-slider-handle" cx="180" cy="180" r="8" class="ColorScheme-Text" fill="currentColor"/><circle id="horizontal-slider-hover" cx="204" cy="180" r="8" class="ColorScheme-Highlight" fill="currentColor"/><circle id="horizontal-slider-focus" cx="228" cy="180" r="8" class="ColorScheme-Highlight" fill="currentColor"/><circle id="vertical-slider-handle" cx="252" cy="180" r="8" class="ColorScheme-Text" fill="currentColor"/><circle id="vertical-slider-hover" cx="276" cy="180" r="8" class="ColorScheme-Highlight" fill="currentColor"/><circle id="vertical-slider-focus" cx="300" cy="180" r="8" class="ColorScheme-Highlight" fill="currentColor"/></svg>'),
    )
    write(
        "widgets/switch.svg",
        control_sheet(
            [
                ("inactive", family_paint("widgets/switch.svg")),
                ("active", recipe("progress", opacity=0.72)),
            ]
        )
        .replace("</svg>", '<rect id="hint-bar-size" x="112" y="160" width="38" height="16" fill="#000" fill-opacity="0"/><rect id="hint-handle-size" x="160" y="160" width="16" height="16" fill="#000" fill-opacity="0"/><circle id="handle" cx="180" cy="180" r="8" class="ColorScheme-Text" fill="currentColor"/><circle id="handle-hover" cx="204" cy="180" r="8" class="ColorScheme-Highlight" fill="currentColor"/><circle id="handle-focus" cx="228" cy="180" r="8" class="ColorScheme-Highlight" fill="currentColor"/><circle id="handle-pressed" cx="252" cy="180" r="7" class="ColorScheme-Highlight" fill="currentColor"/></svg>'),
    )
    write(
        "widgets/radiobutton.svg",
        symbols(
            [
                ("normal", "M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0", "ColorScheme-Text"),
                ("hover", "M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0", "ColorScheme-ButtonHover"),
                ("focus", "M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0", "ColorScheme-Highlight"),
                ("checked", "M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0M12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6", "ColorScheme-Highlight"),
            ]
        ),
    )
    write(
        "widgets/checkmarks.svg",
        svg(
            '<path id="checkbox" transform="translate(0 0)" d="M5 12l4 4L19 6" '
            'class="ColorScheme-Highlight" fill="none" stroke="currentColor" stroke-width="2.2" '
            'stroke-linecap="round" stroke-linejoin="round"/>\n'
            '<g id="radiobutton" transform="translate(32 0)">'
            '<circle cx="12" cy="12" r="5" class="ColorScheme-Highlight" fill="currentColor" stroke="none"/>'
            '</g>'
        ),
    )
    write(
        "widgets/arrows.svg",
        symbols(
            [
                ("up-arrow", "M6 15l6-6 6 6", "ColorScheme-Text"),
                ("down-arrow", "M6 9l6 6 6-6", "ColorScheme-Text"),
                ("left-arrow", "M15 6l-6 6 6 6", "ColorScheme-Text"),
                ("right-arrow", "M9 6l6 6-6 6", "ColorScheme-Text"),
            ]
        ),
    )
    write(
        "widgets/actionbutton.svg",
        symbols(
            [
                ("normal", "M5 12h14", "ColorScheme-Text"),
                ("hover", "M5 12h14", "ColorScheme-ButtonHover"),
                ("focus", "M5 12h14", "ColorScheme-Highlight"),
                ("pressed", "M7 12h10", "ColorScheme-Highlight"),
                ("16-16-normal", "M6 12h12", "ColorScheme-Text"),
                ("16-16-hover", "M6 12h12", "ColorScheme-ButtonHover"),
                ("16-16-focus", "M6 12h12", "ColorScheme-Highlight"),
                ("16-16-pressed", "M7 12h10", "ColorScheme-Highlight"),
                ("22-22-normal", "M5 12h14", "ColorScheme-Text"),
                ("22-22-hover", "M5 12h14", "ColorScheme-ButtonHover"),
                ("22-22-focus", "M5 12h14", "ColorScheme-Highlight"),
                ("22-22-pressed", "M7 12h10", "ColorScheme-Highlight"),
                ("24-24-normal", "M4 12h16", "ColorScheme-Text"),
                ("24-24-hover", "M4 12h16", "ColorScheme-ButtonHover"),
                ("24-24-focus", "M4 12h16", "ColorScheme-Highlight"),
                ("24-24-pressed", "M6 12h12", "ColorScheme-Highlight"),
            ]
        ),
    )
    for relative, variant in CONTRACT["backgroundVariantRecipes"].items():
        margin_role = "panel" if "panel-background" in relative else (
            "tooltip" if "tooltip" in relative else "dialog" if "dialogs/" in relative else "popup"
        )
        write(
            relative,
            background(
                recipe(variant["recipe"], opacity=variant["opacity"]),
                notch="dialogs/" in relative,
                mask=True,
                edge_highlight=variant["edgeHighlight"],
                overlay_shadow=variant["overlayShadow"],
                margin_size=CONTRACT["shellMetrics"]["surfaceMargins"][margin_role],
            ),
        )

    symbol_assets = {
        "widgets/busywidget.svg": ["stopped", "busywidget", "22-22-busywidget", "16-16-busywidget", "hint-rotation-angle"],
        "widgets/configuration-icons.svg": [
            "menu", "configure", "rotate", "move", "size-vertical", "size-horizontal",
            "size-diagonal-tr2bl", "size-diagonal-tl2br", "maximize", "unmaximize", "status",
            "collapse", "return-to-source", "restore", "help", "delete", "add", "remove",
            "filter", "close", "showbackground",
        ],
        "widgets/containment-controls.svg": [
            "vertical-centerindicator", "horizontal-centerindicator", "south-maxslider",
            "south-offsetslider", "south-center", "south-bottom", "south-top", "north-center",
            "north-bottom", "north-top", "west-center", "west-left", "west-right", "east-center",
            "east-left", "east-right", "south-minslider", "north-maxslider", "north-offsetslider",
            "north-minslider", "east-maxslider", "east-offsetslider", "east-minslider",
            "west-maxslider", "west-offsetslider", "west-minslider",
        ],
        "widgets/action-overlays.svg": [
            "add-normal", "remove-normal", "add-hover", "add-pressed", "remove-hover",
            "remove-pressed", "open-normal", "open-hover", "open-pressed",
        ],
        "widgets/branding.svg": ["brilliant"],
        "widgets/line.svg": ["vertical-line", "horizontal-line"],
        "widgets/timer.svg": [str(value) for value in range(10)] + ["separator", "separatorB", "separatorC"],
    }
    for relative, names in symbol_assets.items():
        write(relative, semantic_symbols(names))
    write("widgets/notes.svg", notes_svg())
    write("widgets/clock.svg", clock_svg())
    write("widgets/calendar.svg", calendar_svg())
    write("widgets/analog_meter.svg", analog_meter_svg())

    write("widgets/dragger.svg", state_sheet([
        ("vertical", family_paint("widgets/dragger.svg", opacity=0.4)),
        ("horizontal", family_paint("widgets/dragger.svg", opacity=0.4)),
    ]))
    write("widgets/glowbar.svg", glowbar_svg())
    write("widgets/margins-highlight.svg", state_sheet([
        (edge, family_paint("widgets/margins-highlight.svg"))
        for edge in ("north", "south", "east", "west")
    ]))
    write("widgets/monitor.svg", state_sheet([
        ("monitor", family_paint("widgets/monitor.svg")),
        ("monitor-active", recipe("selected")),
    ], notch_states={"monitor-active"}, marker_states={"monitor-active"}))
    write("weather/wind-arrows.svg", semantic_symbols([
        "wind-north", "wind-north-east", "wind-east", "wind-south-east",
        "wind-south", "wind-south-west", "wind-west", "wind-north-west",
    ]))

    write("widgets/plot-background.svg", background(family_paint("widgets/plot-background.svg"), notch=False, mask=False))
    write("widgets/translucentbackground.svg", background(family_paint("widgets/translucentbackground.svg")))
    write("widgets/pager.svg", state_sheet([
        ("normal", family_paint("widgets/pager.svg")),
        ("hover", recipe("hover")),
        ("active", recipe("focus")),
    ], notch_states={"active"}))
    write("widgets/media-delegate.svg", state_sheet([
        ("picture", family_paint("widgets/media-delegate.svg", opacity=0.9)),
        ("picture-selected", recipe("focus", opacity=0.22)),
    ], notch_states={"picture-selected"}))
    write("widgets/picker.svg", background(family_paint("widgets/picker.svg")))
    write("widgets/scrollwidget.svg", state_sheet([("border", family_paint("widgets/scrollwidget.svg"))]))
    for relative in ("widgets/bar_meter_horizontal.svg", "widgets/bar_meter_vertical.svg"):
        write(relative, state_sheet([
            ("bar-inactive", recipe("disabled")),
            ("bar-active", family_paint(relative)),
        ]))
    generate_plasma_icon_sheets()


def _plasma_icon_sheet(entries: list[tuple[str, str]]) -> str:
    """Build a Plasma DesktopTheme multi-element icons/*.svg sheet on a 24px cell grid."""
    cols = 4
    rows = max(1, (len(entries) + cols - 1) // cols)
    width = cols * 32
    height = rows * 32
    groups: list[str] = []
    for idx, (element_id_name, markup) in enumerate(entries):
        x = (idx % cols) * 32 + 4
        y = (idx // cols) * 32 + 4
        groups.append(
            f'  <g id="{element_id_name}" transform="translate({x} {y})">'
            f'<rect width="24" height="24" fill="none" stroke="none"/>'
            f'{markup}</g>'
        )
    header = make_svg_header(CURRENT_COLORS).replace(
        'width="640" height="480" viewBox="0 0 640 480"',
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}"',
        1,
    )
    return header + "\n".join(groups) + "\n</svg>\n"


def generate_plasma_icon_sheets() -> None:
    """Generate the 8 Plasma DesktopTheme icons/*.svg multi-element sheets."""
    s = 'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"'
    c_s = f'class="ColorScheme-ViewHover" {s}'
    c_f = 'class="ColorScheme-ViewHover" fill="currentColor" opacity="0.92"'
    h_s = f'class="ColorScheme-Highlight" {s}'
    h_f = 'class="ColorScheme-Highlight" fill="currentColor" opacity="0.9"'
    t_s = f'class="ColorScheme-Text" {s}'
    w_s = f'class="ColorScheme-NeutralText" opacity="0.9" {s}'
    w_f = 'class="ColorScheme-NeutralText" fill="currentColor" opacity="0.9"'
    n_s = f'class="ColorScheme-NegativeText" opacity="0.92" {s}'
    n_f = 'class="ColorScheme-NegativeText" fill="currentColor" opacity="0.92"'
    d_s = f'class="ColorScheme-Text" opacity="0.28" {s}'

    spk = f'<path {t_s} d="M3 9.5h4l5-4v13l-5-4H3z"/><path {c_s} d="M12 7.5v3"/>'
    mic = f'<rect {t_s} x="9" y="3" width="6" height="10" rx="3"/><path {t_s} d="M6 10a6 6 0 0 0 12 0M12 16v5M8 21h8"/>'
    wa1 = "M9.5 16.5a3.5 3.5 0 0 1 5 0"
    wa2 = "M7 14a7.1 7.1 0 0 1 10 0"
    wa3 = "M4.5 11.5a10.6 10.6 0 0 1 15 0"
    wa4 = "M2 9a14.1 14.1 0 0 1 20 0"
    sheets: dict[str, list[tuple[str, str]]] = {
        "audio": [
            ("audio-volume-high", f'{spk}<path {t_s} d="M15 9.5a4 4 0 0 1 0 5M17.5 7a7.5 7.5 0 0 1 0 10M20 4.5a11 11 0 0 1 0 15"/>'),
            ("audio-volume-medium", f'{spk}<path {t_s} d="M15 9.5a4 4 0 0 1 0 5M17.5 7a7.5 7.5 0 0 1 0 10"/><path {d_s} d="M20 4.5a11 11 0 0 1 0 15"/>'),
            ("audio-volume-low", f'{spk}<path {t_s} d="M15 9.5a4 4 0 0 1 0 5"/><path {d_s} d="M17.5 7a7.5 7.5 0 0 1 0 10M20 4.5a11 11 0 0 1 0 15"/>'),
            ("audio-volume-muted", f'<path {t_s} d="M3 9.5h4l5-4v13l-5-4H3z"/><path {n_s} d="M16 9l5 6M21 9l-5 6"/>'),
            ("microphone-sensitivity-high", f'{mic}<path {c_s} d="M12 6v4"/><circle {h_f} cx="12" cy="18.5" r="1"/>'),
            ("microphone-sensitivity-medium", f'{mic}<path {t_s} d="M12 7v3"/>'),
            ("microphone-sensitivity-low", f'{mic}<path {d_s} d="M12 8v2"/>'),
            ("microphone-sensitivity-muted", f'{mic}<path {n_s} d="M5 5l14 14"/>'),
        ],
        "battery": [
            ("Battery", f'<rect {t_s} x="3" y="6" width="16" height="12" rx="2.5"/><path {t_s} d="M19 10h2v4h-2"/>'),
            ("battery-charging", f'<rect {t_s} x="3" y="6" width="16" height="12" rx="2.5"/><path {t_s} d="M19 10h2v4h-2"/><path {h_s} d="M12 8.5L9.5 12h3L10 15.5"/>'),
            ("AcAdapter", f'<rect {t_s} x="7" y="7" width="10" height="8" rx="2"/><path {t_s} d="M9 3v4M15 3v4M12 15v6"/><path {c_s} d="M10 11h4"/>'),
            ("Unavailable", f'<rect {t_s} x="3" y="6" width="16" height="12" rx="2.5"/><path {n_s} d="M9 10l4 4M13 10l-4 4"/>'),
        ] + [
            (
                f"Fill{pct}",
                f'<rect {h_f if pct > 20 else (w_f if pct == 20 else n_f)} x="5.5" y="9" width="{round(pct * 11 / 100, 1)}" height="6" rx="1"/>'
                if pct > 0
                else f'<circle {n_f} cx="11" cy="12" r="1.3"/>',
            )
            for pct in range(0, 101, 10)
        ],
        "kdeconnect": [
            ("kdeconnect", f'<rect {t_s} x="6" y="2" width="12" height="20" rx="2.5"/><path {c_s} d="M10 5h4"/><circle {h_f} cx="12" cy="18" r="1.1"/>'),
            ("kdeconnect-tray", f'<rect {t_s} x="6" y="3" width="12" height="18" rx="2.5"/><path {c_s} d="M10 6h4"/><circle {h_f} cx="12" cy="17" r="1.1"/>'),
        ],
        "media": [
            ("media-playback-start", f'<path {t_s} d="M7 5l11 7-11 7z"/><path {h_s} d="M7 8.5v7"/>'),
            ("media-playback-pause", f'<rect {t_s} x="6.5" y="5" width="3.5" height="14" rx="1"/><rect {t_s} x="14" y="5" width="3.5" height="14" rx="1"/><path {c_s} d="M15.75 9v6"/>'),
            ("media-playback-stop", f'<rect {t_s} x="6" y="6" width="12" height="12" rx="1.5"/><path {c_s} d="M9.5 12h5"/>'),
            ("media-skip-forward", f'<path {t_s} d="M5 5l9 7-9 7zM18 5v14"/><path {c_s} d="M18 8.5v7"/>'),
            ("media-skip-backward", f'<path {t_s} d="M19 5l-9 7 9 7zM6 5v14"/><path {c_s} d="M6 8.5v7"/>'),
        ],
        "network": [
            ("network-wireless-100", f'<path {t_s} d="{wa4}"/><path {t_s} d="{wa3}"/><path {t_s} d="{wa2}"/><path {t_s} d="{wa1}"/><circle {c_f} cx="12" cy="19" r="1.5"/>'),
            ("network-wireless-80", f'<path {d_s} d="{wa4}"/><path {t_s} d="{wa3}"/><path {t_s} d="{wa2}"/><path {t_s} d="{wa1}"/><circle {c_f} cx="12" cy="19" r="1.5"/>'),
            ("network-wireless-60", f'<path {d_s} d="{wa4}"/><path {d_s} d="{wa3}"/><path {t_s} d="{wa2}"/><path {t_s} d="{wa1}"/><circle {c_f} cx="12" cy="19" r="1.5"/>'),
            ("network-wireless-40", f'<path {d_s} d="{wa4}"/><path {d_s} d="{wa3}"/><path {d_s} d="{wa2}"/><path {t_s} d="{wa1}"/><circle {c_f} cx="12" cy="19" r="1.5"/>'),
            ("network-wireless-20", f'<path {d_s} d="{wa4}"/><path {d_s} d="{wa3}"/><path {d_s} d="{wa2}"/><path {t_s} d="{wa1}"/><circle {w_f} cx="12" cy="19" r="1.5"/>'),
            ("network-wireless-0", f'<path {d_s} d="{wa4}"/><path {d_s} d="{wa3}"/><path {d_s} d="{wa2}"/><path {d_s} d="{wa1}"/><circle {n_f} cx="12" cy="19" r="1.5"/>'),
            ("network-wireless-acquiring", f'<path {d_s} d="{wa4}"/><path {h_s} d="{wa3}"/><path {t_s} d="{wa2}"/><path {d_s} d="{wa1}"/><circle {c_f} cx="12" cy="19" r="1.5"/>'),
            ("network-wireless-disconnected", f'<path {d_s} d="{wa3}"/><path {d_s} d="{wa2}"/><path {d_s} d="{wa1}"/><path {n_s} d="M5 5l14 14"/>'),
            ("network-wired-activated", f'<rect {t_s} x="4" y="4" width="16" height="10" rx="1"/><path {t_s} d="M12 14v5M8 19h8"/><path {c_s} d="M9 9h6"/>'),
            ("network-vpn", f'<path {t_s} d="M12 3l8 3v6c0 5-3.5 8-8 10-4.5-2-8-5-8-10V6z"/><path {c_s} d="M6.5 7.5l5.5-2 5.5 2"/><rect {h_s} x="9.5" y="11" width="5" height="4.5" rx="1"/><circle {h_f} cx="12" cy="13.2" r="0.9"/>'),
        ],
        "notification": [
            ("notification-active", f'<path {t_s} d="M6 16h12l-2-3V9a4 4 0 0 0-8 0v4zM10 19h4"/><circle {h_f} cx="16.5" cy="6.5" r="1.6"/>'),
            ("notification-inactive", f'<path {t_s} d="M6 16h12l-2-3V9a4 4 0 0 0-8 0v4zM10 19h4"/>'),
            ("notification-disabled", f'<path {d_s} d="M6 16h12l-2-3V9a4 4 0 0 0-8 0v4zM10 19h4"/><path {n_s} d="M5 5l14 14"/>'),
            ("notification-progress-active", f'<circle {d_s} cx="12" cy="12" r="8"/><path {c_s} d="M12 4a8 8 0 0 1 8 8"/><circle {h_f} cx="12" cy="12" r="1.3"/>'),
            ("notification-progress-inactive", f'<circle {t_s} cx="12" cy="12" r="8"/>'),
        ],
        "osd": [
            ("osd-rotate-cw", f'<path {t_s} d="M19 8V4l-3 3a8 8 0 1 0 2 9M19 4h-4"/><path {c_s} d="M16 7l3-3"/>'),
            ("osd-rotate-ccw", f'<path {t_s} d="M5 8V4l3 3a8 8 0 1 1-2 9M5 4h4"/><path {c_s} d="M8 7L5 4"/>'),
            ("osd-shutd-screen", f'<rect {t_s} x="3" y="4" width="18" height="12" rx="2"/><path {t_s} d="M8 20h8M12 16v4"/><path {c_s} d="M9 10h6"/>'),
            ("osd-shutd-laptop", f'<rect {t_s} x="4" y="5" width="16" height="10" rx="1.5"/><path {t_s} d="M2 18h20"/><path {c_s} d="M9 18h6"/>'),
            ("osd-duplicate", f'<rect {t_s} x="3" y="5" width="11" height="9" rx="1.5"/><rect {t_s} x="10" y="10" width="11" height="9" rx="1.5"/><path {h_s} d="M13 14.5h5"/>'),
        ],
        "system": [
            ("system-shutdown", f'<path {t_s} d="M7 6a8 8 0 1 0 10 0"/><path {n_s} d="M12 3v8"/>'),
            ("system-reboot", f'<path {t_s} d="M19 8V4l-3 3a8 8 0 1 0 2 9M19 4h-4"/><path {h_s} d="M16 7l3-3"/>'),
            ("system-suspend", f'<path {t_s} d="M7 5a8 8 0 1 0 12 10A7 7 0 0 1 7 5z"/><circle {c_f} cx="16" cy="7" r="1.2"/>'),
            ("system-lock-screen", f'<rect {t_s} x="5" y="10" width="14" height="11" rx="2"/><path {t_s} d="M8 10V7a4 4 0 0 1 8 0v3"/><path {h_s} d="M12 14v3"/>'),
            ("system-log-out", f'<path {t_s} d="M10 4H5v16h5M14 8l4 4-4 4M8 12h10"/><path {c_s} d="M15 9l3 3-3 3"/>'),
        ],
    }
    for name in CONTRACT["iconSheetFamilies"]:
        write(f"icons/{name}.svg", _plasma_icon_sheet(sheets[name]))


def main() -> None:
    global CURRENT_THEME, CURRENT_COLORS
    declared = set(CONTRACT["widgetFamilies"])
    if declared != set(FAMILY_RECIPES):
        raise RuntimeError("Plasma family recipe coverage differs from the 43-family contract")

    targets = (
        (THEME_STANDARD, TOKENS["colors"]),
        (THEME_OBSIDIAN, TOKENS["colorsObsidian"]),
    )
    for theme_root, colors in targets:
        CURRENT_THEME = theme_root
        CURRENT_COLORS = colors
        generate_plasma_assets()

    if CHECK_MODE and DRIFT:
        raise SystemExit("stale Plasma SVG assets: " + ", ".join(DRIFT))
    if not CHECK_MODE:
        std_count = len(list(THEME_STANDARD.rglob("*.svg")))
        obs_count = len(list(THEME_OBSIDIAN.rglob("*.svg")))
        print(f"Generated {std_count} Standard and {obs_count} Obsidian Plasma Style SVG assets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    CHECK_MODE = arguments.check
    main()
