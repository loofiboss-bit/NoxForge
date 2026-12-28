#!/usr/bin/env python3
"""Synchronize generated consumers with the active release manifest.

Historical v6/v7 evidence is deliberately not a version consumer.  The active
version comes from ``VERSION`` and is checked against
``distribution/release-manifest.json`` so a stale release line cannot silently
be published.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "distribution/release-manifest.json"
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)

BASE_VERSION_FILES = {
    "design/tokens.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "design/motion-contract.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "design/edge-polish-contract.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "plasma/plasmoids/io.github.loofiboss.noxforge.applet/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "look-and-feel/io.github.loofiboss.noxforge.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "look-and-feel/io.github.loofiboss.noxforge.desktop/manifest.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/manifest.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "kwin/tabbox/io.github.loofiboss.noxforge.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "union/styles/noxforge/metadata.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "union/styles/noxforge-rtl/metadata.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "union/styles/noxforge-obsidian/metadata.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "union/styles/noxforge-obsidian-rtl/metadata.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "tools/noxforge_core.py": ((r'(?m)^DEFAULT_VERSION = ".*?"$', 'DEFAULT_VERSION = "{version}"'),),
    "tools/noxforge-opacity": ((r'(?m)^VERSION = ".*?"$', 'VERSION = "{version}"'),),
    "tools/noxforge-ctl": ((r'(?m)^VERSION = ".*?"$', 'VERSION = "{version}"'),),
    "tools/noxforge_lib/gui_tabs/runtime.py": ((r'(?m)^(\s*return\s*)"\d+\.\d+\.\d+"$', r'\g<1>"{version}"'),),
    "wallpapers/NoxForge/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "wallpapers/NoxForge-Quiet/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "wallpapers/NoxForge-Ultrawide/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "wallpapers/NoxForge-Obsidian/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "wallpapers/NoxForge-Obsidian-Ultrawide/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "aurorae/io.github.loofiboss.noxforge.desktop/metadata.desktop": ((r"(?m)^X-KDE-PluginInfo-Version=.*$", "X-KDE-PluginInfo-Version={version}"),),
    "aurorae/io.github.loofiboss.noxforge.obsidian.desktop/metadata.desktop": ((r"(?m)^X-KDE-PluginInfo-Version=.*$", "X-KDE-PluginInfo-Version={version}"),),
    "aurorae/io.github.loofiboss.noxforge.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "aurorae/io.github.loofiboss.noxforge.obsidian.desktop/metadata.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "src/decoration/noxforgedecoration.json": ((r'(?m)^(\s*"Version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "icons/NoxForge/index.theme": ((r"(?m)^# @noxforge-version:\s+.*$", "# @noxforge-version: {version}"),),
    "sddm/NoxForge/metadata.desktop": ((r"(?m)^Version=.*$", "Version={version}"),),
    "sddm/NoxForgeObsidian/metadata.desktop": ((r"(?m)^Version=.*$", "Version={version}"),),
    "media/manifest.json": ((r'(?m)^(\s*"release":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "editors/vscode/package.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "distribution/kde-store/description.md": (
        (r"(?m)^# NoxForge .*? — Graphite & Obsidian for Plasma 6$", "# NoxForge {version} — Graphite & Obsidian for Plasma 6"),
        (r"(?m)^NoxForge .*? is an original", "NoxForge {version} Visual Craft Polish, Dynamic 6-Accent Coherence & UX Refinements is an original"),
        (r"(?m)^Use the exact `noxforge-.*?-\*\.tar\.xz` files and verify them against the", "Use the exact `noxforge-{version}-*.tar.xz` files and verify them against the"),
        (r"(?m)^release `SHA256SUMS`: https://github\.com/loofiboss-bit/NoxForge/releases/tag/v.*?$", "release `SHA256SUMS`: https://github.com/loofiboss-bit/NoxForge/releases/tag/v{version}"),
    ),
    "browsers/firefox/manifest.json": ((r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),),
    "apps/discord/noxforge.theme.css": ((r'(?m)^(\s*\*\s*@version\s+).*?$', r'\g<1>{version}'),),
    "apps/discord/noxforge_obsidian.theme.css": ((r'(?m)^(\s*\*\s*@version\s+).*?$', r'\g<1>{version}'),),
    "docs/COMPATIBILITY.md": ((r'(?m)^# NoxForge \d+ compatibility', '# NoxForge {major} compatibility'),),
    "docs/TROUBLESHOOTING.md": ((r'(?m)^# Troubleshooting NoxForge \d+', '# Troubleshooting NoxForge {major}'),),
    "docs/QUICKSTART.md": (
        (r'(?m)^NoxForge \d+\.\d+\.\d+ targets', 'NoxForge {version} targets'),
        (r'noxforge-\d+\.\d+\.\d+-portable\.tar\.xz', 'noxforge-{version}-portable.tar.xz'),
    ),
    "docs/INSTALL_ARCH.md": (
        (r'Download the exact \d+\.\d+\.\d+ archive', 'Download the exact {version} archive'),
        (r'releases/tag/v\d+\.\d+\.\d+', 'releases/tag/v{version}'),
        (r'noxforge-\d+\.\d+\.\d+-source\.tar\.xz', 'noxforge-{version}-source.tar.xz'),
    ),
    "docs/INSTALL_FEDORA.md": (
        (r'(?m)^NoxForge \d+\.\d+\.\d+ is a', 'NoxForge {version} is a'),
        (r'noxforge-\d+\.\d+\.\d+-source\.tar\.xz', 'noxforge-{version}-source.tar.xz'),
        (r'cd NoxForge-\d+\.\d+\.\d+', 'cd NoxForge-{version}'),
    ),
    "docs/INSTALL_PORTABLE.md": (
        (r'Download the exact \d+\.\d+\.\d+ archive', 'Download the exact {version} archive'),
        (r'releases/tag/v\d+\.\d+\.\d+', 'releases/tag/v{version}'),
        (r'noxforge-\d+\.\d+\.\d+-portable\.tar\.xz', 'noxforge-{version}-portable.tar.xz'),
    ),
    "packaging/noxforge.spec": (
        (r"(?m)^%global upstream_version\s+.*$", "%global upstream_version {release_version}"),
        (r"(?m)^Version:\s+.*$", "Version:        {rpm_version}"),
    ),
    "docs/man/noxforge-doctor.1": ((r'(?m)^\.TH NOXFORGE-DOCTOR 1 "[^"]+" "NoxForge .*?" "User Commands"$', '.TH NOXFORGE-DOCTOR 1 "October 2026" "NoxForge {version}" "User Commands"'),),
    "docs/man/noxforge-opacity.1": ((r'(?m)^\.TH NOXFORGE-OPACITY 1 "[^"]+" "NoxForge .*?" "User Commands"$', '.TH NOXFORGE-OPACITY 1 "October 2026" "NoxForge {version}" "User Commands"'),),
    "docs/man/noxforge-ctl.1": ((r'(?m)^\.TH NOXFORGE-CTL 1 "[^"]+" "NoxForge .*?" "User Commands"$', '.TH NOXFORGE-CTL 1 "October 2026" "NoxForge {version}" "User Commands"'),),
    "packaging/arch/PKGBUILD": (
        (r"(?m)^pkgver=.*$", "pkgver={version}"),
        (r"(?m)^source=\('https://github\.com/loofiboss-bit/NoxForge/releases/download/v[^/]+/noxforge-[^/]+-source\.tar\.xz'\)$", "source=('https://github.com/loofiboss-bit/NoxForge/releases/download/v{version}/noxforge-{version}-source.tar.xz')"),
    ),
    "packaging/arch/.SRCINFO": (
        (r"(?m)^\tpkgver = .*$", "\tpkgver = {version}"),
        (r"(?m)^\tsource = https://github\.com/loofiboss-bit/NoxForge/releases/download/v[^/]+/noxforge-[^/]+-source\.tar\.xz$", "\tsource = https://github.com/loofiboss-bit/NoxForge/releases/download/v{version}/noxforge-{version}-source.tar.xz"),
    ),
}


def load_manifest() -> dict:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if data.get("schemaVersion") != 2:
        raise RuntimeError("unsupported release manifest schema")
    return data


def get_version_files(manifest: dict) -> dict[str, tuple]:
    active_root = manifest.get("evidence", {}).get("activeRoot", "docs/evidence/v18")
    consumers = dict(BASE_VERSION_FILES)
    consumers[f"{active_root}/artwork/artwork-contact-sheets.json"] = (
        (r'(?m)^(\s*"release":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),
    )
    consumers[f"{active_root}/plasma-shell/atlas-manifest.json"] = (
        (r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),
    )
    consumers[f"{active_root}/qualification.json"] = (
        (r'(?m)^(\s*"version":\s*)".*?"(,?)$', r'\g<1>"{version}"\g<2>'),
        (r'(?m)^(\s*"package":\s*)"noxforge-.*?-1\.(fc\d+)\.x86_64\.rpm"(,?)$', r'\g<1>"noxforge-{rpm_version}-1.\g<2>.x86_64.rpm"\g<3>'),
    )
    consumers[f"{active_root}/automated-gate.md"] = (
        (r'(?m)^Version:\s+.*$', "Version: {version}"),
    )
    return consumers


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail on version drift")
    arguments = parser.parse_args()
    manifest = load_manifest()
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if not SEMVER.fullmatch(version):
        raise RuntimeError(f"VERSION is not SemVer: {version!r}")
    declared = manifest["release"]["version"]
    if declared != version:
        raise RuntimeError(f"manifest release version {declared!r} does not match VERSION {version!r}")
    rpm_version = version.replace("-", "~", 1)
    drift: list[Path] = []
    outputs: dict[Path, str] = {}
    replacement_count = 0
    for relative, replacements in get_version_files(manifest).items():
        path = ROOT / relative
        if not path.exists():
            raise RuntimeError(f"version consumer is missing: {relative}")
        output = path.read_text(encoding="utf-8")
        for pattern, replacement in replacements:
            output, count = re.subn(
                pattern,
                replacement.format(
                    version=version,
                    rpm_version=rpm_version,
                    release_version=manifest["release"]["stableVersion"],
                    major=version.split(".")[0],
                ),
                output,
                count=1,
            )
            if count != 1:
                raise RuntimeError(f"version field not found in {relative}")
            replacement_count += count
        outputs[path] = output
    for path, output in outputs.items():
        if path.read_text(encoding="utf-8") != output:
            drift.append(path)
            if not arguments.check:
                path.write_text(output, encoding="utf-8", newline="\n")
    if arguments.check and drift:
        print("Version drift: " + ", ".join(path.relative_to(ROOT).as_posix() for path in drift), file=sys.stderr)
        return 1
    action = "Verified" if arguments.check else "Synchronized"
    print(f"{action} {replacement_count} version fields across {len(outputs)} consumers at {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
