"""Plasma Style, Look-and-Feel, QML, TabBox, Aurorae, Icons, Cursors, Sounds, SDDM, and Wallpaper validation."""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
import struct
import wave

import defusedxml.ElementTree as ET

from .common import (
    PLASMA_STATES,
    POSITIONS,
    ROOT,
    THEME_ID,
    THEME_OBSIDIAN_ID,
    ValidationError,
    frame_base_paint,
    load_colors,
    load_json,
    png_dimensions,
    svg_ids,
)


def validate_plasma_style() -> None:
    theme = ROOT / f"plasma/desktoptheme/{THEME_ID}"
    contract = load_json(ROOT / "design/plasma-semantic-contract.json")
    if not isinstance(contract, dict) or contract.get("schemaVersion") != 4 or contract.get("plasmaVersion") not in ("6.7", "6.8"):
        raise ValidationError("Plasma semantic contract must target Plasma 6.7/6.8 with schema version 4")
    material_policy = contract.get("materialPolicy")
    if not isinstance(material_policy, dict) or material_policy.get("hierarchy") != [
        "canvas", "sunken", "surface", "raised", "overlay"
    ]:
        raise ValidationError("Plasma material hierarchy is incomplete")
    if (
        material_policy.get("edgeHighlightRecipe") != "edgeHighlight"
        or material_policy.get("overlayShadowRecipe") != "overlayShadow"
        or material_policy.get("coloredShadows") is not False
        or material_policy.get("runtimeSvgFilters") is not False
        or material_policy.get("blurRequiredForReadability") is not False
    ):
        raise ValidationError("Plasma material safety and depth policy is incomplete")
    widget_families = contract.get("widgetFamilies")
    weather_families = contract.get("weatherFamilies")
    if not isinstance(widget_families, list) or len(widget_families) != 43:
        raise ValidationError("Plasma semantic contract must declare all 43 widget families")
    if not isinstance(weather_families, list) or weather_families != ["wind-arrows"]:
        raise ValidationError("Plasma weather artwork contract is incomplete")
    recipes = contract.get("semanticRecipes")
    family_recipes = contract.get("familyRecipes")
    if not isinstance(recipes, dict) or not isinstance(family_recipes, dict):
        raise ValidationError("Plasma semantic recipe maps are missing")
    if set(family_recipes) != set(widget_families):
        raise ValidationError("Plasma semantic recipes must cover exactly all 43 widget families")
    invalid_recipes = sorted(
        family for family, recipe_name in family_recipes.items() if recipe_name not in recipes
    )
    if invalid_recipes:
        raise ValidationError(f"Plasma families reference unknown semantic recipes: {invalid_recipes}")
    qualified_surfaces = contract.get("qualifiedSurfaces")
    required_surfaces = {
        "panels",
        "popups",
        "notifications",
        "tooltips",
        "calendarWeather",
        "inputs",
        "osdContainment",
    }
    if not isinstance(qualified_surfaces, dict) or set(qualified_surfaces) != required_surfaces:
        raise ValidationError("Plasma shell surface qualification map is incomplete")
    missing_families = [name for name in widget_families if not (theme / f"widgets/{name}.svg").is_file()]
    missing_weather = [name for name in weather_families if not (theme / f"weather/{name}.svg").is_file()]
    if missing_families or missing_weather:
        raise ValidationError(f"Plasma asset families are incomplete: {missing_families + missing_weather}")
    for surface, paths in qualified_surfaces.items():
        if not isinstance(paths, list) or not paths or any(not (theme / relative).is_file() for relative in paths):
            raise ValidationError(f"Plasma shell surface qualification is incomplete: {surface}")
    backgrounds = {
        "dialogs/background.svg",
        "widgets/panel-background.svg",
        "widgets/background.svg",
        "widgets/tooltip.svg",
    }
    for relative in backgrounds:
        found = svg_ids(theme / relative)
        required = POSITIONS | {f"mask-{position}" for position in POSITIONS}
        if not required.issubset(found):
            raise ValidationError(f"{relative} has an incomplete background or blur mask frame")
    background_variants = contract.get("backgroundVariants")
    if not isinstance(background_variants, list) or len(background_variants) != 12:
        raise ValidationError("Plasma Style requires all opaque, solid and translucent background variants")
    variant_recipes = contract.get("backgroundVariantRecipes")
    if not isinstance(variant_recipes, dict) or set(variant_recipes) != set(background_variants):
        raise ValidationError("Plasma background variants lack material recipes")
    if {value.get("blur") for value in variant_recipes.values()} != {"on", "off"}:
        raise ValidationError("Plasma background recipes must separate blur-on and blur-off variants")
    for relative in background_variants:
        path = theme / relative
        try:
            tree = ET.parse(path)
        except (OSError, ET.ParseError) as error:
            raise ValidationError(f"invalid SVG {path.relative_to(ROOT)}: {error}") from error

        elements = {element.get("id"): element for element in tree.iter() if element.get("id") in POSITIONS}
        if len(elements) != len(POSITIONS):
            raise ValidationError(f"{relative} has an incomplete seam-free background frame")

        paints = {frame_base_paint(element) for element in elements.values()}
        if len(paints) != 1:
            raise ValidationError(f"{relative} uses inconsistent frame paints that can create dark seams")

        variant = variant_recipes[relative]
        if set(variant) != {"recipe", "opacity", "edgeHighlight", "overlayShadow", "blur"}:
            raise ValidationError(f"{relative} has an incomplete material recipe")
        text = path.read_text(encoding="utf-8")
        if variant["edgeHighlight"] and "NoxForge-EdgeHighlight" not in text:
            raise ValidationError(f"{relative} lacks its neutral edge highlight")
        if variant["overlayShadow"] and "NoxForge-OverlayShadow" not in text:
            raise ValidationError(f"{relative} lacks its controlled overlay shadow")
    for relative, states in PLASMA_STATES.items():
        found = svg_ids(theme / relative)
        for state in states:
            if not {f"{state}-{position}" for position in POSITIONS}.issubset(found):
                raise ValidationError(f"{relative} has an incomplete {state} frame")
    tasks = svg_ids(theme / "widgets/tasks.svg")
    for orientation in ("north", "south", "east", "west"):
        for state in PLASMA_STATES["widgets/tasks.svg"]:
            prefix = f"{orientation}-{state}"
            if not {f"{prefix}-{position}" for position in POSITIONS}.issubset(tasks):
                raise ValidationError(f"tasks.svg lacks the complete {prefix} edge state")
    required_hints = contract.get("requiredHints")
    if not isinstance(required_hints, dict):
        raise ValidationError("Plasma semantic contract lacks required hints")
    for family, hints in required_hints.items():
        found = svg_ids(theme / f"widgets/{family}.svg")
        if not set(hints).issubset(found):
            raise ValidationError(f"widgets/{family}.svg lacks required hints: {sorted(set(hints) - found)}")
    required_shell_assets = {
        "widgets/calendar.svg", "widgets/clock.svg", "widgets/busywidget.svg",
        "widgets/configuration-icons.svg", "widgets/containment-controls.svg",
        "widgets/pager.svg", "widgets/media-delegate.svg", "widgets/action-overlays.svg",
        "widgets/analog_meter.svg", "widgets/bar_meter_horizontal.svg",
        "widgets/bar_meter_vertical.svg", "widgets/notes.svg", "widgets/timer.svg",
        "solid/widgets/background.svg", "translucent/widgets/background.svg",
        "opaque/widgets/background.svg", "opaque/widgets/panel-background.svg",
    }
    missing_assets = sorted(relative for relative in required_shell_assets if not (theme / relative).is_file())
    if missing_assets:
        raise ValidationError(f"Plasma shell asset coverage is incomplete: {missing_assets}")
    icon_sheet_families = contract.get("iconSheetFamilies")
    if not isinstance(icon_sheet_families, list) or len(icon_sheet_families) != 8:
        raise ValidationError("Plasma icon sheet contract must declare all 8 icons/*.svg sheets")
    obsidian_theme = ROOT / "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
    missing_icon_sheets = [
        f"{variant}/{name}"
        for variant, root_dir in (("standard", theme), ("obsidian", obsidian_theme))
        for name in icon_sheet_families
        if not (root_dir / f"icons/{name}.svg").is_file()
    ]
    if missing_icon_sheets:
        raise ValidationError(f"Plasma desktoptheme icon sheets missing: {missing_icon_sheets}")
    for variant_name, check_theme in (("standard", theme), ("obsidian", obsidian_theme)):
        missing_var_widgets = [name for name in widget_families if not (check_theme / f"widgets/{name}.svg").is_file()]
        missing_var_weather = [name for name in weather_families if not (check_theme / f"weather/{name}.svg").is_file()]
        if missing_var_widgets or missing_var_weather:
            raise ValidationError(f"Plasma {variant_name} asset families are incomplete: {missing_var_widgets + missing_var_weather}")
        if len(list(check_theme.rglob("*.svg"))) < 64:
            raise ValidationError(f"Plasma {variant_name} Style requires the complete generated SVG asset set")
        for path in sorted(check_theme.rglob("*.svg")):
            text = path.read_text(encoding="utf-8")
            if 'id="current-color-scheme"' not in text or "ColorScheme-Highlight" not in text:
                raise ValidationError(f"{path.relative_to(ROOT)} does not use Plasma color classes")
            if "filter=" in text:
                raise ValidationError(f"{path.relative_to(ROOT)} uses unsupported runtime SVG filters")
        var_plasmarc = (check_theme / "plasmarc").read_text(encoding="utf-8")
        if "FallbackTheme" in var_plasmarc:
            raise ValidationError(f"complete Plasma {variant_name} Style must not declare a fallback theme")
        if list(check_theme.rglob("metadata.desktop")):
            raise ValidationError(f"Plasma {variant_name} Style must not use Plasma 5 metadata.desktop")
    capture_matrix = contract.get("sourceCaptureMatrix")
    if not isinstance(capture_matrix, dict) or capture_matrix != {
        "scales": [1.0, 1.25, 1.4, 2.0],
        "panelEdges": ["top", "bottom", "left", "right"],
        "layouts": ["standard", "compact"],
        "virtualOutputs": ["primary", "secondary"],
        "blur": ["on", "off"],
        "evidenceClass": "deterministic-static-svg-source",
        "qualifiesLivePlasma": False,
    }:
        raise ValidationError("Plasma static source capture matrix is incomplete or claims live evidence")


def validate_look_and_feel(version: str) -> None:
    required = (
        "contents/defaults",
        "contents/layouts/org.kde.plasma.desktop-layout.js",
        "contents/splash/Splash.qml",
        "contents/logout/Logout.qml",
        "contents/lockscreen/LockScreen.qml",
        "contents/lockscreen/NoxForgeMark.svg",
        "contents/lockscreen/NoxForgeLockup.svg",
        "contents/osd/Osd.qml",
        "contents/osd/OsdItem.qml",
        "contents/systemdialog/SystemDialog.qml",
        "contents/previews/preview.png",
    )
    for theme_id, color_scheme_name in (
        (THEME_ID, "NoxForgeDark"),
        (THEME_OBSIDIAN_ID, "NoxForgeObsidian"),
    ):
        package = ROOT / f"look-and-feel/{theme_id}"
        for name in ("metadata.json", "manifest.json"):
            data = load_json(package / name)
            if not isinstance(data, dict) or data.get("KPackageStructure") != "Plasma/LookAndFeel":
                raise ValidationError(f"{theme_id}/{name} must declare Plasma/LookAndFeel")
            plugin = data.get("KPlugin")
            if not isinstance(plugin, dict) or plugin.get("Id") != theme_id or plugin.get("Version") != version:
                raise ValidationError(f"{theme_id}/{name} identity or version mismatch")
        missing = [relative for relative in required if not (package / relative).is_file()]
        if missing:
            raise ValidationError(f"Look-and-Feel package {theme_id} is incomplete: {missing}")
        defaults = (package / "contents/defaults").read_text(encoding="utf-8")
        expected = ("widgetStyle=NoxForge", f"ColorScheme={color_scheme_name}", "Theme=NoxForge", f"name={theme_id}")
        if any(value not in defaults for value in expected):
            raise ValidationError(f"Look-and-Feel {theme_id} defaults do not select all NoxForge components")
        if re.search(r"breeze|default", defaults, re.IGNORECASE):
            raise ValidationError(f"Look-and-Feel {theme_id} defaults must not reference Breeze or default themes")
    validate_qml_design_consumers()


def validate_qml_design_consumers() -> None:
    qml_files = (
        ROOT / f"look-and-feel/{THEME_ID}/contents/splash/Splash.qml",
        ROOT / f"look-and-feel/{THEME_ID}/contents/logout/Logout.qml",
        ROOT / f"look-and-feel/{THEME_ID}/contents/lockscreen/LockScreen.qml",
        ROOT / f"look-and-feel/{THEME_ID}/contents/osd/Osd.qml",
        ROOT / f"look-and-feel/{THEME_ID}/contents/osd/OsdItem.qml",
        ROOT / f"look-and-feel/{THEME_ID}/contents/systemdialog/SystemDialog.qml",
        ROOT / f"kwin/tabbox/{THEME_ID}/contents/ui/Switcher.qml",
        ROOT / "sddm/NoxForge/Main.qml",
        ROOT / "plasma/plasmoids/io.github.loofiboss.noxforge.applet/contents/ui/main.qml",
    )
    obsidian_qml_files = (
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/splash/Splash.qml",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/logout/Logout.qml",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/lockscreen/LockScreen.qml",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/osd/Osd.qml",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/osd/OsdItem.qml",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/systemdialog/SystemDialog.qml",
        ROOT / f"kwin/tabbox/{THEME_OBSIDIAN_ID}/contents/ui/Switcher.qml",
        ROOT / "sddm/NoxForgeObsidian/Main.qml",
    )
    raw_color = re.compile(r"#[0-9A-Fa-f]{6,8}")
    for path in (*qml_files, *obsidian_qml_files):
        text = path.read_text(encoding="utf-8")
        if "Tokens {" not in text:
            raise ValidationError(f"{path.relative_to(ROOT)} does not consume generated tokens")
        if raw_color.search(text):
            raise ValidationError(f"{path.relative_to(ROOT)} contains a hard-coded palette color")
    token_copies = [path.parent / "Tokens.qml" for path in qml_files]
    if len({path.read_bytes() for path in token_copies}) != 1:
        raise ValidationError("physical Graphite QML token copies differ")
    obsidian_token_copies = [path.parent / "Tokens.qml" for path in obsidian_qml_files]
    if len({path.read_bytes() for path in obsidian_token_copies}) != 1:
        raise ValidationError("physical Obsidian QML token copies differ")
    marks = (
        ROOT / "design/brand/noxforge-mark.svg",
        ROOT / f"look-and-feel/{THEME_ID}/contents/splash/NoxForgeMark.svg",
        ROOT / f"look-and-feel/{THEME_ID}/contents/logout/NoxForgeMark.svg",
        ROOT / f"look-and-feel/{THEME_ID}/contents/lockscreen/NoxForgeMark.svg",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/lockscreen/NoxForgeMark.svg",
        ROOT / f"kwin/tabbox/{THEME_ID}/contents/ui/NoxForgeMark.svg",
        ROOT / "sddm/NoxForge/NoxForgeMark.svg",
    )
    if len({path.read_bytes() for path in marks}) != 1:
        raise ValidationError("physical canonical N/F mark copies differ")
    lockups = (
        ROOT / "design/brand/noxforge-lockup.svg",
        ROOT / f"look-and-feel/{THEME_ID}/contents/splash/NoxForgeLockup.svg",
        ROOT / f"look-and-feel/{THEME_ID}/contents/lockscreen/NoxForgeLockup.svg",
        ROOT / f"look-and-feel/{THEME_OBSIDIAN_ID}/contents/lockscreen/NoxForgeLockup.svg",
        ROOT / "sddm/NoxForge/NoxForgeLockup.svg",
    )
    if len({path.read_bytes() for path in lockups}) != 1:
        raise ValidationError("physical canonical NoxForge lockup copies differ")


def validate_tabbox(version: str) -> None:
    for theme_id in (THEME_ID, THEME_OBSIDIAN_ID):
        package = ROOT / f"kwin/tabbox/{theme_id}"
        metadata = load_json(package / "metadata.json")
        if not isinstance(metadata, dict) or metadata.get("KPackageStructure") != "KWin/WindowSwitcher":
            raise ValidationError(f"task switcher {theme_id} has the wrong KPackage structure")
        plugin = metadata.get("KPlugin")
        if not isinstance(plugin, dict) or plugin.get("Id") != theme_id or plugin.get("Version") != version:
            raise ValidationError(f"task switcher {theme_id} identity or version mismatch")
        if not (package / "contents/ui/main.qml").is_file():
            raise ValidationError(f"task switcher {theme_id} main QML is missing")


def validate_aurorae(version: str) -> None:
    for theme_id in (THEME_ID, THEME_OBSIDIAN_ID):
        theme = ROOT / f"aurorae/{theme_id}"
        metadata = load_colors(theme / "metadata.desktop")
        entry = metadata["Desktop Entry"]
        if entry.get("x-kde-plugininfo-name") != theme_id:
            raise ValidationError(f"Aurorae plugin ID does not match its directory ({theme_id})")
        if entry.get("x-kde-plugininfo-version") != version:
            raise ValidationError(f"Aurorae version does not match VERSION ({theme_id})")
        meta_json = load_json(theme / "metadata.json")
        if not isinstance(meta_json, dict) or meta_json.get("KPackageStructure") != "KWin/Decoration":
            raise ValidationError(f"Aurorae metadata.json must declare KWin/Decoration ({theme_id})")
        kplugin = meta_json.get("KPlugin")
        if not isinstance(kplugin, dict) or kplugin.get("Id") != theme_id or kplugin.get("Version") != version:
            raise ValidationError(f"Aurorae metadata.json identity or version mismatch ({theme_id})")
        rc = theme / f"{theme_id}rc"
        settings = load_colors(rc)
        general = settings["General"]
        if general.get("rightbuttons") != "IAX":
            raise ValidationError(f"Aurorae {theme_id} must configure minimize, maximize/restore, and close buttons")
        shadow_val = general.get("shadow", "").lower()
        if shadow_val == "false":
            layout = settings["Layout"]
            for key in ("paddingtop", "paddingbottom", "paddingleft", "paddingright"):
                if key in layout and int(layout[key]) != 0:
                    raise ValidationError(f"Aurorae {theme_id} {key} must be 0 or omitted when shadow is disabled")
        elif shadow_val == "true":
            layout = settings["Layout"]
            for key in ("paddingtop", "paddingbottom", "paddingleft", "paddingright"):
                try:
                    padding = int(layout[key])
                except (KeyError, TypeError, ValueError) as error:
                    raise ValidationError(f"Aurorae {theme_id} is missing a valid {key} shadow padding") from error
                if not 1 <= padding <= 64:
                    raise ValidationError(f"Aurorae {theme_id} {key} must be between 1 and 64 pixels")
        else:
            raise ValidationError(f"Aurorae {theme_id} must explicitly configure Shadow=false or Shadow=true")
        unsupported_shadow_keys = sorted(
            key for key in general
            if key.startswith("activeshadow") or key.startswith("inactiveshadow")
        )
        if unsupported_shadow_keys:
            raise ValidationError(
                f"Aurorae {theme_id} uses unsupported shadow keys: " + ", ".join(unsupported_shadow_keys)
            )
        decoration_ids = svg_ids(theme / "decoration.svg")
        for prefix in ("decoration", "decoration-inactive", "decoration-maximized"):
            if not {f"{prefix}-{position}" for position in POSITIONS}.issubset(decoration_ids):
                raise ValidationError(f"Aurorae {theme_id} has an incomplete {prefix} frame")
        states = {
            "active",
            "inactive",
            "hover",
            "hover-inactive",
            "pressed",
            "pressed-inactive",
            "deactivated",
            "deactivated-inactive",
        }
        for name in ("menu", "close", "minimize", "maximize", "restore"):
            svg_path = theme / f"{name}.svg"
            if not {f"{state}-center" for state in states}.issubset(svg_ids(svg_path)):
                raise ValidationError(f"Aurorae {theme_id} {name}.svg has incomplete button states")
        for svg_path in sorted(theme.glob("*.svg")):
            svgz_path = svg_path.with_suffix(".svgz")
            try:
                compressed = gzip.decompress(svgz_path.read_bytes())
            except (OSError, gzip.BadGzipFile) as error:
                raise ValidationError(f"invalid compressed Aurorae asset {theme_id}/{svgz_path.name}: {error}") from error
            if compressed != svg_path.read_bytes():
                raise ValidationError(f"compressed Aurorae asset differs from {theme_id}/{svg_path.name}")


def validate_icons() -> None:
    theme = ROOT / "icons/NoxForge"
    artwork = load_json(ROOT / "design/artwork-contract.json")
    if not isinstance(artwork, dict):
        raise ValidationError("artwork contract is invalid")
    fixture = artwork.get("runtimeIconFixture")
    if not isinstance(fixture, dict):
        raise ValidationError("runtime icon fixture is missing")
    index = load_colors(theme / "index.theme")
    inherited = index["Icon Theme"].get("inherits", "").split(",")
    if inherited != ["breeze-dark", "breeze", "hicolor"]:
        raise ValidationError("icon theme must use the verified Fedora KDE overlay fallback chain")
    valid_contexts = {
        "Actions", "Animations", "Applications", "Categories", "Devices", "Emblems",
        "Emotes", "International", "MimeTypes", "Places", "Status",
    }
    for directory in index["Icon Theme"].get("directories", "").split(","):
        if index[directory].get("context") not in valid_contexts:
            raise ValidationError(f"icon directory {directory} has an invalid Context")
    expected_categories = {"actions", "animations", "applets", "apps", "categories", "devices", "emblems", "mimetypes", "places", "preferences", "status"}
    icons = list((theme / "scalable").glob("*/*.svg"))
    if len(icons) < 120:
        raise ValidationError(f"system icon coverage requires at least 120 SVGs, found {len(icons)}")
    if {path.parent.name for path in icons} != expected_categories:
        raise ValidationError("system icon categories are incomplete")
    coverage = load_json(theme / "coverage.json")
    if not isinstance(coverage, dict) or coverage.get("schemaVersion") != 3 or coverage.get("iconCount") != len(icons):
        raise ValidationError("icon coverage manifest does not match generated files")
    if coverage.get("opticalSizes") != [16, 22, 32, 48, 64] or not isinstance(coverage.get("aliases"), dict):
        raise ValidationError("icon optical-size or alias coverage is incomplete")
    edge_polish = load_json(ROOT / "design/edge-polish-contract.json")
    if not isinstance(edge_polish, dict) or edge_polish.get("schemaVersion") != 1:
        raise ValidationError("edge-polish contract is invalid")
    priority = coverage.get("phase6Priority")
    review_sizes = coverage.get("phase6ReviewSizes")
    if priority != edge_polish.get("icons", {}).get("priority") or review_sizes != [16, 22, 24, 32, 48]:
        raise ValidationError("icon priority ranking or review sizes drifted")
    duplicate_allowlist = coverage.get("duplicateAllowlist")
    if not isinstance(duplicate_allowlist, list):
        raise ValidationError("icon duplicate allowlist is missing")
    optical_count = 0
    for size in (16, 22, 32, 48, 64):
        optical = list((theme / f"{size}x{size}").glob("*/*.svg"))
        if any(path.is_symlink() for path in optical):
            raise ValidationError("optical icons must be physical files")
        if size in (16, 22):
            sprite = theme / f"{size}x{size}/animations/process-working.svg"
            if not sprite.is_file():
                raise ValidationError(f"missing animation sprite sheet: {sprite.relative_to(ROOT)}")
            sprite_root = ET.parse(sprite).getroot()
            if sprite_root.get("viewBox") != f"0 0 {size} {size * 16}":
                raise ValidationError(f"animation sprite {sprite.name} has invalid viewBox")
        optical_count += len(optical)
    if optical_count != coverage.get("opticalCount"):
        raise ValidationError("icon optical manifest does not match generated files")
    required_fixture = sorted(fixture.get("required", []))
    if not required_fixture or coverage.get("runtimeFixture") != required_fixture:
        raise ValidationError("icon coverage does not bind the fixed runtime fixture")
    generated = {path.relative_to(theme / "scalable").as_posix() for path in icons}
    if not set(required_fixture).issubset(generated):
        raise ValidationError("fixed KDE/Plasma/System Settings runtime fixture is incomplete")
    distinct_pairs = (
        ("actions/go-next.svg", "actions/go-previous.svg"),
        ("actions/media-playback-start.svg", "actions/media-playback-pause.svg"),
        ("actions/media-playback-pause.svg", "actions/media-playback-stop.svg"),
        ("status/audio-volume-high.svg", "status/audio-volume-muted.svg"),
        ("status/battery-good.svg", "status/battery-charging.svg"),
        ("status/network-wireless.svg", "status/network-wireless-disconnected.svg"),
    )
    for first, second in distinct_pairs:
        if (theme / "scalable" / first).read_bytes() == (theme / "scalable" / second).read_bytes():
            raise ValidationError(f"semantic icon states must differ: {first}, {second}")
    groups: dict[bytes, list[str]] = {}
    for path in icons:
        digest = hashlib.sha256(path.read_bytes()).digest()
        groups.setdefault(digest, []).append(path.relative_to(theme / "scalable").as_posix())
    actual_duplicates = sorted(sorted(group) for group in groups.values() if len(group) > 1)
    if actual_duplicates != sorted(duplicate_allowlist):
        raise ValidationError("icon duplicates differ from the explicit semantic allowlist")
    for path in icons:
        root = ET.parse(path).getroot()
        if root.get("viewBox") != "0 0 24 24":
            raise ValidationError(f"icon {path.name} must use the 24px design grid")
        forbidden = [element for element in root.iter() if element.tag.rsplit("}", 1)[-1] in {"image", "text"}]
        if forbidden:
            raise ValidationError(f"icon {path.name} embeds raster data or text")


def validate_cursors() -> None:
    theme = ROOT / "cursors/NoxForge-Cursors"
    index = load_colors(theme / "index.theme")
    if index["Icon Theme"].get("name") != "NoxForge":
        raise ValidationError("cursor theme display name must be NoxForge")
    cursors = sorted((theme / "cursors").iterdir())
    if len(cursors) < 90 or any(not path.is_file() or path.is_symlink() for path in cursors):
        raise ValidationError("cursor theme requires at least 90 physical cursor files")
    expected_sizes = {24, 32, 36, 48, 64}
    cursor_counts: dict[str, int] = {}
    for path in cursors:
        data = path.read_bytes()
        if len(data) < 52:
            raise ValidationError(f"cursor {path.name} is truncated")
        magic, header, version, count = struct.unpack("<4I", data[:16])
        if magic != 0x72756358 or header != 16 or version != 0x00010000:
            raise ValidationError(f"cursor {path.name} has an invalid Xcursor header")
        sizes = {struct.unpack("<3I", data[16 + offset * 12 : 28 + offset * 12])[1] for offset in range(count)}
        if sizes != expected_sizes:
            raise ValidationError(f"cursor {path.name} lacks required sizes")
        cursor_counts[path.name] = count
    coverage = load_json(theme / "coverage.json")
    if not isinstance(coverage, dict) or coverage.get("schemaVersion") not in (3, 4) or coverage.get("sizes") != [24, 32, 36, 48, 64]:
        raise ValidationError("cursor coverage manifest is invalid")
    scalable_dir = theme / "cursors_scalable"
    if not scalable_dir.is_dir():
        raise ValidationError("cursor theme is missing Plasma 6 cursors_scalable directory")
    for path in cursors:
        meta_path = scalable_dir / path.name / "metadata.json"
        if not meta_path.is_file() or meta_path.is_symlink():
            raise ValidationError(f"cursors_scalable/{path.name} missing metadata.json")
    hotspots = coverage.get("hotspots")
    if not isinstance(hotspots, dict):
        raise ValidationError("cursor hotspot manifest is missing")
    animations = coverage.get("animations")
    if not isinstance(animations, dict):
        raise ValidationError("cursor animation manifest is missing")
    for name in ("wait", "progress"):
        if cursor_counts.get(name) != 12 * len(expected_sizes) or animations.get(name) != {"delayMs": 80, "frames": 12}:
            raise ValidationError(f"cursor {name} must contain 12 frames at each size")
        data = (theme / "cursors" / name).read_bytes()
        _, _, _, count = struct.unpack("<4I", data[:16])
        for offset in range(count):
            position = struct.unpack("<3I", data[16 + offset * 12 : 28 + offset * 12])[2]
            if struct.unpack("<9I", data[position : position + 36])[8] != 80:
                raise ValidationError(f"cursor {name} contains a frame with the wrong delay")
    canonical = coverage.get("canonical")
    if not isinstance(canonical, list):
        raise ValidationError("cursor canonical manifest is invalid")
    source_files = [theme / "source" / f"{name}.svg" for name in canonical]
    if any(not path.is_file() for path in source_files):
        raise ValidationError("editable cursor SVG sources are incomplete")
    if len({hashlib.sha256(path.read_bytes()).digest() for path in source_files}) != len(source_files):
        raise ValidationError("editable cursor sources must represent distinct canonical glyphs")
    for name in canonical:
        data = (theme / "cursors" / name).read_bytes()
        _, _, _, count = struct.unpack("<4I", data[:16])
        declared = hotspots.get(name)
        if not isinstance(declared, dict):
            raise ValidationError(f"cursor {name} has no declared hotspots")
        observed: dict[str, list[int]] = {}
        for offset in range(count):
            position = struct.unpack("<3I", data[16 + offset * 12 : 28 + offset * 12])[2]
            _, _, size, _, _, _, xhot, yhot, _ = struct.unpack("<9I", data[position : position + 36])
            observed[str(size)] = [xhot, yhot]
            if xhot >= size or yhot >= size:
                raise ValidationError(f"cursor {name} hotspot lies outside its physical image")
        if observed != declared:
            raise ValidationError(f"cursor {name} hotspots differ from the coverage manifest")


def validate_sounds() -> None:
    theme = ROOT / "sounds/NoxForge"
    index = load_colors(theme / "index.theme")
    if index["Sound Theme"].get("name") != "NoxForge" or index["Sound Theme"].get("directories") != "stereo":
        raise ValidationError("sound theme index is invalid")
    sounds = sorted((theme / "stereo").glob("*.oga"))
    coverage = load_json(theme / "coverage.json")
    if (
        not isinstance(coverage, dict)
        or coverage.get("schemaVersion") != 2
        or not isinstance(coverage.get("events"), dict)
        or not isinstance(coverage.get("sources"), dict)
    ):
        raise ValidationError("sound coverage manifest is invalid")
    if len(sounds) != len(coverage["events"]) or len(sounds) < 30:
        raise ValidationError("sound event coverage does not match encoded files")
    for path in sounds:
        if path.read_bytes()[:4] != b"OggS":
            raise ValidationError(f"sound {path.name} is not an Ogg stream")
    sources = sorted((theme / "source").glob("*.wav"))
    if len(sources) < 10 or any(path.read_bytes()[:4] != b"RIFF" for path in sources):
        raise ValidationError("editable WAV sound sources are incomplete")
    normalization = coverage.get("normalization")
    if not isinstance(normalization, dict):
        raise ValidationError("sound loudness normalization contract is missing")
    tolerance = normalization.get("toleranceDb")
    if not isinstance(tolerance, (int, float)):
        raise ValidationError("sound loudness tolerance is invalid")
    measured_signatures: set[tuple[int, tuple[float, ...]]] = set()
    for path in sources:
        name = path.stem
        details = coverage["sources"].get(name)
        if not isinstance(details, dict):
            raise ValidationError(f"sound source metrics are missing: {name}")
        target = (
            normalization["alarmTargetRmsDbfs"]
            if name in {"alarm", "incoming-call"}
            else normalization["targetRmsDbfs"]
        )
        if abs(details.get("rmsDbfs", 999) - target) > tolerance:
            raise ValidationError(f"sound {name} is outside its RMS loudness target")
        if details.get("peakDbfs", 999) > normalization["peakCeilingDbfs"] + 0.01:
            raise ValidationError(f"sound {name} exceeds its peak ceiling")
        with wave.open(str(path), "rb") as handle:
            frames = handle.readframes(handle.getnframes())
            if handle.getframerate() != coverage["sampleRate"] or handle.getnchannels() != 1:
                raise ValidationError(f"sound {name} source format is invalid")
        samples = struct.unpack(f"<{len(frames) // 2}h", frames)
        rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples)) / 32767
        measured_dbfs = 20 * math.log10(rms)
        if abs(measured_dbfs - details["rmsDbfs"]) > 0.01:
            raise ValidationError(f"sound {name} measured loudness differs from its manifest")
        signature = (details.get("durationMs"), tuple(details.get("frequenciesHz", [])))
        if signature in measured_signatures:
            raise ValidationError(f"sound {name} loses semantic distinction in duration and pitch")
        measured_signatures.add(signature)


def validate_sddm(version: str) -> None:
    for theme_id in ("NoxForge", "NoxForgeObsidian"):
        theme = ROOT / f"sddm/{theme_id}"
        metadata = load_colors(theme / "metadata.desktop")
        entry = metadata["SddmGreeterTheme"]
        if entry.get("theme-id") != theme_id or entry.get("version") != version or entry.get("qtversion") != "6":
            raise ValidationError(f"SDDM {theme_id} metadata identity, version, or Qt contract is invalid")
        qml = (theme / "Main.qml").read_text(encoding="utf-8")
        for required in ("userModel", "sessionModel", "keyboard.layouts", "sddm.login", "onLoginFailed", 'qsTr("Username")', 'qsTr("Password")', "Accessible.name"):
            if required not in qml:
                raise ValidationError(f"SDDM {theme_id} theme lacks required flow: {required}")
        if re.search(r"breeze|plasma5", qml, re.IGNORECASE):
            raise ValidationError(f"SDDM {theme_id} theme must not import Breeze or Plasma 5 components")
        if png_dimensions(theme / "background.png") != (2560, 1440):
            raise ValidationError(f"SDDM {theme_id} background must be 2560x1440")
        if png_dimensions(theme / "preview.png") != (960, 540):
            raise ValidationError(f"SDDM {theme_id} preview must be 960x540")


def validate_wallpaper(version: str) -> None:
    package = ROOT / "wallpapers/NoxForge"
    contract = load_json(ROOT / "design/artwork-contract.json")
    if not isinstance(contract, dict) or contract.get("schemaVersion") != 2:
        raise ValidationError("artwork contract must use schema version 2")
    metadata = load_json(package / "metadata.json")
    if not isinstance(metadata, dict) or not isinstance(metadata.get("KPlugin"), dict):
        raise ValidationError("wallpaper metadata requires a KPlugin object")
    plugin = metadata["KPlugin"]
    if plugin.get("Id") != "NoxForge" or plugin.get("Version") != version or plugin.get("License") != "MIT":
        raise ValidationError("wallpaper metadata identity, version, or license mismatch")
    compositions = contract.get("wallpapers")
    if not isinstance(compositions, dict) or set(compositions) != {"16:9", "ultrawide"}:
        raise ValidationError("wallpaper contract requires separate 16:9 and ultrawide compositions")
    sources = [ROOT / details["source"] for details in compositions.values()]
    if len({path.read_bytes() for path in sources}) != 2:
        raise ValidationError("16:9 and ultrawide wallpaper sources must be independent compositions")
    expected_viewboxes = {"16:9": "0 0 2560 1440", "ultrawide": "0 0 3440 1440"}
    for name, details in compositions.items():
        source = ET.parse(ROOT / details["source"]).getroot()
        if source.get("viewBox") != expected_viewboxes[name]:
            raise ValidationError(f"editable {name} wallpaper source has the wrong viewBox")
        if details.get("original") is not True or details.get("editable") is not True:
            raise ValidationError(f"{name} wallpaper lacks original/editable provenance")
        quiet = details.get("quietWorkspace")
        width, height = map(int, expected_viewboxes[name].split()[2:])
        if (
            not isinstance(quiet, dict)
            or set(quiet) != {"x", "y", "width", "height"}
            or quiet["x"] < 1000
            or quiet["width"] < 1200
            or quiet["x"] + quiet["width"] > width
            or quiet["y"] + quiet["height"] > height
        ):
            raise ValidationError(f"{name} wallpaper quiet workspace is invalid")
        for output in details.get("outputs", []):
            output_width, output_height = map(int, output.split("x"))
            path = package / f"contents/images/{output}.png"
            if png_dimensions(path) != (output_width, output_height):
                raise ValidationError(f"wallpaper output must be exactly {output}")
            ihdr = path.read_bytes()[16:29]
            if ihdr[9] == 3:
                raise ValidationError(f"wallpaper output must be PNG24 (not indexed PNG8): {output}")
            dark_path = package / f"contents/images_dark/{output}.png"
            if png_dimensions(dark_path) != (output_width, output_height):
                raise ValidationError(f"wallpaper images_dark output missing or wrong size: {output}")
    brand = contract.get("brand")
    if (
        not isinstance(brand, dict)
        or brand.get("opticalSizes") != [16, 24, 48, 128, 512]
        or brand.get("viewBox") != "0 0 192 144"
        or brand.get("lockupViewBox") != "0 0 600 144"
        or brand.get("original") is not True
        or brand.get("editable") is not True
    ):
        raise ValidationError("Kinetic Precision brand contract is invalid")
    semantic = ET.parse(ROOT / brand["source"]).getroot()
    monochrome = ET.parse(ROOT / brand["monochromeSource"]).getroot()
    lockup = ET.parse(ROOT / brand["lockupSource"]).getroot()
    namespace = "{http://www.w3.org/2000/svg}"
    if (
        semantic.get("viewBox") != brand["viewBox"]
        or monochrome.get("viewBox") != brand["viewBox"]
        or lockup.get("viewBox") != brand["lockupViewBox"]
        or semantic.find(f".//{namespace}path").get("d")
        != monochrome.find(f".//{namespace}path").get("d")
        or lockup.findall(f".//{namespace}text")
    ):
        raise ValidationError("Kinetic Precision brand masters are inconsistent")
    for kind, paths in brand.get("physicalCopies", {}).items():
        source_path = ROOT / (
            brand["source"] if kind == "mark" else brand["lockupSource"]
        )
        if any((ROOT / path).read_bytes() != source_path.read_bytes() for path in paths):
            raise ValidationError(f"physical {kind} copies differ from their master")
    derived = contract.get("derivedArtwork")
    expected_derived = {
        "sessionBackground": "sddm/NoxForge/background.png",
        "sddmPreview": "sddm/NoxForge/preview.png",
        "globalThemeTile": f"look-and-feel/{THEME_ID}/contents/previews/preview.png",
        "globalThemePreview": (
            f"look-and-feel/{THEME_ID}/contents/previews/fullscreenpreview.png"
        ),
        "readmeHero": "wallpapers/NoxForge/contents/images/2560x1440.png",
    }
    if derived != expected_derived or any(
        not (ROOT / relative).is_file() for relative in expected_derived.values()
    ):
        raise ValidationError("Kinetic Precision derived artwork contract is invalid")


def validate_qml_variants() -> None:
    manifest_path = ROOT / "design/qml-variants.json"
    if not manifest_path.exists():
        raise ValidationError("missing design/qml-variants.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    targets = manifest.get("targets", [])
    if not targets:
        raise ValidationError("design/qml-variants.json defines no targets")
    for entry in targets:
        source_rel = entry.get("source", "")
        outputs = entry.get("outputs", [])
        source_path = ROOT / source_rel
        if not source_path.exists():
            raise ValidationError(f"missing canonical QML source: {source_rel}")
        content = source_path.read_text(encoding="utf-8")
        header = f"// GENERATED from {source_rel} — do not edit directly\n"
        expected = content if content.startswith(header) else header + content
        for target_rel in outputs:
            target_path = ROOT / target_rel
            if not target_path.exists():
                raise ValidationError(f"missing variant target: {target_rel}")
            if target_path.read_text(encoding="utf-8") != expected:
                raise ValidationError(f"variant out of sync with {source_rel}: {target_rel}")
