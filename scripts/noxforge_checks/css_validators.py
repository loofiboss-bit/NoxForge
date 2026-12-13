"""Zero-Hotfix CSS & KF6Svg contract validators for GTK 3/4, Plasma Union, and SVG/SVGZ parity."""

from __future__ import annotations

import gzip
import re
from pathlib import Path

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
        # Verify @import statements precede style rules if present.
        stripped = _strip_css_comments(text)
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


def validate_union_css_contracts() -> None:
    """Validate Plasma 6.8 Union CSS styles for syntax, @import resolution, and kcolorscheme bindings."""
    union_root = ROOT / "union/styles"
    for style_id in ("noxforge", "noxforge-obsidian"):
        style_dir = union_root / style_id / "contents/css"
        style_css = style_dir / "style.css"
        if not style_css.is_file():
            raise ValidationError(f"Missing Union style entrypoint: {style_css.relative_to(ROOT)}")
        for css_file in sorted(style_dir.glob("*.css")):
            text = css_file.read_text(encoding="utf-8")
            rel = css_file.relative_to(ROOT).as_posix()
            _check_balanced_braces(text, rel)
            for match in _IMPORT_RE.finditer(_strip_css_comments(text)):
                target = (css_file.parent / match.group(1)).resolve()
                if not target.is_file():
                    raise ValidationError(f"Broken Union @import {match.group(1)!r} in {rel}")
        vars_css = (style_dir / "variables.css").read_text(encoding="utf-8")
        if 'custom-color("kcolorscheme"' not in vars_css:
            raise ValidationError(f"{style_id}/contents/css/variables.css missing kcolorscheme binding")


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
