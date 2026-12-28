# NoxForge Control Center & Unified CLI Manual

`noxforge-ctl` and **NoxForge Control Center v7** provide a unified orchestration suite for switching palettes, customizing 6 signature Forge accents (plus WCAG-AA Wallpaper Accent Extraction), managing native C++ KDecoration3 vs Aurorae v2 window decorations, toggling Plasma 6.8.4 Union 16-module + RTL styles, inspecting the opt-in Plasma 6 Panel-Plasmoid, running safe opt-in repairs (`noxforge-ctl repair`), managing named presets, configuring Duotone & Kinetic Iconography, tuning transparency, deploying hardened Ecosystem v4 (25 tools) and Fastfetch Kinetic Studio v2, managing diurnal schedules, and verifying system health via Doctor Schema 15 across KDE Plasma 6.8.4+.

---

## 1. Overview

In **v22.1.0**, NoxForge provides a live hot-reload command-line utility (`noxforge-ctl`) and a 5-tab interactive PySide6 graphical interface (**Control Center v7** / `noxforge-ctl gui` / application launcher) using non-blocking `CommandWorker(QThread)` execution, scoped action disabling with a live status-bar progress indicator + Cancel control, and native `NoxForge` QStyle dogfooding.

Key capabilities:
- **Profile Switching & Live Hot-Reload**: Instantly switch between deep slate **Graphite** and pure `#000000` **Obsidian OLED**, preserving active native KDecoration3 (or Aurorae v2, including custom titlebar opacity) decorations while hot-reloading Plasma (`KGlobalSettings`), KWin, GTK (`gsettings`), terminals (`SIGUSR1` to current-UID Kitty/Foot/Ghostty), `tmux`, and Neovim (opt out via `--no-reload` or `NOXFORGE_SKIP_LIVE_RELOAD=1`).
- **Native KDecoration3, Panel-Plasmoid & Safe Repair (`decoration`, `applet`, `repair`)**: Switch between native C++20 KDecoration3 (`io.github.loofiboss.noxforge`) and Aurorae v2, tune border size (`none|tiny|normal|large`), opacity (`45–100`), shadow strength (`0–100`), Forge Notch, and accent rail; inspect the opt-in pure Qt 6 Plasma 6 Panel-Plasmoid; and list, preview, apply, or roll back safe reversible Doctor Schema 15 repairs (`--list`, `--dry-run`, `--rollback` with `.noxforge.bak` preservation).
- **Dynamic 6-Accent Matrix & Wallpaper Accent Extractor**: Choose from 6 WCAG-verified accents (`lime`, `cyan`, `violet`, `amber`, `crimson`, `ice`, `system`, or custom WCAG AA hex) — propagated dynamically across Plasma DesktopTheme SVGs (`ColorScheme-Highlight`), Panel-Plasmoid, TabBox, OSD, LockScreen, Logout/SystemDialog, GTK, and Control Center — extract a safe accent directly from any wallpaper (`accent --from-wallpaper`), and optionally render an accent-tinted wallpaper (`--sync-wallpaper`) with user-local Aurorae rail sync.
- **Named Presets (`preset`)**: Save, list, apply, and delete named configuration snapshots (`profile`, `accent`, `opacity`, `opacityPreset`, `wallpaper`, `reduced_motion`, `union_mode`) preserving `"system"` accent mode, and bind them to Day/Night schedules (`--day-preset`/`--night-preset`).
- **Kinetic & Duotone Icon Studio (`icons`)**: Preview cached live 16-frame animated sprites and 10%/20%/25% multi-level status ladders alongside 430 scalable + 896 optical Duotone Surface system icons (preserving authentic upstream third-party app icons).
- **Transparency & Opacity (`opacity`)**: Integrated tuning of panel, dialog, widget, tooltip, and Aurorae v2 window decoration opacity via presets (`solid`, `default`/`original`, `frost`, `glass`, `ultra`) or fine-grained sliders, persisted to `~/.config/noxforge/preferences.json`.
- **Ecosystem v4 & Flatpak (`ecosystem`, `fastfetch`, `flatpak`)**: Non-destructively deploy or restore themes across 25 developer tools — targeting **detected apps only** by default for `ecosystem apply all` (with `--include-undetected` CLI opt-in and `"Show Detected Only"` filter in the GUI), XDG isolation, symlink-safe `.noxforge.bak` backups (`"Restore Backup"` vs `"Remove Theme"` distinction), and opt-in Fastfetch Kinetic Studio v2 (`main`/`cyber`/`minimal`) plus Flatpak overrides.
- **Diagnostics (`doctor`)**: Built-in integration with strictly read-only `noxforge-doctor` (**Schema 15**) displaying a responsive health badge grid (`Core`, `Palette`, `GTK/Adw`, `Flatpak`, `Ecosystem`, `Union 6.8.4`, `KDec3`, `Plasmoid`, `Wayland 6.8`, `Icons`) with contextual tooltips and 1-click safe repair.

---

## 2. Command-Line Interface (`noxforge-ctl`)

### Synopsis

```bash
noxforge-ctl {switch,apply,sync,accent,preset,fastfetch,icons,union,kwin-csd,decoration,applet,repair,flatpak,ecosystem,motion,wallpaper,export,import,status,opacity,doctor,schedule,completion,gui} [options]
```

### V22 Subcommands (`decoration`, `applet`, `repair`)

```bash
# Inspect or configure native KDecoration3 vs Aurorae v2 window decorations
noxforge-ctl decoration --json
noxforge-ctl decoration --mode kdecoration --border-size tiny --opacity 100 --shadow-strength 70 --forge-notch --accent-rail
noxforge-ctl decoration --mode aurorae --dry-run

# Inspect the opt-in Plasma 6 Panel-Plasmoid (never auto-added to panels)
noxforge-ctl applet --status --json

# List, preview, execute, or roll back safe reversible repairs based on Doctor Schema 15 findings
noxforge-ctl repair --list
noxforge-ctl repair --dry-run --json
noxforge-ctl repair --only gtk-import-order,ecosystem-drift
noxforge-ctl repair --rollback --dry-run
```

### Subcommands

#### `icons` (Kinetic Iconography)
Inspect, verify, or sync active Forge accent metadata and Plasma icon sheets:

```bash
# Show icon level & Plasma sheet summary
noxforge-ctl icons --status --json

# Sync active Forge accent metadata and refresh icon cache
noxforge-ctl icons --sync-accent

# Verify battery, Wi-Fi, audio, brightness, and 16-frame sprite coverage
noxforge-ctl icons --verify
```

#### `flatpak`
Manage read-only Flatpak GTK, Qt, and icon filesystem overrides (`~/.local/share/flatpak/overrides/global`):

```bash
noxforge-ctl flatpak --enable
noxforge-ctl flatpak --disable
noxforge-ctl flatpak --status
```

#### `ecosystem` (v4 — 25 Apps)
Deploy or restore NoxForge themes for supported tools (`bat`, `delta`, `fzf`, `eza`, `wofi`, `yazi`, `lazygit`, `zellij`, `tmux`, `zed`, `neovim`, `helix`, `vscode`, `ghostty`, `alacritty`, `kitty`, `foot`, `btop`, `starship`, `fastfetch` [opt-in], `obsidian`, `rofi`, `discord`, `firefox`, `systemmonitor`):

```bash
noxforge-ctl ecosystem status
noxforge-ctl ecosystem apply all                      # Detected apps only (default)
noxforge-ctl ecosystem apply all --include-undetected # Opt-in: include undetected apps
noxforge-ctl ecosystem apply yazi lazygit zellij tmux bat delta
noxforge-ctl ecosystem restore all
```

#### `union` (KDE Plasma 6.8)
Manage KDE Plasma 6.8 Union Style Engine (`plasma-union`) integration:

```bash
# Inspect Union style status
noxforge-ctl union --status

# Enable full Union widgetStyle mode (widgetStyle=Union + unionStyle=noxforge)
noxforge-ctl union --enable

# Return to Hybrid mode (widgetStyle=NoxForge + unionStyle=noxforge)
noxforge-ctl union --disable
```

#### `kwin-csd` (v19.0.0 — KWin 6.8)
Synchronize KWin 6.8 client-side window titlebar color scheme rules (`~/.config/kwinrulesrc` with `.noxforge.bak` backup):

```bash
noxforge-ctl kwin-csd --enable
noxforge-ctl kwin-csd --disable
noxforge-ctl kwin-csd --status
```

#### `switch`
Switch between Graphite and Obsidian profiles across desktop surfaces (color scheme, Plasma style, window decorations, TabBox task switcher, splash screen, and GTK theme).

```bash
# Switch to Obsidian OLED
noxforge-ctl switch obsidian

# Switch to standard Graphite
noxforge-ctl switch graphite

# Test without applying changes
noxforge-ctl switch obsidian --dry-run

# Output JSON for scripts and status widgets
noxforge-ctl switch obsidian --json
```

#### `sync`
Synchronize the full NoxForge suite across all desktop layers (Look-and-Feel, color scheme, Plasma desktop style, widget style, window decorations, icons, cursors, sounds, and GTK 3/4 themes) and apply live to running Plasma session:

```bash
# Synchronize active profile across all desktop components
noxforge-ctl sync

# Synchronize explicitly to Obsidian OLED
noxforge-ctl sync --profile obsidian

# Dry-run preview
noxforge-ctl sync --dry-run --json
```

#### `accent`
Select any of the 6 signature Forge accents, extract a WCAG-AA safe accent from a wallpaper, or apply a custom hex:

```bash
noxforge-ctl accent lime
noxforge-ctl accent cyan
noxforge-ctl accent violet
noxforge-ctl accent amber
noxforge-ctl accent crimson
noxforge-ctl accent ice
noxforge-ctl accent --from-wallpaper --sync-wallpaper
noxforge-ctl accent system
```

#### `preset` (v21.0.0 — Named Presets)
Manage saved named configuration snapshots in `~/.config/noxforge/presets.json`:

```bash
noxforge-ctl preset list
noxforge-ctl preset save coding-night
noxforge-ctl preset apply coding-night
noxforge-ctl preset delete coding-night
```

#### `fastfetch` (v21.0.0 — Fastfetch Kinetic Studio v2)
Deploy one of the three curated Fastfetch telemetry presets (`main`, `cyber`, `minimal`) with matching ANSI logos:

```bash
noxforge-ctl fastfetch --preset main
noxforge-ctl fastfetch --preset cyber
noxforge-ctl fastfetch --preset minimal
noxforge-ctl fastfetch --status
```

#### `status`
Inspect the currently active profile, accent color, color scheme, Plasma style, Aurorae/KDecoration3 window decoration mode, TabBox switcher, wallpaper variant, reduced-motion state, Fastfetch preset, and Day/Night schedule status:

```bash
noxforge-ctl status
noxforge-ctl status --json
```

#### `opacity`
Forward commands to the transparency engine (`noxforge-opacity`):

```bash
# Apply recommended frost glass preset
noxforge-ctl opacity --preset frost

# Set custom level
noxforge-ctl opacity --level 80
```

#### `schedule`
Configure automatic Day/Night profile transitions:

```bash
# Enable automatic day/night switching
noxforge-ctl schedule --enable

# Disable schedule
noxforge-ctl schedule --disable

# Check schedule status
noxforge-ctl schedule --status
```

#### `doctor`
Run diagnostic health checks to ensure all theme assets and plugins are aligned:

```bash
noxforge-ctl doctor
```

#### `gui`
Launch the interactive graphical interface:

```bash
noxforge-ctl gui
```

---

## 3. Graphical Interface (NoxForge Control Center v7)

Launch from the KDE Application Launcher under **Settings > NoxForge Control Center**, or run `noxforge-ctl gui` in the terminal.

The interface is organized into five dedicated tabs, with a persistent header banner (`Export Preset…` / `Import Preset…` with change-summary confirmation) and a non-blocking status bar (`ProgressBar` + `Cancel`):

1. **Profile & Accent**:
   - Visual toggle between **Graphite** (`#0D1419`) and **Obsidian OLED** (`#000000`) profiles, plus `1-Click Full Setup`.
   - Live Forge Accent Matrix swatches (`Lime`, `Cyan`, `Violet`, `Amber`, `Crimson`, `Ice`, `System`) plus an inline **Custom Hex** quick-input/Apply row synchronized with Tab 3's WCAG AA contrast analyzer.
   - **Wallpaper Selector** with cached preview, **Window Decoration Engine** (native KDecoration3 vs Aurorae v2 + debounced border-size selector), **Plasma 6.8 Union & KWin CSD** controls, and **Named Presets** (with overwrite confirmation).
   - **Kinetic Icon Studio**: Live animated `process-working` spinner preview, interactive Battery/Wi-Fi/Volume level slider, and `16px`/`22px`/`scalable` optical toggle.
   - Configurable Day/Night diurnal scheduling controls (debounced time updates + explicit `Apply Schedule` button preserving assigned presets).

2. **Transparency & Depth**:
   - Quick presets: **Solid** (98%), **Original** (94%), **Frost** (78%, recommended with KWin Blur), **Glass** (60%), and **Ultra** (40%).
   - Granular adjustment sliders for Panels, Dialogs, Widgets, Tooltips, and Aurorae v2 Titlebars (with an inline notice when native KDecoration3 is active), real-time KWin Blur preview, and clear **Reset Sliders** (preview only) vs **Reset & Apply** (write factory defaults) buttons.

3. **Accessibility & Motion**:
   - System-wide Reduced Motion toggles (`AnimationDurationFactor` & GTK `enable-animations`) and kinetic shake/flash simulation previews.
   - Full Custom Accent Hex Picker & live WCAG AA/AAA contrast analyzer (synchronized with Tab 1).

4. **System Health & Doctor**:
   - Read-only `noxforge-doctor` (Schema 15) diagnostics with a responsive 10-badge summary grid (with contextual tooltips explaining `OK` / `OPT-IN` / `CHECK` states) and copyable full report.
   - Clearly separated **`1-Click Safe Repair`** (targeted Doctor Schema 15 remediations) and **`Sync & Remediate Desktop`** (full palette/GTK/ecosystem alignment).

5. **Ecosystem & Apps**:
   - Detect, filter (`Search` + **`Show Detected Only`**), deploy (`Deploy All Detected Themes` targets detected tools only), or revert NoxForge Graphite/Obsidian themes across 25 supported CLI, editor, and desktop applications — clearly distinguishing **`Restore Backup`** (restores `.noxforge.bak`) from **`Remove Theme`** (removes NoxForge-created configs), with confirmation on `Restore All Backups` — plus synced Fastfetch Kinetic Studio v2 preset selector and Flatpak sandbox overrides.

---

## 4. Architectural Safety & Standards

- **Non-Destructive**: All modifications are performed within `$XDG_CONFIG_HOME` and `$XDG_DATA_HOME`. System packages and root filesystems are never altered.
- **Graceful CLI Operation**: On minimal or headless systems without PySide6 (`python3-pyside6`) installed, manage profiles, accents, Kinetic icons, opacity, Flatpak overrides, and diagnostics directly using `noxforge-ctl` from the command line.
- **Wayland-Native**: Full support for Plasma 6.8+ on Wayland with dynamic scaling awareness and zero tearing.

