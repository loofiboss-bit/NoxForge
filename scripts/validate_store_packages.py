#!/usr/bin/env python3
"""Validate NoxForge Store and portable archives against the release manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
from pathlib import Path, PurePosixPath

try:
    from .build_store_packages import PACKAGE_KEYS, artifact_filename, load_manifest, release_version
except ImportError:
    from build_store_packages import PACKAGE_KEYS, artifact_filename, load_manifest, release_version

ROOT = Path(__file__).resolve().parents[1]


def _safe_name(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or ".." in path.parts or "" in path.parts:
        raise ValueError(f"unsafe archive path: {name!r}")
    return path


def _members(archive: Path) -> list[tarfile.TarInfo]:
    with tarfile.open(archive, "r:*", errorlevel=2) as handle:
        members = handle.getmembers()
    for member in members:
        _safe_name(member.name)
        if member.issym() or member.islnk():
            raise ValueError(f"links are not allowed: {member.name}")
        if member.ischr() or member.isblk() or member.isfifo() or member.isdev():
            raise ValueError(f"special files are not allowed: {member.name}")
        if member.pax_headers or member.uname or member.gname or member.uid != 0 or member.gid != 0 or member.mtime != 0:
            raise ValueError(f"non-canonical metadata: {member.name}")
    return members


def _prefixes(package: str) -> tuple[str, ...]:
    if package == "portable":
        return (
            "VERSION",
            "manifest.json",
            "bin/",
            "scripts/",
            "components/",
        )
    if package in {"global-theme", "global-theme-obsidian", "plasma-style", "plasma-style-obsidian", "kwin-switcher"}:
        if package in {"global-theme", "global-theme-obsidian"}:
            return ("metadata.json", "manifest.json", "contents/")
        if package == "kwin-switcher":
            return ("metadata.json", "contents/")
        return ("metadata.json", "colors", "plasmarc", "dialogs/", "icons/", "weather/", "widgets/", "opaque/", "solid/", "translucent/")
    if package == "colors":
        return ("NoxForgeDark.colors", "NoxForgeObsidian.colors")
    if package == "aurorae":
        return ("io.github.loofiboss.noxforge.desktop/",)
    if package == "aurorae-obsidian":
        return ("io.github.loofiboss.noxforge.obsidian.desktop/",)
    if package == "icons":
        return ("NoxForge/",)
    if package == "cursors":
        return ("NoxForge-Cursors/",)
    if package == "sounds":
        return ("NoxForge/",)
    if package == "wallpapers":
        return ("NoxForge/", "NoxForge-Quiet/", "NoxForge-Ultrawide/", "NoxForge-Obsidian/", "NoxForge-Obsidian-Ultrawide/")
    return ()


def _archive_root(package: str) -> str:
    return {
        "global-theme": "global-theme",
        "global-theme-obsidian": "global-theme-obsidian",
        "plasma-style": "plasma-style",
        "plasma-style-obsidian": "plasma-style-obsidian",
        "colors": "colors",
        "aurorae": "aurorae",
        "aurorae-obsidian": "aurorae-obsidian",
        "icons": "icons",
        "cursors": "cursors",
        "kwin-switcher": "kwin-switcher",
        "sounds": "sounds",
        "wallpapers": "wallpapers",
        "portable": "noxforge",
    }[package]


def _metadata_fields(archive: Path, members: list[tarfile.TarInfo], suffix: str) -> dict[str, str]:
    member = next((item for item in members if item.name.endswith(suffix)), None)
    if member is None:
        raise ValueError(f"archive is missing {suffix}")
    with tarfile.open(archive, "r:*") as handle:
        stream = handle.extractfile(member)
        if stream is None:
            raise ValueError(f"cannot read {suffix}")
        text = stream.read().decode("utf-8")
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            fields[key.strip()] = value.strip()
    return fields


def _validate_metadata(archive: Path, package: str, members: list[tarfile.TarInfo], manifest: dict) -> None:
    version_values = {release_version(manifest), release_version(manifest, stable=True)}
    package_contract = {
        "global-theme": ("globalTheme", "io.github.loofiboss.noxforge.desktop"),
        "global-theme-obsidian": ("globalThemeObsidian", "io.github.loofiboss.noxforge.obsidian.desktop"),
        "plasma-style": ("plasmaStyle", "io.github.loofiboss.noxforge.desktop"),
        "plasma-style-obsidian": ("plasmaStyleObsidian", "io.github.loofiboss.noxforge.obsidian.desktop"),
        "kwin-switcher": ("kwinSwitcher", "io.github.loofiboss.noxforge.desktop"),
    }
    if package in package_contract:
        _, expected_id = package_contract[package]
        metadata_member = next(member for member in members if member.name.endswith("/metadata.json"))
        with tarfile.open(archive, "r:*") as handle:
            stream = handle.extractfile(metadata_member)
            if stream is None:
                raise ValueError(f"{package} metadata cannot be read")
            metadata = json.load(stream)
        plugin = metadata.get("KPlugin", {})
        if plugin.get("License") != "MIT" or plugin.get("Id") != expected_id or plugin.get("Version") not in version_values:
            raise ValueError(f"{package} metadata version/license/ID drift")
    elif package in {"aurorae", "aurorae-obsidian"}:
        package_key = "aurorae" if package == "aurorae" else "auroraeObsidian"
        fields = _metadata_fields(archive, members, "/metadata.desktop")
        if (
            fields.get("X-KDE-PluginInfo-License") != "MIT"
            or fields.get("X-KDE-PluginInfo-Name") != manifest["packages"][package_key]["id"]
            or fields.get("X-KDE-PluginInfo-Version") not in version_values
        ):
            raise ValueError(f"{package} metadata version/license/ID drift")
    elif package == "wallpapers":
        expected = {
            "NoxForge": manifest["packages"]["wallpapers"]["forge"]["id"],
            "NoxForge-Quiet": manifest["packages"]["wallpapers"]["quiet"]["id"],
            "NoxForge-Ultrawide": manifest["packages"]["wallpapers"]["ultrawide"]["id"],
            "NoxForge-Obsidian": manifest["packages"]["wallpapers"]["obsidian"]["id"],
            "NoxForge-Obsidian-Ultrawide": manifest["packages"]["wallpapers"]["obsidianUltrawide"]["id"],
        }
        with tarfile.open(archive, "r:*") as handle:
            for directory, expected_id in expected.items():
                member = next((item for item in members if item.name == f"wallpapers/{directory}/metadata.json"), None)
                if member is None:
                    raise ValueError(f"wallpapers package is missing {directory} metadata")
                stream = handle.extractfile(member)
                if stream is None:
                    raise ValueError(f"cannot read {directory} metadata")
                plugin = json.load(stream).get("KPlugin", {})
                if plugin.get("License") != "MIT" or plugin.get("Id") != expected_id or plugin.get("Version") not in version_values:
                    raise ValueError(f"wallpaper metadata version/license/ID drift: {directory}")


def _parse_defaults_sections(text: str) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line
            sections.setdefault(current, {})
        elif "=" in line:
            key, val = line.split("=", 1)
            sections.setdefault(current, {})[key.strip()] = val.strip()
    return sections


def _validate_edition_defaults(
    archive: Path,
    package: str,
    members: list[tarfile.TarInfo],
    manifest: dict,
) -> None:
    if package == "global-theme":
        targets = [("global-theme/contents/defaults", "store", False)]
    elif package == "global-theme-obsidian":
        targets = [("global-theme-obsidian/contents/defaults", "store", True)]
    elif package == "portable":
        targets = [
            ("noxforge/components/global-theme/contents/defaults", "portable", False),
            ("noxforge/components/global-theme-obsidian/contents/defaults", "portable", True),
        ]
    else:
        return

    by_name = {m.name: m for m in members}
    with tarfile.open(archive, "r:*") as handle:
        for member_name, edition, is_obsidian in targets:
            member = by_name.get(member_name)
            if member is None:
                raise ValueError(f"{package} archive is missing {member_name}")
            stream = handle.extractfile(member)
            if stream is None:
                raise ValueError(f"cannot read {member_name} in {package}")
            sections = _parse_defaults_sections(stream.read().decode("utf-8"))
            ed_cfg = manifest["editions"][edition]
            expected_style = ed_cfg["widgetStyle"]
            kde_sec = sections.get("[kdeglobals][KDE]", {})
            if kde_sec.get("widgetStyle") != expected_style:
                raise ValueError(
                    f"{package} ({member_name}) has widgetStyle={kde_sec.get('widgetStyle')!r}, "
                    f"expected {expected_style!r} under [kdeglobals][KDE]"
                )
            deco_cfg = ed_cfg.get("windowDecoration", {})
            kdec_sec = sections.get("[kwinrc][org.kde.kdecoration2]", {})
            expected_lib = deco_cfg.get("library")
            expected_theme = deco_cfg.get("themeObsidian" if is_obsidian else "theme")
            if expected_lib and kdec_sec.get("library") != expected_lib:
                raise ValueError(
                    f"{package} ({member_name}) has kdecoration2 library={kdec_sec.get('library')!r}, "
                    f"expected {expected_lib!r}"
                )
            if expected_theme and kdec_sec.get("theme") != expected_theme:
                raise ValueError(
                    f"{package} ({member_name}) has kdecoration2 theme={kdec_sec.get('theme')!r}, "
                    f"expected {expected_theme!r}"
                )


def validate_archive(archive: Path, package: str, manifest: dict) -> dict:
    artifact = next(item for item in manifest["artifacts"] if item["key"] == package)
    if archive.stat().st_size > artifact["budgetBytes"]:
        raise ValueError(f"{archive.name} exceeds {artifact['budgetBytes']} bytes")
    members = _members(archive)
    prefixes = _prefixes(package)
    if not members:
        raise ValueError("archive is empty")
    root = _archive_root(package)
    top_level = {member.name.split("/", 1)[0] for member in members if member.name}
    if top_level != {root}:
        raise ValueError(f"archive root drift for {package}: {sorted(top_level)}")
    names = [member.name.rstrip("/") for member in members if member.name != "."]
    relative_names = []
    for name in names:
        # The single top-level directory is the archive root, not a payload
        # file.  Validate all descendants relative to that root.
        if "/" not in name:
            continue
        relative = name.split("/", 1)[1]
        relative_names.append(relative)
        if not any(
            (relative == prefix.rstrip("/") or relative.startswith(prefix))
            if prefix.endswith("/")
            else relative == prefix
            for prefix in prefixes
        ):
            raise ValueError(f"foreign file in {package}: {name}")
    if package in {"global-theme", "global-theme-obsidian", "plasma-style", "plasma-style-obsidian", "kwin-switcher"}:
        if "metadata.json" not in relative_names:
            raise ValueError(f"{package} metadata must be at package root")
    if package in {"aurorae", "aurorae-obsidian", "wallpapers"}:
        _validate_metadata(archive, package, members, manifest)
    elif package in {"global-theme", "global-theme-obsidian", "plasma-style", "plasma-style-obsidian", "kwin-switcher"}:
        _validate_metadata(archive, package, members, manifest)
    if package in {"global-theme", "global-theme-obsidian", "portable"}:
        _validate_edition_defaults(archive, package, members, manifest)
    if package == "portable":
        required = {
            "components/colors/NoxForgeObsidian.colors",
            "components/konsole/NoxForge.colorscheme",
            "components/konsole/NoxForgeObsidian.colorscheme",
            "components/apps/yazi/theme.toml",
            "components/apps/lazygit/config.yml",
            "components/apps/wofi/style.css",
            "components/terminals/zellij/noxforge.kdl",
            "components/terminals/tmux/noxforge.conf",
            "components/terminals/bat/NoxForge.tmTheme",
            "components/terminals/delta/noxforge.gitconfig",
            "components/terminals/fzf/noxforge.sh",
            "components/terminals/eza/theme.yml",
            "components/fastfetch/noxforge-cyber.jsonc",
            "components/icons/NoxForge/scalable/animations/process-working.svg",
            "components/cursors/NoxForge-Cursors/cursors_scalable/default/default.svg",
            "components/cursors/NoxForge-Cursors/cursors_scalable/default/metadata.json",
            "components/global-theme/contents/osd/Osd.qml",
            "components/global-theme/contents/systemdialog/SystemDialog.qml",
            "components/aurorae/io.github.loofiboss.noxforge.desktop/metadata.json",
        }
        if not required <= set(relative_names):
            raise ValueError(f"portable archive is missing required v22 assets: {sorted(required - set(relative_names))}")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    return {"package": package, "path": archive.name, "bytes": archive.stat().st_size, "sha256": digest, "budgetBytes": artifact["budgetBytes"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("archives", nargs="*", type=Path)
    args = parser.parse_args()
    manifest = load_manifest()
    targets = args.archives
    if not targets:
        targets = [args.archive_dir / artifact_filename(manifest, package) for package in (*PACKAGE_KEYS, "portable")]
    for archive in targets:
        package = next((key for key in (*PACKAGE_KEYS, "portable") if artifact_filename(manifest, key) == archive.name), None)
        if package is None:
            raise SystemExit(f"cannot infer package for {archive}")
        print(json.dumps(validate_archive(archive, package, manifest), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
