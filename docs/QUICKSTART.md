# Quick start and rollback

NoxForge 22.0.0 targets Fedora 44/45 KDE and Arch Plasma/KWin 6.8+ with Qt 6.11/6.12 on
Wayland. Graphite and Obsidian variants cover the Plasma Style, Global Theme (incl. OSD & SystemDialog),
Lock Screen, native C++20 KDecoration3 window decoration plugin (with Aurorae v2 portable fallback),
KWin switcher, Duotone Surface system icons (430 scalable + 896 optical preserving upstream app icons),
native Qt 6 style, 16-module + RTL Plasma 6.8.4 Union CSS, opt-in pure Qt 6 Panel-Plasmoid, PNG24 wallpapers,
and Ecosystem v4 (25 app/terminal/editor themes). It includes the unified `noxforge-ctl` CLI (with
`decoration`, `applet`, safe `repair`, live app reload, wallpaper accent extraction & named presets)
and Control Center v7 GUI alongside the `noxforge-opacity` transparency configurator and read-only
Doctor Schema 15. Choose the edition that matches your installation boundary.

## Fedora complete-system edition

Use the [Fedora 44/45 COPR repository](https://copr.fedorainfracloud.org/coprs/loofitheboss/noxforge/).
On existing installations, use `sudo dnf upgrade --refresh noxforge`.

```bash
sudo dnf copr enable loofitheboss/noxforge
sudo dnf install --refresh noxforge
rpm -q noxforge
rpm -V noxforge
noxforge-doctor --json
```

The RPM installs the native Qt 6 style, native KDecoration3 engine, opt-in Panel-Plasmoid
backend, orchestration suite (`noxforge-ctl`, Control Center v7 GUI), and Schema 15 system doctor
but never automatically applies a theme, changes a panel, edits KDE configuration, or switches
a display manager. To immediately apply the full setup:

```bash
# Apply Graphite (standard) or Obsidian (OLED):
noxforge-ctl apply graphite
# Or launch the graphical Control Center:
noxforge-ctl gui
```

Fedora 44 and 45 use Plasma Login Manager by default: select **NoxForge Quiet** as its
wallpaper through System Settings if desired. Select
Global Theme, application style, decorations, icons, cursors, sounds and one
of the five wallpapers explicitly in System Settings, or orchestrate via
`noxforge-ctl` / Control Center. Press `Ctrl+M` in Dolphin to hide the legacy menubar for the clean modern aesthetic.

## KDE Store components

Open the [NoxForge listing](https://store.kde.org/p/2367662/) and choose the
22.0.0 Graphite or Obsidian Global Theme in **Files**. Download the matching
Plasma Style, color scheme, Aurorae decoration, and any other components you
want from the [GitHub release](https://github.com/loofiboss-bit/NoxForge/releases/tag/v22.0.0).
Verify the archives against `SHA256SUMS`, then install each through its
matching System Settings module. This edition uses Breeze application
controls and Aurorae v2 window decorations.

## Portable user-local edition

Download the portable archive and `SHA256SUMS` from the
[22.0.0 release](https://github.com/loofiboss-bit/NoxForge/releases/tag/v22.0.0).

```bash
tar -xJf noxforge-22.0.0-portable.tar.xz
cd noxforge
./scripts/install.sh --user --dry-run
./scripts/install.sh --user
"${XDG_DATA_HOME:-$HOME/.local/share}/noxforge/bin/noxforge-doctor" --json
```

Portable installs all user-local components, including both palette variants
of the GTK, syntax, editor, and terminal assets. It uses Breeze application
controls and writes no active KDE settings. Apply the components you want explicitly after installation.

## Build locally

```bash
python3 scripts/release-check.py --skip-rpm
python3 scripts/build.py --mode all --skip-tests
```

## Roll back

Select another theme and login surface first. For portable, use the matching
bundle's uninstaller:

```bash
./scripts/uninstall.sh --user --dry-run
./scripts/uninstall.sh --user
```

For Fedora, remove only the package-owned files:

```bash
sudo dnf remove --no-autoremove noxforge
```

Neither path changes active settings or prunes unrelated KDE dependencies.
