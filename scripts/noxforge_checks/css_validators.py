"""Zero-Hotfix CSS & KF6Svg contract validators for GTK 3/4, Plasma Union, and SVG/SVGZ parity."""

from __future__ import annotations

import gzip
import re

from .common import ROOT, ValidationError

_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_IMPORT_RE = re.compile(r'@import\s+(?:url\(\s*)?["\']([^"\']+)["\']\s*\)?\s*;')
_DEFINE_COLOR_RE = re.compile(r"@define-color\s+([A-Za-z0-9_-]+)\s+([^;]+);")
_CURRENT_SCHEME_RE = re.compile(
    r'<style\b[^>]*id=["\']current-color-scheme["\'][^>]*>(.*?)</style>',
    re.DOTALL,
)
_FORBIDDEN_IN_CURRENT_SCHEME = (
    ".ColorScheme-Raised",
    ".ColorScheme-Sunken",
    ".ColorScheme-Hover",
    ".ColorScheme-Pressed",
    ".NoxForge-",
)


def _strip_css_comments(text: str) -> str:
    return _BLOCK_COMMENT_RE.sub("", text)


def _check_balanced_braces(text: str, label: str) -> None:
    stripped = _strip_css_comments(text)
    depth = 0
    for ch in stripped:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                raise ValidationError(f"Unmatched closing brace in {label}")
    if depth != 0:
        raise ValidationError(f"Unclosed CSS block in {label} (depth={depth})")


def validate_gtk_css_contracts() -> None:
    """Validate GTK 3.0 and GTK 4.0 generated stylesheets for syntax and valid selectors."""
    gtk_files = [
        ROOT / "themes/NoxForge/gtk-3.0/gtk.css",
        ROOT / "themes/NoxForge/gtk-4.0/gtk.css",
        ROOT / "themes/NoxForgeObsidian/gtk-3.0/gtk.css",
        ROOT / "themes/NoxForgeObsidian/gtk-4.0/gtk.css",
    ]
    for path in gtk_files:
        if not path.is_file():
            raise ValidationError(f"Missing GTK stylesheet: {path.relative_to(ROOT)}")
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT).as_posix()
        _check_balanced_braces(text, rel)
        defines = {m.group(1) for m in _DEFINE_COLOR_RE.finditer(text)}
        required_vars = {"accent_color", "accent_bg_color", "accent_fg_color", "theme_selected_bg_color"}
        missing_vars = required_vars - defines
        if missing_vars:
            raise ValidationError(f"{rel} missing required @define-color variables: {sorted(missing_vars)}")
        if "::selection" in text:
            raise ValidationError(f"{rel} contains invalid web-only ::selection pseudo-element (use selection)")
        if ":dir(rtl)" not in text:
            raise ValidationError(f"{rel} is missing :dir(rtl) indicator rail rules")
        stripped = _strip_css_comments(text)
        if path.parent.name == "gtk-4.0":
            if "prefers-reduced-motion" not in stripped:
                raise ValidationError(f"{rel} is missing GTK 4 @media (prefers-reduced-motion: reduce) guard")
            non_define_lines = "\n".join(
                ln for ln in stripped.splitlines() if not ln.strip().startswith("@define-color")
            )
            if re.search(r"#[0-9A-Fa-f]{6,8}\b", non_define_lines):
                raise ValidationError(
                    f"{rel} contains hard-coded hex color literal outside @define-color declarations"
                )
        # Verify @import statements precede style rules if present.
        seen_rule = False
        for line in stripped.splitlines():
            s = line.strip()
            if not s or s.startswith("@define-color"):
                continue
            if s.startswith("@import"):
                if seen_rule:
                    raise ValidationError(f"{rel} has @import after style rules")
            elif "{" in s:
                seen_rule = True


_VAR_DEF_RE = re.compile(r"(--[A-Za-z0-9_-]+)\s*:")
_VAR_USE_RE = re.compile(r"var\(\s*(--[A-Za-z0-9_-]+)\s*(?:,[^)]+)?\)")


def validate_union_css_contracts() -> None:
    """Validate Plasma 6.8.4 Union CSS 16-module, SVG mask, and RTL contracts."""
    import json
    import defusedxml.ElementTree as ET

    expected_modules = (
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
    )
    expected_images = ("checkmark.svg", "indeterminate.svg", "radio.svg")
    union_root = ROOT / "union/styles"

    defined_vars_by_style: dict[str, set[str]] = {}
    for style_id in ("noxforge", "noxforge-obsidian"):
        base_meta_path = union_root / style_id / "metadata.json"
        if not base_meta_path.is_file():
            raise ValidationError(f"Missing Union metadata: {base_meta_path.relative_to(ROOT)}")
        base_meta = json.loads(base_meta_path.read_text(encoding="utf-8"))
        if (
            base_meta.get("input-type") != "css"
            or base_meta.get("input-version") != 1
            or not base_meta.get("name")
            or not base_meta.get("version")
        ):
            raise ValidationError(f"Invalid Union base metadata in {style_id}")
        style_dir = union_root / style_id / "contents/css"
        style_css = style_dir / "style.css"
        if not style_css.is_file():
            raise ValidationError(f"Missing Union style entrypoint: {style_css.relative_to(ROOT)}")
        actual_css = sorted(p.name for p in style_dir.glob("*.css"))
        if set(expected_modules) != set(actual_css):
            raise ValidationError(
                f"{style_id} Union CSS module mismatch: missing={sorted(set(expected_modules) - set(actual_css))}, "
                f"extra={sorted(set(actual_css) - set(expected_modules))}"
            )
        style_text = _strip_css_comments(style_css.read_text(encoding="utf-8"))
        imported_names = [m.group(1) for m in _IMPORT_RE.finditer(style_text)]
        for mod in expected_modules:
            if mod != "style.css" and mod not in imported_names:
                raise ValidationError(f"{style_id}/contents/css/style.css does not import {mod}")

        defined_vars: set[str] = set()
        used_vars: list[tuple[str, str]] = []
        for css_file in sorted(style_dir.glob("*.css")):
            text = css_file.read_text(encoding="utf-8")
            rel = css_file.relative_to(ROOT).as_posix()
            _check_balanced_braces(text, rel)
            stripped = _strip_css_comments(text)
            if re.search(r"\btransition\s*:", stripped):
                raise ValidationError(f"Unsupported Plasma 6.8.4 Union CSS property 'transition' in {rel}")
            if re.search(r"\bbackground-image-mask-color\s*:", stripped):
                raise ValidationError(f"Unsupported Plasma 6.8.4 Union CSS property 'background-image-mask-color' in {rel}")
            if re.search(r"\bborder-radius\s*:[^;]*%", stripped):
                raise ValidationError(f"Unsupported percentage border-radius in Plasma 6.8.4 Union CSS ({rel}; use px)")
            for match in _IMPORT_RE.finditer(stripped):
                target = (css_file.parent / match.group(1)).resolve()
                if not target.is_file():
                    raise ValidationError(f"Broken Union @import {match.group(1)!r} in {rel}")
            defined_vars.update(m.group(1) for m in _VAR_DEF_RE.finditer(stripped))
            for m in _VAR_USE_RE.finditer(stripped):
                used_vars.append((rel, m.group(1)))

        unresolved = sorted({var for _, var in used_vars if var not in defined_vars})
        if unresolved:
            raise ValidationError(f"Unresolved Union CSS custom properties in {style_id}: {unresolved}")
        defined_vars_by_style[style_id] = defined_vars

        vars_css = (style_dir / "variables.css").read_text(encoding="utf-8")
        if 'custom-color("kcolorscheme"' not in vars_css:
            raise ValidationError(f"{style_id}/contents/css/variables.css missing kcolorscheme binding")

        images_dir = union_root / style_id / "contents/images"
        check_css_text = (style_dir / "check.css").read_text(encoding="utf-8")
        for img_name in expected_images:
            img_path = images_dir / img_name
            if not img_path.is_file():
                raise ValidationError(f"Missing Union vector mask: {img_path.relative_to(ROOT)}")
            if f"../images/{img_name}" not in check_css_text:
                raise ValidationError(
                    f"{style_id}/contents/css/check.css does not bind vector mask ../images/{img_name}"
                )
            img_text = img_path.read_text(encoding="utf-8")
            if "filter=" in img_text:
                raise ValidationError(f"Forbidden SVG filter in {img_path.relative_to(ROOT)}")
            try:
                ET.fromstring(img_text)
            except Exception as error:
                raise ValidationError(f"Invalid SVG in {img_path.relative_to(ROOT)}: {error}") from error

    for rtl_id, base_id in (("noxforge-rtl", "noxforge"), ("noxforge-obsidian-rtl", "noxforge-obsidian")):
        rtl_dir = union_root / rtl_id
        meta_path = rtl_dir / "metadata.json"
        if not meta_path.is_file():
            raise ValidationError(f"Missing Union RTL metadata: {meta_path.relative_to(ROOT)}")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("hidden") is not True or meta.get("input-type") != "css":
            raise ValidationError(f"Invalid Union RTL metadata in {rtl_id}")
        rtl_defined = set(defined_vars_by_style[base_id])
        rtl_used: list[tuple[str, str]] = []
        for css_name in ("style.css", "overrides.css"):
            css_path = rtl_dir / "contents/css" / css_name
            if not css_path.is_file():
                raise ValidationError(f"Missing Union RTL CSS: {css_path.relative_to(ROOT)}")
            text = css_path.read_text(encoding="utf-8")
            rel = css_path.relative_to(ROOT).as_posix()
            _check_balanced_braces(text, rel)
            stripped = _strip_css_comments(text)
            if re.search(r"\btransition\s*:", stripped):
                raise ValidationError(f"Unsupported Plasma 6.8.4 Union CSS property 'transition' in {rel}")
            if re.search(r"\bbackground-image-mask-color\s*:", stripped):
                raise ValidationError(f"Unsupported Plasma 6.8.4 Union CSS property 'background-image-mask-color' in {rel}")
            if re.search(r"\bborder-radius\s*:[^;]*%", stripped):
                raise ValidationError(f"Unsupported percentage border-radius in Plasma 6.8.4 Union CSS ({rel}; use px)")
            for match in _IMPORT_RE.finditer(stripped):
                target = (css_path.parent / match.group(1)).resolve()
                if not target.is_file():
                    raise ValidationError(f"Broken Union RTL @import {match.group(1)!r} in {rel}")
            rtl_defined.update(m.group(1) for m in _VAR_DEF_RE.finditer(stripped))
            for m in _VAR_USE_RE.finditer(stripped):
                rtl_used.append((rel, m.group(1)))
        rtl_unresolved = sorted({var for _, var in rtl_used if var not in rtl_defined})
        if rtl_unresolved:
            raise ValidationError(f"Unresolved Union RTL CSS custom properties in {rtl_id}: {rtl_unresolved}")
        rtl_style = (rtl_dir / "contents/css/style.css").read_text(encoding="utf-8")
        if f'../../../{base_id}/contents/css/style.css' not in rtl_style:
            raise ValidationError(f"{rtl_id}/contents/css/style.css must import {base_id}")
        rtl_overrides = _strip_css_comments((rtl_dir / "contents/css/overrides.css").read_text(encoding="utf-8"))
        for msg_type in ("positive", "warning", "error"):
            block_match = re.search(
                rf'&\[type="{msg_type}"\]\s*\{{(.*?)\n    \}}',
                rtl_overrides,
                re.DOTALL,
            )
            if not block_match or '&[position="header"]' not in block_match.group(1) or '&[position="footer"]' not in block_match.group(1):
                raise ValidationError(
                    f"{rtl_id}/contents/css/overrides.css must preserve borderless header/footer inlinemessage for type={msg_type}"
                )


def validate_kf6svg_and_svgz_contracts() -> None:
    """Guard against KF6Svg custom-style stripping and .svg/.svgz decompression drift."""
    checked_roots = [
        ROOT / "aurorae",
        ROOT / "plasma/desktoptheme",
    ]
    for base in checked_roots:
        if not base.is_dir():
            continue
        for svg_path in sorted(base.rglob("*.svg")):
            text = svg_path.read_text(encoding="utf-8")
            rel = svg_path.relative_to(ROOT).as_posix()
            for match in _CURRENT_SCHEME_RE.finditer(text):
                block = match.group(1)
                for forbidden in _FORBIDDEN_IN_CURRENT_SCHEME:
                    if forbidden in block:
                        raise ValidationError(
                            f"KF6Svg violation in {rel}: {forbidden!r} must live outside id='current-color-scheme'"
                        )
            svgz_path = svg_path.with_suffix(".svgz")
            if svgz_path.is_file():
                try:
                    decompressed = gzip.decompress(svgz_path.read_bytes()).decode("utf-8")
                except Exception as error:
                    raise ValidationError(f"Invalid gzip payload in {svgz_path.relative_to(ROOT)}: {error}") from error
                if decompressed != text:
                    raise ValidationError(
                        f"SVG/SVGZ parity drift: {svgz_path.relative_to(ROOT)} does not match {rel}"
                    )


def validate_css_and_svg_guards() -> None:
    validate_gtk_css_contracts()
    validate_union_css_contracts()
    validate_kf6svg_and_svgz_contracts()
