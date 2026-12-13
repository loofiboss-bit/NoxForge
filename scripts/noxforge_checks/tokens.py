"""Token schema, motion contract, color-scheme, Konsole, and metadata validation."""

from __future__ import annotations

import configparser
from pathlib import Path

from .common import (
    COLOR_KEYS,
    COLOR_SECTIONS,
    REPOSITORY_URL,
    ROOT,
    THEME_ID,
    THEME_OBSIDIAN_ID,
    ValidationError,
    contrast_ratio,
    load_colors,
    load_json,
    rgb_hex,
)


def validate_tokens(version: str) -> dict[str, object]:
    tokens = load_json(ROOT / "design/tokens.json")
    if not isinstance(tokens, dict):
        raise ValidationError("design/tokens.json must contain an object")
    if tokens.get("themeId") != THEME_ID or tokens.get("version") != version:
        raise ValidationError("token identity or version does not match repository metadata")
    required_colors = {
        "background": "#0D1419",
        "surfaceSunken": "#10191F",
        "surface": "#141E25",
        "surfaceRaised": "#1B2831",
        "surfaceOverlay": "#22323B",
        "surfaceHover": "#283942",
        "surfaceSelected": "#223429",
        "border": "#2F414B",
        "borderStrong": "#455A64",
        "edgeHighlight": "#4B606A",
        "outlineMuted": "#354852",
        "textPrimary": "#E8F0F2",
        "textSecondary": "#A6B4B9",
        "textDisabled": "#748289",
        "accent": "#A3FF47",
        "accentPressed": "#82D936",
        "accentInk": "#0D1419",
        "accentSoft": "#243528",
        "accentMuted": "#71994F",
        "detailCyan": "#22D3EE",
        "detailViolet": "#A78BFA",
        "negative": "#FF6B7A",
        "neutral": "#FBBF24",
        "shadowAmbient": "#090C0F",
        "shadowOverlay": "#050708",
    }
    if tokens.get("schemaVersion") != 18 or tokens.get("colors") != required_colors:
        raise ValidationError("design tokens must use Schema 18 and match the locked NoxForge palette")
    expected_union_modules = [
        "variables.css",
        "defaults.css",
        "global.css",
        "application.css",
        "button.css",
        "tabs.css",
        "delegate.css",
        "text.css",
        "check.css",
        "popup.css",
        "bars.css",
        "kirigami.css",
        "tables.css",
        "calendar.css",
        "widgets.css",
        "style.css",
    ]
    kdec_cfg = tokens.get("kdecoration3", {})
    union2_cfg = tokens.get("unionV2", {})
    plasmoid_cfg = tokens.get("plasmoid", {})
    if (
        kdec_cfg.get("pluginId") != "io.github.loofiboss.noxforge"
        or kdec_cfg.get("configFile") != "noxforgerc"
        or kdec_cfg.get("titlebarHeightPx") != 28
        or kdec_cfg.get("forgeNotchPx") != 4
        or kdec_cfg.get("activeAccentRailWidthPx") != 16
        or kdec_cfg.get("activeAccentRailHeightPx") != 2
        or kdec_cfg.get("borderPx") != 1
        or kdec_cfg.get("maximizedFlat") is not True
        or kdec_cfg.get("liveWatcher") is not True
        or kdec_cfg.get("portableFallback") != "aurorae-v2"
    ):
        raise ValidationError("kdecoration3 token contract (Schema 18) is invalid")
    if (
        union2_cfg.get("engineVersion") != "6.8.4"
        or union2_cfg.get("modules") != expected_union_modules
        or union2_cfg.get("rtlVariants") != ["noxforge-rtl", "noxforge-obsidian-rtl"]
        or union2_cfg.get("imageAssets") != ["checkmark.svg", "indeterminate.svg", "radio.svg"]
    ):
        raise ValidationError("unionV2 token contract (Schema 18) is invalid")
    if (
        plasmoid_cfg.get("id") != "io.github.loofiboss.noxforge.applet"
        or plasmoid_cfg.get("backendModule") != "io.github.loofiboss.noxforge.applet"
        or plasmoid_cfg.get("backendType") != "qt6-qml-cpp"
        or plasmoid_cfg.get("usesPlasma5Support") is not False
        or plasmoid_cfg.get("optInOnly") is not True
    ):
        raise ValidationError("plasmoid token contract (Schema 18) is invalid")
    if tokens.get("schemaVersion") >= 17:
        duotone_cfg = tokens.get("duotoneIconography", {})
        aurorae_cfg = tokens.get("auroraeV2", {})
        wall_cfg = tokens.get("wallpaperV2", {})
        eco4_cfg = tokens.get("ecosystemV4", {})
        accents_cfg = tokens.get("accents", {})
        if not {"lime", "cyan", "violet", "amber", "crimson", "ice", "custom"}.issubset(set(accents_cfg)):
            raise ValidationError("tokens Schema 17 requires 6-accent matrix + custom")
        if duotone_cfg.get("opticalSizes") != [16, 22, 32, 48, 64]:
            raise ValidationError("duotoneIconography token contract (Schema 17) is invalid")
        if aurorae_cfg.get("shadowEnabled") is not True or aurorae_cfg.get("maximizedFlat") is not True:
            raise ValidationError("auroraeV2 token contract (Schema 17) is invalid")
        if wall_cfg.get("colorDepth") != "PNG24" or wall_cfg.get("dynamicDayNight") is not True:
            raise ValidationError("wallpaperV2 token contract (Schema 17) is invalid")
        if eco4_cfg.get("apps") != ["bat", "delta", "fzf", "eza", "wofi", "fastfetch"]:
            raise ValidationError("ecosystemV4 token contract (Schema 17) is invalid")
    if tokens.get("schemaVersion") >= 16:
        kinetic_cfg = tokens.get("kineticIconography", {})
        eco3_cfg = tokens.get("ecosystemV3", {})
        if (
            kinetic_cfg.get("levels") != [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
            or kinetic_cfg.get("spriteFrames") != 16
            or kinetic_cfg.get("respectsReducedMotion") is not True
        ):
            raise ValidationError("kineticIconography token contract (Schema 16) is invalid")
        if eco3_cfg.get("apps") != ["yazi", "lazygit", "zellij", "tmux"]:
            raise ValidationError("ecosystemV3 token contract (Schema 16) is invalid")
    if tokens.get("schemaVersion") >= 15:
        union_cfg = tokens.get("union", {})
        kwin68_cfg = tokens.get("kwin68", {})
        if (
            union_cfg.get("engineVersion") != "6.8"
            or union_cfg.get("inputType") != "css"
            or union_cfg.get("styles") != ["noxforge", "noxforge-obsidian"]
        ):
            raise ValidationError("union token contract (Schema 15) is invalid")
        if kwin68_cfg.get("displayProtocol") != "wayland-only" or not kwin68_cfg.get("csdRuleSync"):
            raise ValidationError("kwin68 token contract (Schema 15) is invalid")
    if tokens.get("schemaVersion") >= 14:
        gtk_cfg = tokens.get("gtk", {})
        eco_cfg = tokens.get("ecosystem", {})
        if not gtk_cfg.get("dynamicCssVariables") or not gtk_cfg.get("managedUserImport"):
            raise ValidationError("gtk token contract (Schema 14) is missing dynamicCssVariables or managedUserImport")
        if eco_cfg.get("syncPolicy") != "stateful-reversible" or eco_cfg.get("backupSuffix") != ".noxforge.bak":
            raise ValidationError("ecosystem token contract (Schema 14) is invalid")
    if tokens.get("schemaVersion") >= 13:
        accents = tokens.get("accents", {})
        for key in ("lime", "cyan", "violet", "amber"):
            if key in accents:
                if "surfaceSelected" not in accents[key] or "surfaceSelectedObsidian" not in accents[key]:
                    raise ValidationError(f"accent {key} is missing surfaceSelected or surfaceSelectedObsidian tokens")
    if tokens.get("schemaVersion") >= 12:
        motion = tokens.get("motion")
        if not isinstance(motion, dict) or "reducedMotion" not in motion:
            raise ValidationError("motion token contract is missing reducedMotion")
        accents = tokens.get("accents", {})
        if "custom" not in accents:
            raise ValidationError("custom accent token contract is missing")
    if tokens.get("schemaVersion") >= 11:
        signal = tokens.get("iconography", {}).get("signal")
        if not isinstance(signal, dict) or signal.get("tiers") != [0, 25, 50, 75, 100]:
            raise ValidationError("signal token contract is incomplete")
    if tokens.get("schemaVersion") >= 10:
        accents = tokens.get("accents")
        if not isinstance(accents, dict) or not {"lime", "cyan", "violet", "amber"}.issubset(set(accents)):
            raise ValidationError("accent matrix contract is incomplete")
    if tokens.get("schemaVersion") >= 9:
        colors_obsidian = tokens.get("colorsObsidian")
        if not isinstance(colors_obsidian, dict) or colors_obsidian.get("background") != "#000000":
            raise ValidationError("colorsObsidian tokens are incomplete or invalid")
    if tokens.get("schemaVersion") >= 8:
        syntax = tokens.get("syntax")
        if not isinstance(syntax, dict) or set(syntax) != {"standard", "obsidian"}:
            raise ValidationError("syntax token contract is incomplete")
        syntax_keys = {"keyword", "function", "string", "type", "number", "comment", "operator", "variable", "error"}
        for variant in ("standard", "obsidian"):
            variant_tokens = syntax.get(variant)
            if not isinstance(variant_tokens, dict) or set(variant_tokens) != syntax_keys:
                raise ValidationError(f"syntax tokens for {variant} are incomplete")
    variants = tokens.get("variants")
    if not isinstance(variants, dict) or variants.get("obsidian") != {
        "background": "#000000",
        "surfaceSunken": "#05080A",
        "surface": "#0A0F13",
        "surfaceRaised": "#121B21",
        "surfaceSelected": "#192D1E",
        "textPrimary": "#E8F0F2",
        "textSecondary": "#A6B4B9",
        "accent": "#A3FF47",
        "detailCyan": "#22D3EE",
        "detailViolet": "#A78BFA",
        "negative": "#FF6B7A",
        "neutral": "#FBBF24",
    }:
        raise ValidationError("Obsidian palette tokens are incomplete or changed")
    terminal = tokens.get("terminal")
    if not isinstance(terminal, dict):
        raise ValidationError("terminal token contract is missing")
    backgrounds = terminal.get("backgrounds")
    foreground = terminal.get("foreground")
    ansi = terminal.get("ansi")
    if not isinstance(backgrounds, dict) or not isinstance(foreground, dict) or not isinstance(ansi, dict):
        raise ValidationError("terminal token contract is incomplete")
    for variant in ("standard", "obsidian"):
        values = backgrounds.get(variant)
        if not isinstance(values, dict) or set(values) != {"background", "faint", "intense"}:
            raise ValidationError(f"terminal {variant} backgrounds are incomplete")
    if set(foreground) != {"normal", "faint", "intense"} or set(ansi) != {
        "black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"
    }:
        raise ValidationError("terminal ANSI token contract is incomplete")
    for name, values in [("foreground", foreground), *ansi.items()]:
        if not isinstance(values, dict) or set(values) != {"normal", "faint", "intense"}:
            raise ValidationError(f"terminal {name} contrast tokens are incomplete")
    geometry = tokens.get("geometry")
    semantic_roles = tokens.get("semanticRoles")
    opacity = tokens.get("opacity")
    elevation = tokens.get("elevation")
    overlay = tokens.get("overlay")
    shadow = tokens.get("shadow")
    motion = tokens.get("motion")
    states = tokens.get("states")
    typography = tokens.get("typography")
    iconography = tokens.get("iconography")
    hallmark = tokens.get("hallmark")
    if not all(
        isinstance(value, dict)
        for value in (
            geometry,
            semantic_roles,
            opacity,
            elevation,
            overlay,
            shadow,
            motion,
            states,
            typography,
            iconography,
            hallmark,
        )
    ):
        raise ValidationError("design token schema v5 objects are incomplete")
    if (
        geometry.get("forgeNotch") != 4
        or geometry.get("compactSpacing") != 4
        or geometry.get("standardSpacing") != 8
        or geometry.get("overlayRadius") != 8
        or geometry.get("controlHeight") != 32
        or geometry.get("largeControlHeight") != 40
    ):
        raise ValidationError("design geometry does not match Kinetic Precision")
    if opacity != {
        "enabled": 1.0,
        "inactive": 0.72,
        "disabled": 0.55,
        "subtle": 0.12,
        "scrim": 0.72,
    }:
        raise ValidationError("design opacity roles are incomplete")

    role_names = {
        "canvas",
        "sunken",
        "surface",
        "raised",
        "overlay",
        "control",
        "controlHover",
        "controlPressed",
        "selection",
        "primaryAction",
        "primaryActionPressed",
        "focus",
        "disabled",
        "busy",
        "error",
        "success",
    }
    if set(semantic_roles) != role_names:
        raise ValidationError("semantic color roles are incomplete")
    for name, role in semantic_roles.items():
        if not isinstance(role, dict) or set(role) != {"background", "foreground", "border"}:
            raise ValidationError(f"semantic role {name} is incomplete")
        if any(reference not in required_colors for reference in role.values()):
            raise ValidationError(f"semantic role {name} references an unknown color")

    if set(elevation) != {"flat", "surface", "raised", "overlay"}:
        raise ValidationError("elevation roles are incomplete")
    for name, level in elevation.items():
        if (
            not isinstance(level, dict)
            or set(level) != {"level", "shadow"}
            or not isinstance(level.get("level"), int)
            or level["level"] < 0
            or level.get("shadow") not in shadow
        ):
            raise ValidationError(f"elevation role {name} is invalid")
    if set(overlay) != {"none", "hover", "pressed", "busy", "selection", "scrim"}:
        raise ValidationError("overlay roles are incomplete")
    for name, layer in overlay.items():
        if (
            not isinstance(layer, dict)
            or layer.get("color") not in required_colors
            or not isinstance(layer.get("opacity"), (int, float))
            or not 0 <= layer["opacity"] <= 1
        ):
            raise ValidationError(f"overlay role {name} is invalid")
    if set(shadow) != {"none", "ambient", "overlay"}:
        raise ValidationError("shadow roles are incomplete")
    for name, recipe in shadow.items():
        if not isinstance(recipe, dict) or recipe.get("color") not in required_colors:
            raise ValidationError(f"shadow role {name} is invalid")
        if set(recipe) != {"color", "opacity", "offsetX", "offsetY", "blurRadius", "spreadRadius"}:
            raise ValidationError(f"shadow role {name} is incomplete")
        if (
            not isinstance(recipe["opacity"], (int, float))
            or not 0 <= recipe["opacity"] <= 1
        ):
            raise ValidationError(f"shadow role {name} has invalid opacity")
        dimensions = [recipe[key] for key in ("offsetX", "offsetY", "blurRadius", "spreadRadius")]
        if any(not isinstance(value, int) or value % 4 for value in dimensions):
            raise ValidationError(f"shadow role {name} breaks the 4 px grid")

    expected_motion = {
        "instantMs": 0,
        "pressMs": 90,
        "productiveMs": 120,
        "selectionMs": 140,
        "containerMs": 180,
        "expressiveMs": 260,
        "staggerMs": 24,
        "busyCycleMs": 900,
        "curves": {
            "productiveEnter": [0.2, 0.0, 0.0, 1.0],
            "standard": [0.4, 0.0, 0.2, 1.0],
            "exit": [0.4, 0.0, 1.0, 1.0],
            "expressive": [0.2, 0.0, 0.0, 1.0],
        },
        "reducedMotion": {
            "durationMs": 0,
            "spatialMotion": False,
            "busyIndicatorStatic": True,
            "opacityTransitions": False,
        },
    }
    if tokens.get("schemaVersion") >= 11 and "interactions" in motion:
        expected_motion["interactions"] = {
            "errorShake": {
                "durationMs": 220,
                "steps": [-8, 8, -5, 5, -2, 0],
            },
            "cardScale": 1.04,
            "progressPulseMs": 1200,
        }
    if tokens.get("schemaVersion") >= 12:
        expected_motion["reducedMotion"] = {
            "policy": "respect-system",
            "fallbackMs": 0,
            "durationMs": 0,
            "spatialMotion": False,
            "busyIndicatorStatic": True,
            "opacityTransitions": False,
            "shakeReplacement": "edge-flash",
        }
    if motion != expected_motion:
        raise ValidationError("design motion does not match Kinetic Precision")
    if states.get("focusStyle") != "single-2px-outline" or states.get("normalNotch") is not False:
        raise ValidationError("design state hierarchy does not match Kinetic Precision")
    hierarchy = states.get("hierarchy")
    state_names = {
        "default",
        "hover",
        "focus",
        "pressed",
        "checked",
        "selected",
        "disabled",
        "busy",
        "error",
        "success",
    }
    if not isinstance(hierarchy, dict) or set(hierarchy) != state_names:
        raise ValidationError("interactive state hierarchy is incomplete")
    motion_names = {
        "instantMs",
        "pressMs",
        "productiveMs",
        "selectionMs",
        "busyCycleMs",
    }
    indicator_names = {
        "none",
        "singleFocusRing",
        "checkGlyph",
        "leadingMarker",
        "busyGlyph",
        "errorGlyph",
        "successGlyph",
    }
    for name, state in hierarchy.items():
        if not isinstance(state, dict) or set(state) != {
            "role",
            "opacity",
            "elevation",
            "overlay",
            "indicator",
            "motion",
        }:
            raise ValidationError(f"interactive state {name} is incomplete")
        if (
            state["role"] not in semantic_roles
            or state["opacity"] not in opacity
            or state["elevation"] not in elevation
            or state["overlay"] not in overlay
            or state["indicator"] not in indicator_names
            or state["motion"] not in motion_names
        ):
            raise ValidationError(f"interactive state {name} has an invalid token reference")
    if (
        iconography.get("grid") != 24
        or iconography.get("opticalSizes") != [16, 22]
        or iconography.get("accentCoveragePercentMax") != 8
    ):
        raise ValidationError("iconography tokens are incomplete")
    typography_roles = typography.get("roles")
    expected_typography_roles = {
        "displayClock",
        "surfaceTitle",
        "sectionTitle",
        "body",
        "controlLabel",
        "metadata",
        "microLabel",
    }
    if (
        typography.get("family") != "system-ui"
        or not isinstance(typography_roles, dict)
        or set(typography_roles) != expected_typography_roles
    ):
        raise ValidationError("semantic typography roles are incomplete")
    for name, role in typography_roles.items():
        required = {"pixelSize", "weight", "tracking", "lineHeight"}
        if name == "displayClock":
            required.add("tabularNumbers")
        if not isinstance(role, dict) or set(role) != required:
            raise ValidationError(f"semantic typography role {name} is incomplete")
        if (
            not isinstance(role["pixelSize"], int)
            or role["pixelSize"] <= 0
            or not isinstance(role["lineHeight"], int)
            or role["lineHeight"] <= 0
            or role["lineHeight"] % 4
        ):
            raise ValidationError(f"semantic typography role {name} breaks the 4 px grid")

    contrast_pairs = tokens.get("contrastPairs")
    if not isinstance(contrast_pairs, list) or not contrast_pairs:
        raise ValidationError("documented contrast pairs are missing")
    covered_pairs: set[tuple[str, str]] = set()
    pair_names: set[str] = set()
    for pair in contrast_pairs:
        if not isinstance(pair, dict) or set(pair) != {
            "name",
            "foreground",
            "background",
            "minimumRatio",
        }:
            raise ValidationError("a documented contrast pair is incomplete")
        foreground = pair["foreground"]
        background = pair["background"]
        minimum = pair["minimumRatio"]
        if (
            pair["name"] in pair_names
            or foreground not in required_colors
            or background not in required_colors
            or not isinstance(minimum, (int, float))
        ):
            raise ValidationError("a documented contrast pair is invalid")
        pair_names.add(pair["name"])
        covered_pairs.add((foreground, background))
        actual = contrast_ratio(required_colors[foreground], required_colors[background])
        if actual < minimum:
            raise ValidationError(
                f"contrast pair {pair['name']} is {actual:.2f}:1, below {minimum:.2f}:1"
            )
        obs_colors = tokens.get("colorsObsidian", {})
        if isinstance(obs_colors, dict) and foreground in obs_colors and background in obs_colors:
            actual_obs = contrast_ratio(obs_colors[foreground], obs_colors[background])
            if actual_obs < minimum:
                raise ValidationError(
                    f"Obsidian contrast pair {pair['name']} is {actual_obs:.2f}:1, below {minimum:.2f}:1"
                )
    obs_colors = tokens.get("colorsObsidian", {})
    assert isinstance(obs_colors, dict)
    accents_matrix = tokens.get("accents", {})
    assert isinstance(accents_matrix, dict)
    for accent_key in ("lime", "cyan", "violet", "amber", "crimson", "ice"):
        entry = accents_matrix.get(accent_key)
        if not isinstance(entry, dict):
            raise ValidationError(f"missing accent preset {accent_key}")
        for role_name in ("accent", "accentPressed"):
            hex_val = entry.get(role_name)
            if not isinstance(hex_val, str):
                raise ValidationError(f"accent {accent_key}.{role_name} missing")
            ratio_g = contrast_ratio(hex_val, required_colors["accentInk"])
            ratio_o = contrast_ratio(hex_val, obs_colors["accentInk"])
            if ratio_g < 4.5 or ratio_o < 4.5:
                raise ValidationError(
                    f"accent {accent_key}.{role_name} ({hex_val}) fails WCAG AA 4.5:1 "
                    f"(Graphite={ratio_g:.2f}:1, Obsidian={ratio_o:.2f}:1)"
                )
        surf_ratio = contrast_ratio(entry["accent"], required_colors["surface"])
        if surf_ratio < 4.5:
            raise ValidationError(
                f"accent {accent_key}.accent vs Graphite surface is {surf_ratio:.2f}:1 (< 4.5:1)"
            )
    required_pairs = {
        (role["foreground"], role["background"])
        for role in semantic_roles.values()
    }
    if not required_pairs.issubset(covered_pairs):
        raise ValidationError("contrast coverage does not include every semantic role")

    score_names = {
        "philosophy",
        "hierarchy",
        "execution",
        "specificity",
        "restraint",
        "variety",
    }
    if set(hallmark) != score_names or any(
        not isinstance(score, int) or not 4 <= score <= 5
        for score in hallmark.values()
    ):
        raise ValidationError("Hallmark scores must be complete and at least 4/5")
    return tokens


def validate_motion_contract(tokens: dict[str, object], version: str) -> None:
    contract = load_json(ROOT / "design/motion-contract.json")
    if (
        not isinstance(contract, dict)
        or contract.get("schemaVersion") != 1
        or contract.get("themeId") != THEME_ID
        or contract.get("version") != version
    ):
        raise ValidationError("motion contract identity is invalid")
    policy = contract.get("policy")
    performance = contract.get("performance")
    surfaces = contract.get("surfaces")
    transitions = contract.get("transitions")
    reduced = contract.get("reducedMotion")
    if not all(
        isinstance(value, dict)
        for value in (policy, performance, surfaces, transitions, reduced)
    ):
        raise ValidationError("motion contract sections are incomplete")
    if (
        policy.get("idleAnimationAllowed") is not False
        or policy.get("springAllowed") is not False
        or policy.get("overshootAllowed") is not False
        or policy.get("layoutPropertyAnimationAllowed") is not False
        or policy.get("focusIndicatorAnimated") is not False
    ):
        raise ValidationError("motion policy permits a forbidden behavior")
    if (
        performance.get("targetFramesPerSecond") != 60
        or performance.get("maximumTravelPx", 99) > 8
        or performance.get("maximumConcurrentTransitionsPerSurface", 99) > 8
    ):
        raise ValidationError("motion performance limits are invalid")
    state_names = set(tokens["states"]["hierarchy"])
    if not state_names.issubset(transitions):
        raise ValidationError("every semantic state must define animated behavior")
    reduced_outcomes = reduced.get("stateOutcomes")
    if not isinstance(reduced_outcomes, dict) or set(reduced_outcomes) != state_names:
        raise ValidationError("every semantic state must define reduced-motion behavior")
    motion = tokens["motion"]
    duration_names = {
        name
        for name, value in motion.items()
        if name.endswith("Ms") and isinstance(value, int)
    }
    curve_names = set(motion["curves"])
    allowed_properties = {"opacity", "color", "transform"}
    for name, transition in transitions.items():
        if (
            not isinstance(transition, dict)
            or set(transition) != {"duration", "curve", "properties"}
            or transition["duration"] not in duration_names
            or transition["curve"] not in curve_names
            or not isinstance(transition["properties"], list)
            or not set(transition["properties"]).issubset(allowed_properties)
        ):
            raise ValidationError(f"motion transition {name} is invalid")
    if (
        reduced.get("duration") != "instantMs"
        or reduced.get("spatialMotion") is not False
        or reduced.get("opacityTransitions") is not False
        or reduced.get("busyOutcome") != "static-semantic-glyph"
    ):
        raise ValidationError("reduced-motion behavior is incomplete")


def validate_color_scheme(path: Path, expected_name: str = "NoxForgeDark") -> None:
    parser = load_colors(path)
    missing = COLOR_SECTIONS.difference(parser.sections())
    if missing:
        raise ValidationError(f"{path.name} is missing sections: {sorted(missing)}")
    for section in COLOR_SECTIONS:
        missing_keys = COLOR_KEYS.difference(parser[section])
        if missing_keys:
            raise ValidationError(f"{path.name} [{section}] missing keys: {sorted(missing_keys)}")
        for key in COLOR_KEYS:
            value = parser[section][key]
            try:
                channels = [int(channel) for channel in value.split(",")]
            except ValueError as error:
                raise ValidationError(f"invalid RGB value {value!r} in [{section}] {key}") from error
            if len(channels) != 3 or any(channel < 0 or channel > 255 for channel in channels):
                raise ValidationError(f"invalid RGB value {value!r} in [{section}] {key}")
    if parser["General"].get("colorscheme") != expected_name:
        raise ValidationError(f"{path.name} has the wrong ColorScheme identifier")


def validate_color_schemes() -> None:
    validate_color_scheme(ROOT / "color-schemes/NoxForgeDark.colors", "NoxForgeDark")
    validate_color_scheme(ROOT / "color-schemes/NoxForgeObsidian.colors", "NoxForgeObsidian")
    validate_color_scheme(ROOT / f"plasma/desktoptheme/{THEME_ID}/colors", "NoxForgeDark")
    validate_color_scheme(ROOT / f"plasma/desktoptheme/{THEME_OBSIDIAN_ID}/colors", "NoxForgeObsidian")
    if (ROOT / "color-schemes/NoxForgeDark.colors").read_bytes() != (
        ROOT / f"plasma/desktoptheme/{THEME_ID}/colors"
    ).read_bytes():
        raise ValidationError("standalone and Plasma Style Graphite color schemes differ")
    if (ROOT / "color-schemes/NoxForgeObsidian.colors").read_bytes() != (
        ROOT / f"plasma/desktoptheme/{THEME_OBSIDIAN_ID}/colors"
    ).read_bytes():
        raise ValidationError("standalone and Plasma Style Obsidian color schemes differ")


def validate_konsole() -> None:
    for name in ("NoxForge", "NoxForgeObsidian"):
        path = ROOT / f"konsole/{name}.colorscheme"
        if not path.is_file():
            raise ValidationError(f"{path.name} is missing")
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(path, encoding="utf-8")
        if "General" not in parser or "Background" not in parser or "Foreground" not in parser:
            raise ValidationError(f"{path.name} missing required Konsole sections")
        background = rgb_hex(parser["Background"]["Color"], label=f"{path.name} background")
        foreground = rgb_hex(parser["Foreground"]["Color"], label=f"{path.name} foreground")
        if contrast_ratio(foreground, background) < 7.0:
            raise ValidationError(f"{path.name} foreground contrast is below 7:1")
        for index in range(8):
            for suffix in ("", "Faint", "Intense"):
                section = f"Color{index}{suffix}"
                if section not in parser:
                    raise ValidationError(f"{path.name} missing {section}")
                color = rgb_hex(parser[section]["Color"], label=f"{path.name} {section}")
                if contrast_ratio(color, background) < 4.5:
                    raise ValidationError(f"{path.name} {section} contrast is below 4.5:1")


def validate_metadata(version: str) -> None:
    for theme_id in (THEME_ID, THEME_OBSIDIAN_ID):
        path = ROOT / f"plasma/desktoptheme/{theme_id}/metadata.json"
        metadata = load_json(path)
        if not isinstance(metadata, dict) or not isinstance(metadata.get("KPlugin"), dict):
            raise ValidationError(f"Plasma Style metadata requires a KPlugin object ({theme_id})")
        plugin = metadata["KPlugin"]
        if plugin.get("Id") != theme_id or plugin.get("Version") != version:
            raise ValidationError(f"Plasma Style metadata identity or version mismatch ({theme_id})")
        if path.parent.name != plugin.get("Id"):
            raise ValidationError(f"Plasma Style directory must match KPlugin.Id ({theme_id})")
        if metadata.get("X-Plasma-API") != "5.0":
            raise ValidationError(f"Plasma Style metadata has an unexpected X-Plasma-API ({theme_id})")

    applet_meta_path = ROOT / "plasma/plasmoids/io.github.loofiboss.noxforge.applet/metadata.json"
    applet_meta = load_json(applet_meta_path)
    if (
        not isinstance(applet_meta, dict)
        or applet_meta.get("KPackageStructure") != "Plasma/Applet"
        or not isinstance(applet_meta.get("KPlugin"), dict)
    ):
        raise ValidationError("Plasmoid metadata.json must declare Plasma/Applet and KPlugin")
    applet_plugin = applet_meta["KPlugin"]
    if (
        applet_plugin.get("Id") != "io.github.loofiboss.noxforge.applet"
        or applet_plugin.get("Version") != version
        or applet_plugin.get("EnabledByDefault") is not False
    ):
        raise ValidationError("Plasmoid metadata identity, version, or opt-in flag mismatch")


def validate_repository_urls() -> None:
    json_metadata = (
        ROOT / f"plasma/desktoptheme/{THEME_ID}/metadata.json",
        ROOT / f"plasma/desktoptheme/{THEME_OBSIDIAN_ID}/metadata.json",
        ROOT / f"look-and-feel/{THEME_ID}/metadata.json",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/metadata.json",
        ROOT / "plasma/plasmoids/io.github.loofiboss.noxforge.applet/metadata.json",
    )
    for path in json_metadata:
        metadata = load_json(path)
        plugin = metadata.get("KPlugin") if isinstance(metadata, dict) else None
        if not isinstance(plugin, dict) or plugin.get("Website") != REPOSITORY_URL:
            raise ValidationError(f"{path.relative_to(ROOT)} has the wrong repository URL")

    desktop_metadata = (
        (
            ROOT / f"aurorae/{THEME_ID}/metadata.desktop",
            "Desktop Entry",
            "x-kde-plugininfo-website",
        ),
        (
            ROOT / f"aurorae/{THEME_OBSIDIAN_ID}/metadata.desktop",
            "Desktop Entry",
            "x-kde-plugininfo-website",
        ),
        (ROOT / "sddm/NoxForge/metadata.desktop", "SddmGreeterTheme", "website"),
        (ROOT / "sddm/NoxForgeObsidian/metadata.desktop", "SddmGreeterTheme", "website"),
    )
    for path, section, key in desktop_metadata:
        metadata = load_colors(path)
        if metadata[section].get(key) != REPOSITORY_URL:
            raise ValidationError(f"{path.relative_to(ROOT)} has the wrong repository URL")
