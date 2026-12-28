# NoxForge Transparency & Opacity Configurator

`noxforge-opacity` is the official configuration tool for customizing transparency levels across NoxForge Plasma Desktop Themes and Aurorae window decorations on KDE Plasma 6.

## Overview

NoxForge is designed with an OLED-first aesthetic, featuring deep graphite and true obsidian surfaces with high default opacity (94%–98%). For users who prefer a softer look with visible wallpaper bleed-through and frosted glass effects with KWin Blur, `noxforge-opacity` allows dialing in transparency safely, reversibly, and without root privileges.

## Invocations

```bash
# In-tree / development:
tools/noxforge-opacity [options]

# System-installed:
noxforge-opacity [options]
```

## Presets

| Preset | Panel | Dialogs | Widgets | Tooltips | Titlebars (Active/Inactive) | Description |
| --- | --- | --- | --- | --- | --- | --- |
| `solid` | 98% | 99% | 98% | 100% | 100% / 90% | Pitch-black, OLED pure solid |
| `original` | 94% | 94% | 92% | 96% | 100% / 90% | Factory default NoxForge |
| `frost` *(rec.)* | 78% | 78% | 76% | 88% | 85% / 75% | **Recommended** balanced frosted glass with KWin Blur |
| `glass` | 60% | 62% | 60% | 80% | 75% / 65% | Deep translucent glass; distinct wallpaper bleed |
| `ultra` | 40% | 45% | 40% | 70% | 60% / 50% | High transparency aesthetic |

## Common Workflows

### 1. Apply Recommended Frost Transparency
```bash
noxforge-opacity --preset frost
```

### 2. Set Custom Opacity Percentage
```bash
# Set 75% opacity (25% transparency)
noxforge-opacity --level 75

# Or with decimal notation:
noxforge-opacity --opacity 0.75
```

### 3. Apply to Both Panels and Window Titlebars (Aurorae v2)
```bash
noxforge-opacity --preset frost --aurorae
```
*(Note: `--aurorae` updates Aurorae v2 titlebar SVGs and synchronizes `.decoration.base.svg` so subsequent accent changes preserve your custom titlebar opacity. When native C++ **KDecoration3** is active, tune titlebar opacity via `noxforge-ctl decoration --opacity <45-100>` or Control Center's **Profile & Accent** tab.)*

### 4. Interactive Graphical UI (Qt 6 with Live Preview)
Launch the unified Control Center directly on the **Transparency & Depth** tab, featuring real-time desktop preview, preset cards, granular precision sliders, **Reset Sliders** (preview only) vs **Reset & Apply** (write defaults), and non-blocking background application:
```bash
noxforge-opacity --gui
# Or simply run without arguments in a desktop session:
noxforge-opacity
```
*(Opacity-only CLI flags passed alongside `--gui` are stripped safely before opening Control Center. On headless environments without PySide6/Qt, it falls back gracefully to `kdialog`, `zenity`, or CLI mode).*

### 5. Inspect Current Opacity
```bash
# Human-readable report:
noxforge-opacity --status

# Machine-readable JSON:
noxforge-opacity --status --json
```

### 6. Dry Run (Preview Changes)
```bash
noxforge-opacity --preset glass --dry-run
```

### 7. Reset to Factory Defaults
```bash
noxforge-opacity --reset
```

## Safety and System Package Protection

When NoxForge is installed via RPM, Arch packages, or system-wide in `/usr/share/plasma/desktoptheme/`:
- `noxforge-opacity` never attempts to write to `/usr/share` without permissions or break package manager checksums (`rpm -V`).
- It automatically creates a user-local override in `$XDG_DATA_HOME/plasma/desktoptheme/` (typically `~/.local/share/plasma/desktoptheme/`).
- KDE Plasma prioritizes user-local themes over `/usr/share/`.
- To completely revert, simply run `noxforge-opacity --reset` or delete the local override folder.

## Cache Invalidation and Refresh

When opacity settings change, `noxforge-opacity` automatically:
1. Clears rendered Plasma theme SVG caches in `~/.cache/plasma_theme_*.kcache` and `~/.cache/plasma-svgelements-*`.
2. Refreshes Plasma Shell (`plasma-apply-desktoptheme` with retry + `plasmarc` fallback so Plasma is never stranded on Breeze) and notifies KWin via `qdbus` if running.
3. Persists matched 4-channel presets (`panel`, `dialog`, `widget`, `tooltip` — or `custom` if any channel differs) into `~/.config/noxforge/preferences.json`.
4. If `--no-reload` is passed, cache invalidation and D-Bus signals are skipped.
