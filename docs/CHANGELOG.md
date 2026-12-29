# Changelog

## 22.1.1 — Native Qt 6 Style Visual Craft Polish (`libnoxforge6.so`)

- **Flat Modern `QMenuBar` & Zero Legacy `QCommonStyle` Bevels**:
  - Implemented `PE_PanelMenuBar`, `PM_MenuBarPanelWidth = 0`, `PM_MenuBarVMargin = 0`, `PM_MenuBarHMargin = 4`, `PM_MenuBarItemSpacing = 2`, and unified header-matched `CE_MenuBarEmptyArea` / `CE_MenuBarItem` painting with a crisp `1 px` bottom divider — eliminating Qt's legacy 2 px 3D bevel box under window titlebars in KWalletManager, Kate, Konsole, and Qt apps.
  - Eliminated legacy square `QCommonStyle` fallback frames on `PE_FrameDefaultButton` and `PE_FrameMenu`; added `CE_MenuEmptyArea`/`Scroller`/`Tearoff`, `PE_PanelToolBar` (`PM_ToolBarFrameWidth = 0`), `PE_FrameGroupBox`, `PE_FrameWindow`, and `PE_PanelButtonBevel`/`FrameButton*`.
- **Gwenview, Multi-Column Views & Compact Qt 6 Control Craft**:
  - Unified multi-column `QTreeView`/`QTableView` selected rows into a single seamless highlight band with one leading accent rail via `QStyleOptionViewItem::viewItemPosition`.
  - Added adaptive compact `QComboBox` arrow width (`22 px` for `<= 140 px`, preserving `30 px` on wide combos) and tighter embedded frameless `SE_LineEditContents` insets (`4, 2, -4, -2`), eliminating clipped text in editable zoom comboboxes (`Anpassa`).
  - Refined checked toggle buttons (`Visa`, `Anpassa`) to a calm `borderStrong` frame, subtle `surfaceSelected` fill, `1 px` toolbar vertical inset, and a single crisp `2 px` bottom accent bar (reserving full-perimeter neon outlines for keyboard focus).
  - Made `QTabBar` (`CE_TabBarTabShape`) and `PE_FrameTabBarBase` shape-aware across North/South/West/East orientations (eliminating bottom double lines on South tab bars and aligning the `2 px` accent bar to the pane-facing edge).
  - Centered empty-text icon `QToolButton`s and restricted `CE_Splitter` center grip ticks to hover state.
- **High-Contrast Vector Icons, `QToolBox`, `QDockWidget` & Obsidian Parity**:
  - Added `NoxForgeStyle::standardIcon()` vector glyphs for arrows and dock/titlebar buttons (fixing dark `QCalendarWidget` navigation arrows).
  - Implemented flat NoxForge `CE_ToolBoxTabShape` / `CE_ToolBoxTabLabel`, fixed `CE_DockWidgetTitle` to elide within `SE_DockWidgetTitleBarText` without button overlap, fixed 6 missing `(obsidian)` / `resolvedBorder(obsidian)` calls, and added 11 new `noxforge_style_probe` visual regression checks (`88–98`).

## 22.1.0 — Visual Craft Polish, Dynamic 6-Accent Coherence, Stability & UX Refinements

- **Native C++20 Qt 6 Style, KDecoration3 & Panel-Plasmoid Craft (`src/style/`, `src/decoration/`, `src/applet/`)**:
  - Added two-pass region-clipped contrast to `CE_ProgressBarLabel` (dark `accentInk` over cyan fill, light `textPrimary` over empty groove with zero halo), solid accent dot in `PE_IndicatorRadioButton`, visible Obsidian primary `DefaultButton` focus outline, elided/clipped `CE_MenuItem` labels before shortcuts, `qint64` `CC_ScrollBar` thumb sizing (fixing signed `int` overflow), disabled `PE_PanelLineEdit` muted surface fill, seamless editable `QComboBox` hover fill, clipped rounded `CC_SpinBox` buttons with fixed RTL separator, live `AnimationDurationFactor` propagation to `NoxForgeMotion`, disabled-widget Enter guard, and native Qt 6 `HighContrast` preference / `NOXFORGE_HIGH_CONTRAST` border strengthening.
  - Hardened `NoxForge::Decoration` with narrow-window right-button clamping & titlebar clipping, RTL caption elision (`Qt::ElideRight`), `motionScale()` scaling for button hover animations, disabled button hover suppression, `1.7 px` `?` vector glyph for `ContextHelp`, and cached `resolveColors()`.
  - Hardened `AppletBackend` with `40 ms` debounced `QFileSystemWatcher` reload + 0-byte transient JSON preservation guard, non-blocking timeout cleanup, stale `m_lastError` clearing on `openControlCenter()` success, accurate synchronous `FailedToStart` return value, and `#RRGGBB` custom accent routing in `setAccent()`.
- **Dynamic 6-Accent Coherence & QML / Union / GTK Polish**:
  - Rebound Plasma DesktopTheme SVG `"selected"`, `"focus"`, `"progress"`, and busy indicators to live `ColorScheme-Highlight` / `ColorScheme-ButtonFocus` so all 6 Forge accents propagate live across panels, sliders, switches, scrollbars, and progress meters.
  - Upgraded `Tokens.qml` to Qt 6 `import QtQuick` with per-accent `surfaceSelected` / `surfaceSelectedObsidian` tokens consumed by the Panel-Plasmoid; added live `Kirigami.Theme.focusColor` accent tracking (with safe offscreen token fallback), RTL mirroring, and polish across TabBox (including RTL `Key_Left`/`Key_Right` parity and `Return`/`Space` guard), OSD (real/fractional `value`/`maxValue` + compact icon-only mode), LockScreen (honest `forgeStatusPill` removing fake Wi-Fi/battery icons, clipped Forge Notch, error clear on typing, `ignoreUnknownSignals: true` face-auth), Logout/SystemDialog, and SDDM (`ColumnLayout` fixing anchor warning, `hasSddm` guards, real `activeSessionName`, `showClock` config support).
  - Fixed Plasma 6.8.4 Union CSS (`--focus-outline-alpha: 0.85`, valid `&:checked:disabled` mask binding removing invalid `background-image-mask-color`, `rangeslider`/`tabbutton` focus parity, `scrollbar.horizontal` border, `textarea` min-height, RTL `overrides.css` preserving borderless header/footer `inlinemessage`).
  - Eliminated all hardcoded hex literals outside `@define-color` in GTK 3/4 CSS, added `:dir(rtl)` indicator rails, and added GTK 4 `@media (prefers-reduced-motion: reduce)`.
- **Tools Stability, Config Safety & CLI/Doctor/Ecosystem Parity (`tools/`)**:
  - Fixed `ProfileAccentTab.refresh_state()` read-only guard so opening Control Center never rewrites `kwinrc` or `noxforgerc`; preserved custom Aurorae titlebar opacity across accent/profile switches; preserved `"system"` accent mode end-to-end across `sync`, presets, export, and import; preserved leading `@charset` in `sync_gtk_config()`; hardened `noxforge_core` subprocess timeouts and INI fallback (`space_around_delimiters=False`); hardened Day/Night `OnCalendar=` parsing, preset preservation, and `%` -> `%%` escaping/unescaping.
  - Scoped `noxforge-ctl ecosystem apply all` and Control Center `"Deploy All Detected Themes"` strictly to detected apps by default (adding `--include-undetected` CLI opt-in); added `noxforge-ctl repair --list` & `--rollback [--dry-run]`, honest `"skipped"` reporting for `stale-svg-cache`, extended `noxforge-ctl status`, dynamic `SAFE_REPAIR_IDS` completions across bash/zsh/fish, real `@charset`/`@import` ordering checks in `noxforge-doctor`, unified `noxforge-doctor --apply-sync` via `sync_desktop()`, and hardened `noxforge-opacity` reload recovery & `--gui` flag handling.
- **Control Center v7, Opacity GUI & Portable Lifecycle UX**:
  - Replaced whole-window blocking with scoped mutation-control disabling + statusbar `QProgressBar` and `Cancel`; added Tab 1 inline Custom Hex accent quick-input, debounced KWin/schedule controls, confirmation prompts on preset overwrite / `Import Preset…` / `Restore All Backups`, Ecosystem `"Show Detected Only"` filter and `"Restore Backup"` vs `"Remove Theme"` distinction, responsive 10-badge Health grid with tooltips, active Obsidian/accent theming across all 5 tabs, and DPR-aware / scaled-pixmap previews.
  - Updated Opacity tab with active-profile + Aurorae slider loading, 4-channel preset classification, inline KDecoration3 active notice, distinct `"Reset Sliders"` vs `"Reset & Apply"`, overlap-free live preview at `360 px`, and updated user manuals.
  - Added post-install `PATH` tip to `scripts/install.sh` and safe empty NoxForge-owned leaf-directory pruning to `scripts/uninstall.sh` and `scripts/uninstall-system.sh`.
- **QA Hardening**:
  - Enabled `-Wall -Wextra` (zero warnings) and full sanitizer coverage across all C++ targets in `CMakeLists.txt`, expanded `kdecoration3_probe` (full `Decoration::init()`/`paint()`/button harness), `applet_backend_probe`, `style_probe`, and `motion_probe`, closed LockScreen/Aurorae/GTK/Union validator gaps, and added `tests/test_v22_1_contracts.py`.

## 22.0.0 — Native Plasma 6.8 / Qt 6.12 Craft & Zero-Hotfix Quality

- **Native C++20 KDecoration3 Window Decoration Plugin (`src/decoration/`)**:
  - Shipped native `org.kde.kdecoration3/io.github.loofiboss.noxforge.so` sharing canonical `src/style/noxforgepalette.h` tokens across Graphite (`NoxForge`) and Obsidian OLED (`NoxForgeObsidian`).
  - Renders pixel-aligned `1 px` borders, top `edgeHighlight`, a `1 px` Forge Notch on active floating windows, and an opt-in `16×2 px` active accent rail, flush maximized/tiled edges, neutral `KDecoration3::DecorationShadow`, and `1.7 px` vector titlebar buttons with reduced-motion-safe transitions.
  - Watches `~/.config/noxforgerc` and `kdeglobals` via `QFileSystemWatcher` for live reload without paint-loop polling or extra KCM binaries.
  - Promoted to complete-system (RPM/Arch) Look-and-Feel default while `scripts/build_store_packages.py` automatically rewrites Portable and KDE Store archives to Breeze + Aurorae v2.
- **Plasma 6.8.4 Union Style Engine 16-Module & RTL Parity (`union/styles/`)**:
  - Expanded `noxforge` and `noxforge-obsidian` to all 16 modular Plasma 6.8.4 CSS files (`global.css`, `application.css`, `delegate.css`, `widgets.css` added; `style.css` converted to pure `@import` hub), plus deterministic `contents/images/{checkmark,indeterminate,radio}.svg` vector glyph masks and dedicated hidden RTL variants (`noxforge-rtl`, `noxforge-obsidian-rtl`).
- **Pure Plasma 6 / Qt 6 Panel-Plasmoid (`src/applet/`, `plasma/plasmoids/`)**:
  - Added opt-in `io.github.loofiboss.noxforge.applet` panel/tray quick-switcher backed by a pure Qt 6 C++ QML module (`Qt6::Core` + `Qt6::Qml`, strict allowlisted arg-list `QProcess`, `QFileSystemWatcher`, zero `plasma5support` dependency, zero raw hex literals in QML).
- **Modular Python Core, Control Center v7, Safe `noxforge-ctl repair` & Doctor Schema 15**:
  - Decomposed Python monoliths into `scripts/noxforge_gen/`, `scripts/noxforge_checks/`, and `tools/noxforge_lib/` (including modular `gui_tabs/`) while preserving 100% backwards-compatible CLI/script entrypoints.
  - Added `noxforge-ctl decoration`, `noxforge-ctl applet`, and safe opt-in `noxforge-ctl repair [--dry-run]` with `.noxforge.bak` preservation, Control Center v7 KDecoration3/Plasmoid/1-click safe repair controls, strictly read-only `noxforge-doctor` **Schema 15** (`kdecoration3Status`, `unionStyleCoverage`, `plasmoidStatus`, `remediations`), and hardened atomic 6-accent propagation across all 25 Ecosystem v4 tools.
- **Zero-Hotfix QA Suite & Tokens Schema 18**:
  - Upgraded `design/tokens.json` to **Schema 18** (`kdecoration3`, `unionV2`, `plasmoid`) and added C++ offscreen probes (`kdecoration3_probe`, `applet_backend_probe`, `widget_behavior_probe`), GTK 3/4 + Plasma 6.8.4 Union CSS linters, and `KF6Svg`/`.svgz` parity guards.

- **Desktop polish**: Centered checked Qt tool-button icons, kept tree-view headers and dates visible, and tightened horizontal Alt+Tab cards around their captions.

## 21.0.6

- Restore native Qt menu hover and submenu navigation in Dolphin and other
  widget applications. Use a one-pixel splitter metric so Dolphin's compact
  status text fits while Qt preserves a larger drag target.
- Reconcile portable install manifests on upgrade and require verified file
  ownership for removal.
- Serialize Control Center writes, defer closing during work, and run Doctor
  asynchronously with a timeout.
- Preserve Fastfetch's original files across preset changes and repeated apply.

## 21.0.0 — Duotone Visual Craft, Aurorae v2, Live Control Core & Ecosystem v4

- **Duotone Visual Craft, Cursors, Audio & Wallpapers**:
  - Upgraded `icons/NoxForge` to Duotone Surface craft across `32x32`, `48x48`, and `64x64` + `482` scalable SVGs (`56` original `apps/`, `30` distinct `mimetypes/`, `28` duotone & 6-accent `places/`), preserving crisp monoline `16x16`/`22x22` symbols and V20 kinetic ladders (`1,052` optical variants).
  - Upgraded `cursors/NoxForge-Cursors` with `4x4` subpixel AA and `1 px` `#050708` contrast halo across `[24, 32, 36, 48, 64]` plus Plasma 6 Wayland `cursors_scalable/` (`368` scalable artifacts).
  - Upgraded `wallpapers/` to true **PNG24** (zero `PNG8` banding), added `16:10` (`2560x1600`, `3840x2400`) & `32:9` (`5120x1440`), added KDE Plasma 6 Dynamic Wallpaper (`images_dark/`), enriched `NoxForge-Obsidian`, and added accent-adaptive `render_accent_wallpaper()`.
  - Upgraded `sounds/NoxForge` to **Tactile Forge Audio v2** (`27` distinct DSP sources across `32` Freedesktop events).
- **Aurorae v2, Plasma Shell SVGs & Look-and-Feel Surfaces**:
  - Upgraded both Graphite and Obsidian Aurorae decorations to **Aurorae v2** (`Shadow=true`, filter-free stepped ambient shadows, flush `decoration-maximized-*` frames, Plasma 6 `metadata.json`, and user-local live accent rail sync).
  - Fixed Plasma SVG chamfered Forge Notch `edge_highlight` and overhauled `notes.svg`, `clock.svg`, `calendar.svg`, `analog_meter.svg`, `glowbar.svg`, and `checkmarks.svg`.
  - Added single-source `contents/osd/Osd.qml`, `contents/osd/OsdItem.qml`, and `contents/systemdialog/SystemDialog.qml` across Graphite and Obsidian Look-and-Feel packages.
- **Complete Qt 6 C++ Style, Modular Union CSS & Deep GTK4/Libadwaita**:
  - Added `CC_Dial`, `CC_MdiControls`, `CC_TitleBar`, `CC_Slider` tickmarks, `CC_SpinBox` per-button hover/press states, `CE_DockWidgetTitle`, `CE_RubberBand`, `CE_HeaderEmptyArea`, `CE_ComboBoxLabel`, `CE_ShapedFrame`, `CE_SizeGrip`, `PE_PanelItemViewRow`, `PE_PanelScrollAreaCorner`, `PE_IndicatorDockWidgetResizeHandle`, `PE_IndicatorToolBarHandle`, `PE_IndicatorToolBarSeparator`, and `PE_FrameTabBarBase` to `libnoxforge6.so`.
  - Replaced `1000 ms` `QSettings` polling with reactive `QFileSystemWatcher` + `ApplicationPaletteChange` caching, added `QLineEdit` / `QAbstractItemView` / per-tab `QTabBar` motion, and expanded the Forge Accent Matrix to **6 WCAG-verified accents** by adding **Forge Crimson** (`#FF8FA3`) and **Titanium Ice** (`#93C5FD`).
  - Expanded Plasma 6.8 Union CSS into 10 modular stylesheets per variant and differentiated GTK 3.0 vs deep GTK 4.0 / Libadwaita CSS (`windowcontrols`, `switch > slider`, `scale`, `viewswitcher`, `statuspage`, `:backdrop`).
- **Control Center v6 & Live Hot-Reload CLI**:
  - Added non-blocking `CommandWorker(QThread)`, native `NoxForge` QStyle dogfooding, true `#000000` Obsidian QSS, 6-accent matrix + WCAG-AA Wallpaper Accent Extractor, Named Presets Manager, Live Surface Preview, Ecosystem search filter, and Fastfetch Kinetic Studio v2 preset selector.
  - Added `reload_running_apps()` (`KGlobalSettings`, `KWin`, `gsettings`, `SIGUSR1` Kitty/Foot/Ghostty, `tmux`, `nvim`), `preset [list|save|apply|delete]`, `accent --from-wallpaper [--sync-wallpaper]`, `fastfetch [--preset main|cyber|minimal]`, Flatpak icon/cursor overrides, and corrected shell completions in `noxforge-ctl`.
- **Ecosystem v4 (25 Tools) & Doctor Schema 14**:
  - Completed Fastfetch Kinetic Studio v2 (`main`, `cyber`, `minimal` + 3 ANSI logos), deepened `neovim` (140+ highlight groups), `vscode` (`semanticTokenColors` + 45+ workbench keys), `firefox`/`zen`/`librewolf` (`userContent*.css` + multi-profile), `discord`/`vesktop`/`equibop`/Flatpak, `starship` (Obsidian variant), and `kitty` (`tab_bar`), and added `bat`, `delta`, `fzf`, `eza`, and `wofi`.
  - Upgraded `design/tokens.json` to **Schema 17** and `tools/noxforge-doctor` to **Schema 14** (removed blind `metadata_version()` fallback; added `qtStyleLoadable`, `kwinBlurStatus`, `gtkImportIntegrity`, `flatpakIconAccess`, `dayNightTimerStatus`, and `configDrift`).

## 20.0.0 — Kinetic Iconography, Multi-Level Status Engine & Ecosystem v3

- **Kinetic Iconography & Multi-Level Status Engine**:
  - Deterministic 10%/20%/25% SVG icon ladders (`battery-*`, `network-wireless-connected-*`, `network-cellular-signal-*`, `display-brightness-*`, `audio-volume-*`, `microphone-sensitivity-*`, including mute & overdrive states) bound to KDE Plasma `ColorScheme` CSS classes.
  - 684 true optical SVGs (`342` at `16x16` + `342` at `22x22`) paired with 404 scalable SVGs and synchronized `index.theme` definitions.
  - 16-frame animated sprite SVGs (`process-working.svg`, `process-syncing.svg`) across `animations/22` plus 8 Plasma Desktop Theme icon sheets per variant (`graphite` & `obsidian`).
- **Control Center v5, Kinetic Icon Studio & Flatpak Support**:
  - Added interactive **Kinetic Icon Studio** in Control Center v5 (`tools/control_center.py`) with animated sprite preview, Battery/Wi-Fi/Volume level slider, optical mode toggle (`16px`/`22px`/`scalable`), and WCAG AA contrast validation.
  - Added `noxforge-ctl icons [--accent hex] [--optical 16|22|auto] [--reset]` and `noxforge-ctl flatpak --enable|--disable|--status`.
- **Plasma 6.8 Union Style Engine & Lock Screen Forge Status Pill**:
  - Expanded `union/styles/noxforge` and `union/styles/noxforge-obsidian` with multi-state SVG button/checkbox/radio icon masks and focus rings.
  - Added token-bound **Forge Status Pill** inside the Plasma 6.8 Lock Screen (`reducedMotion`-safe).
- **Developer Ecosystem v3**:
  - Added reactive Graphite/Obsidian themes with `.noxforge.bak` rollback for **Yazi**, **Lazygit**, **Zellij**, and **Tmux** (18 total supported apps).
- **Doctor Schema 13**:
  - Extended `noxforge-doctor --json` with `iconLevelMatrix`, `animations`, and Ecosystem v3 audits.

## 19.0.0 — KDE Plasma 6.8 Union Style Engine & Wayland Precision

- KDE Plasma 6.8 Union Style Engine (`plasma-union`):
  - Added deterministic generation of `union/styles/noxforge` (Graphite) and `union/styles/noxforge-obsidian` (Obsidian OLED) in `scripts/generate_design_system.py` using Union CSS (`custom-color("kcolorscheme", ...)` and `:is(button, toolbutton, menubaritem, tabbutton)`).
  - Implemented hybrid Union orchestration in `noxforge-ctl`: `switch`, `apply`, and `sync` always synchronize `unionStyle` in `kdeglobals` (`[KDE]`), while `noxforge-ctl union [--enable|--disable|--status|--profile <graphite|obsidian>]` toggles full `widgetStyle=Union` mode vs native `libnoxforge6.so`.
- Plasma 6.8 Wayland Precision, KWin 6.8 CSD & System Monitor:
  - Raised platform baseline to Plasma/KWin 6.8+ on Wayland across `packaging/noxforge.spec`, `packaging/arch/PKGBUILD`, and `distribution/release-manifest.json`.
  - Added reversible KWin 6.8 CSD window rule synchronization (`noxforge-ctl kwin-csd [--enable|--disable|--status]`) in `~/.config/kwinrulesrc`.
  - Generated Plasma 6.8 System Monitor telemetry preset (`apps/systemmonitor/noxforge-telemetry.page`) with `gpu/all/usedVramPercentage` sensor and `noxforge-ctl ecosystem apply systemmonitor`.
- User Fastfetch Preservation:
  - Fastfetch configuration is strictly preserved and never modified automatically by NoxForge, respecting user-defined ASCII logos and fetch modules.
- Control Center v4, Tokens Schema 15 & Doctor Schema 12:
  - Upgraded `tools/control_center.py` to v4 with Plasma 6.8 Union & KWin CSD controls and `Union 6.8` / `Wayland 6.8` health badges.
  - Upgraded `design/tokens.json` to Schema 15 and `tools/noxforge-doctor` to Schema 12 (`unionStyleStatus`, `waylandCompositor`, zero `metadata-unknown` warnings on real installations, and full `NoxForge-Obsidian` wallpaper recognition in desktop and `plasmalogin`).

## 18.0.0 — Libadwaita Parity, Reversible Ecosystem Engine v2 & Dynamic Control Core

- GTK 3/4, Libadwaita & Flatpak Parity:
  - Bound interactive and focus selectors in generated GTK 3.0 and 4.0 CSS (`themes/NoxForge` and `themes/NoxForgeObsidian`) to `@accent_color`, `@accent_bg_color`, `@accent_fg_color`, and `@theme_selected_bg_color`.
  - Replaced partial GTK accent snippets with a managed `@import` + `@define-color` block in `~/.config/gtk-3.0/gtk.css` and `~/.config/gtk-4.0/gtk.css` for full Libadwaita surface and accent parity.
  - Added opt-in `noxforge-ctl flatpak --enable|--disable|--status` orchestration.
- Reversible & Reactive Ecosystem Engine v2:
  - Added automatic `.noxforge.bak` backups before deploying over user configs (`starship.toml`, `fastfetch/config.jsonc`, Firefox `userChrome.css`, etc.) and `noxforge-ctl ecosystem restore [apps...|all]`.
  - Added stateful tracking in `~/.config/noxforge/ecosystem-state.json` and automatic propagation of profile switches (`graphite`/`obsidian`) and custom/matrix accents across deployed ecosystem tools and Konsole profiles.
- Shared Python Core & Control Center v3:
  - Extracted `tools/noxforge_core.py` to unify version resolution, XDG paths, KConfig access, WCAG 2.1 contrast calculation, and dynamic Qt stylesheet generation.
  - Upgraded `tools/control_center.py` and `tools/opacity_gui.py` with live self-theming (`build_qt_stylesheet()`), per-app `Restore Backup` controls, and a Flatpak Theme Override card.
- Tokens Schema 14 & Doctor Schema 11:
  - Upgraded `design/tokens.json` to Schema 14 (`gtk` and `ecosystem` contracts) and `tools/noxforge-doctor` to Schema 11 (`noxforgeCoreStatus`, `gtkChainStatus`, `ecosystemState`).

## 17.0.1 — Authentic Dolphin Grid & Quick Onboarding

- Aligned Dolphin store showcase with authentic Plasma 6 icon grid view and added 1-click `noxforge-ctl apply` onboarding.

## 17.0.0 — Total Single-Source Authority, Dynamic Accent Ecosystem & Portable Integrity

- Upgraded single-source QML generation to Schema 2 across all 6 component pairs (12 variants), Tokens Schema 13, dynamic C++ style selection tinting, Control Center Tab 5 (`Ecosystem & Apps`), and Doctor Schema 10.

## 16.0.0 — Single Source, Kinetic Accessibility & Verified Truth

- Single-Source QML Architecture & Drift-Proof Generator:
  - Established canonical single-source QML templates in `qml/shared/` for Lock Screen (`LockScreen.qml`), SDDM (`Main.qml`), and KWin TabBox Window Switcher (`main.qml`).
  - Added deterministic variant generation pipeline (`scripts/generate_design_system.py`) and schema configuration (`design/qml-variants.json`) generating all 6 variant files across Graphite and Obsidian surfaces with automated `// GENERATED from ...` headers.
  - Added drift prevention step to `scripts/validate.py` and byte-level parity unit tests in `tests/test_qml_variants.py`.
- Kinetic Motion & Accessibility:
  - Respect system animation speed (`Kirigami.Units.longDuration <= 0`, `AnimationDurationFactor <= 0`, or `NOXFORGE_REDUCED_MOTION=1`) across all shared and generated QML surfaces.
  - Implemented 220ms static edge-flash error indicator (`ColorScheme-NegativeText`) replacing horizontal spring shakes under reduced motion in Lock Screen and SDDM.
  - Added accessible roles and descriptions (`Accessible.role`, `Accessible.name`, `Accessible.description`) across authentication password inputs, action buttons, and error banners for screen readers.
  - Added strict WCAG AA 4.5:1 contrast enforcement in `noxforge-ctl accent custom '#RRGGBB'` and Control Center against both Graphite (`#141E25`) and Obsidian (`#000000`) surfaces.
- Guarded Experimental LoofiFaceID Authentication:
  - Implemented non-invasive, guarded face-authentication hooks in single-source SDDM (`Main.qml`) and Lock Screen (`LockScreen.qml`) templates.
  - Safe zero-side-effect fallback to standard password authentication when biometrics or PAM APIs are absent.
  - Strict preservation of the non-applying desktop installation boundary: NoxForge installs no daemons, PAM configs, or system policies.
  - Documented API contract, qualification limits, and troubleshooting in `docs/EXPERIMENTAL_FACE_AUTH.md`.
- Unified Control Center GUI:
  - Unified desktop theme customization into a multi-tab interface (`tools/control_center.py`):
    - Profile & Palette tab (Graphite and Obsidian presets, system notification).
    - Opacity tab (blur, transparency, and background adjustments with preset levels).
    - Accessibility & Motion tab (kinetic reduced-motion simulation and live WCAG AA custom accent contrast calculator).
    - System Health & Diagnostics tab (integrated Doctor audit with one-click refresh).
  - CLI routing support via `--tab <profile|opacity|a11y|health>`.
  - Maintained backward compatibility via `tools/opacity_gui.py` thin launcher shim delegating to `control_center.py --tab opacity`.
  - Added comprehensive headless PySide6 GUI test suite in `tests/test_control_center_gui.py` (`QT_QPA_PLATFORM=offscreen`).
- Diagnostics, Validation & Rolling Contracts:
  - Upgraded `noxforge-doctor` to Schema 9 with automated audits for `qmlVariantDrift`, `reducedMotion` policy, `customAccentContrast`, `faceAuthApi`, and `versionCoherence`.
  - Archived 25 obsolete per-version test suites into `tests/archive/`, reducing pytest run times by >65%.
  - Introduced rolling release contract tests in `tests/test_release_contract.py`.
  - Accelerated `scripts/validate.py` with step progress output, `--only <step>`, and `--list` flags.
  - Added fast CI preflight workflow in `.github/workflows/ci.yml` (<3 min runtime) with zero-ruff hygiene.

## 15.0.0 — Kinetic Signal & Adaptive Motion Suite

- Adaptive FreeDesktop / KDE Current-Color-Scheme Iconography:
  - Embed `<style id="current-color-scheme">` across all 201 scalable SVGs and 288 optical variants (16x16 and 22x22).
  - Native response to active Plasma color schemes using `ColorScheme-Text`, `ColorScheme-Highlight`, `ColorScheme-NeutralText`, and `ColorScheme-NegativeText`.
- Multi-Stage Geometric Wi-Fi & Signal Family:
  - High-precision geometric curves for signal levels: `network-wireless-connected-00`, `25`, `50`, `75`, `100`.
  - Specialized states: `acquiring`, `locked`, `hotspot`, and `disconnected` with 45° Forge Notch negative slash.
  - Complete battery indicator suite: `battery-000` through `battery-100` and charging glyphs.
- Dual-Ring Orbital Radar Busy Widget:
  - Overhaul `busywidget.svg` across Graphite and Obsidian themes to dual concentric orbital radar arcs.
- Kinetic Motion Polish Across Plasma Surfaces:
  - Integrated 220ms damped horizontal error-shake (`errorShakeAnim`, +/-8px -> +/-4px -> 0px) on authentication failure in Lock Screen (`LockScreen.qml`) and SDDM (`Main.qml`).
  - Added live network and battery status badges to lock screen.
  - Fluid bezier curves and tactile elevation in KWin window switcher.
- Control Center GUI Live Visual Hub:
  - Interactive Live Icon & Kinetic Motion Preview canvas previewing Wi-Fi, battery, and audio indicators reflecting dynamic accents.
  - Interactive test trigger for 220ms kinetic error-shake spring animation.
- Diagnostics & Automated Contracts:
  - Upgraded `noxforge-doctor` to Schema 8 with automated `iconAdaptation` audit.
  - Added `tests/test_v15_contracts.py` ensuring contract adherence across all release gates.
  - Updated dedicated application icons for Control Center and Opacity Configurator in hicolor icon theme.

## 14.0.2 — Opacity Configurator Stability & Desktop Theme Crash Fix

- Fix KDE Plasma 6 System Settings crash (`SIGSEGV` in `KSvg::ImageSet`):
  - Prevent `noxforge-opacity` from classifying hollow/empty user directories as valid local themes.
  - Require valid metadata (`metadata.json` or `metadata.desktop`) and Aurorae assets (`decoration.svg` or `themerc`) before treating a directory as `user-local`.
  - Fix `ensure_user_copy` to safely clean up hollow directory shells and clone complete theme assets from `/usr/share/plasma/desktoptheme` and `/usr/share/aurorae/themes`.
  - Prevent writing customization receipt (`.noxforge-customization.json`) to incomplete directories lacking metadata.
  - Add regression unit tests in `tests/test_opacity.py` verifying fallback and self-healing behavior.

## 14.0.1 — Store Assets Refresh & Fluid TabBox Switcher

- KWin TabBox Window Switcher:
  - Fixed non-responsive cycling under Alt+Tab by implementing bidirectional index synchronization (`tabBox.currentIndex`) with `Connections` signal handling.
  - Added smooth mouse wheel and touchpad scrolling support with wrap-around item cycling via `WheelHandler`.
  - Added outer dialog and list keyboard navigation for arrow keys (Left/Right/Up/Down) and Tab/Backtab with full RTL support.
  - Enhanced fluid motion: active card tactile elevation (`scale: 1.03`), icon scale bounce (`scale: 1.08`), kinetic expanding accent indicator bar, and centered viewport range alignment (`preferredHighlightBegin`).
  - Added interactive mouse hover feedback (`tokens.surfaceHover` and `tokens.edgeHighlight`).
  - Maintained full parity across both Graphite and Obsidian TabBox variants (`io.github.loofiboss.noxforge.desktop` and `io.github.loofiboss.noxforge.obsidian.desktop`).
- Visual Assets & Store Presentation:
  - Fully regenerated high-resolution marketing and gallery screenshots across all 6 showcase slots for KDE Store / OpenDesktop and GitHub repository.
  - Added updated store hero banners (1280x640, 1920x1080), social preview banners, store icon (400x400), and store thumbnail (480x380).

## 14.0.0 — Unified Control Suite & Full Ecosystem Parity

- True Obsidian OLED Parity & Dual-Stack Architecture:
  - Add dedicated Obsidian lock screen in look-and-feel package (`io.github.loofiboss.noxforge.obsidian.desktop`).
  - Add dedicated Obsidian TabBox KWin switcher (`io.github.loofiboss.noxforge.obsidian.desktop`).
  - Real-time dynamic accent matrix with high-contrast electric lime notches across both palettes.
- Qt 6 C++ Style Engine:
  - Add dynamic QMenu item sizing, paddings, and font metrics preventing text clipping or truncation across high-DPI displays and scaling factors.
  - Implement high-contrast dynamic toggle switches with clear visual states and smooth transitions.
- Unified Control Suite:
  - Add `noxforge-ctl` CLI command supporting palette inspection, instant switching, automated scheduling, and doctor validation.
  - Add PySide6/Qt 6 NoxForge Control Center GUI (`noxforge-ctl gui` / desktop launcher) integrating palette switching, opacity/blur customization, and diagnostics.
  - Add systemd user timer for automatic diurnal palette transitions.
- Extended Ecosystem Parity:
  - Add themes and syntax definitions for Zed editor, btop, Starship prompt, Fastfetch, Firefox userChrome, and Discord.
- Tooling & Packaging:
  - Upgrade `noxforge-doctor` to Schema 7 with automated desktop configuration alignment (`--apply-sync [graphite|obsidian]`).
  - Re-qualify Fedora 44 RPM/SRPM, Arch Linux PKGBUILD, portable bundle, and 18 release artifacts.

## 13.0.2 — Opacity Configurator Stabilization & System Coherence

- Eliminate deprecated `org.kde.PlasmaShell.refreshCurrentShell` D-Bus call to prevent SIGSEGV crashes on theme reload in Plasma 6 / Qt 6.
- Distinguish user opacity overrides from duplicate conflicts in `noxforge-doctor` (`[info: duplicate-customized]`), keeping edition status `ok`.
- Robust SVG attribute injection fallback and complete opacity token parsing (including percentages and scientific notation).
- Active Plasma desktop wallpaper sampling with `XDG_CONFIG_HOME` resolution and percent-encoded URL decoding.
- 60fps simulated frosted glass blur with center-cropped wallpaper geometry alignment and painter brush state cleanup.
- High-DPI display scaling protection with `QScrollArea`, guaranteed slider heights, and cooperative thread termination safety.

## 13.0.1 — Opacity & Transparency Configurator

- Add `noxforge-opacity` CLI utility and Qt 6 GUI configurator for customizing panel, popup, and Aurorae window decoration transparency levels.
- Add desktop entry `io.github.loofiboss.noxforge.opacity.desktop` for system application launcher integration.
- Presets (`solid`, `original`, `frost`, `glass`, `ultra`) and fine-grained percentage sliders with 60fps real-time desktop preview.
- Direct integration with KDE Desktop Effects (Blur settings) for optimal contrast on transparent surfaces.
- Package integration into Fedora RPM (COPR), portable bundle, and companion store packages.

## 13.0.0 — True Obsidian OLED Parity & Dual-Stack Architecture

- Full Obsidian Plasma Style and dedicated Global Theme (`io.github.loofiboss.noxforge.obsidian.desktop`).
- Obsidian Aurorae window decoration with 6px border and electric-lime active notch.
- Dynamic runtime-adaptive Qt 6 C++ style (`noxforgestyle.so`) seamlessly switching between Graphite and OLED black.
- `NoxForge-Obsidian` (16:9 4K) and `NoxForge-Obsidian-Ultrawide` (21:9) vector wallpapers and SDDM Obsidian theme.
- Official Neovim (Lua) and Helix (TOML) syntax themes in both Standard and Obsidian palettes.
- Tokens Schema 9 dual-palette authority and Doctor Schema 6 with palette desynchronization diagnostics.
- Synchronized CMake, RPM, Arch, portable, and companion KDE Store packages.

## 12.0.1 — Aurorae Decoration Border Fix

- Fix Aurorae window decorations appearing as thick black borders on Fedora/KWin
  by disabling synthetic shadow and explicitly setting zero padding to match
  the solid 6px border design.
- Re-qualified Store packages, portable edition, RPM packaging, and runtime evidence.

## 12.0.0 — Ecosystem & App Parity

- GTK 3/4 themes, KSyntaxHighlighting themes, and VS Code/Cursor themes in
  standard and Obsidian palettes.
- Ghostty, Alacritty, Kitty, and Foot terminal configurations.
- Doctor schema 5 with ecosystem discovery and read-only Flatpak theme access
  guidance.
- Synchronized CMake, RPM, Arch, portable, and Store package contracts.

## 11.0.0 — Deep Focus & System Completeness

- Complete native Qt 6 style primitives, official Konsole themes, and the
  Obsidian true-black companion palette.

## 10.0.0 — Everyday Precision

- Fix system removal when CMake writes a final manifest entry without a newline.
- Doctor schema 3 with isolated version discovery and edition-specific guidance.
- Component precedence, duplicate/conflict findings, and actionable read-only reports.
- Refined focus visibility, surface distinction, and composited text contrast.
- Media validation for paths, PNG dimensions, and documented provenance.
- V10 isolated lifecycle and visual evidence; unavailable physical and live Arch
  session qualification remain pending rather than inheriting v9 results.

## 9.0.0

- Fedora 44 PLM wallpaper integration without unsupported custom-greeter claims.
- Doctor JSON schema 2 with stable, read-only login-surface diagnostics.
- System Coherence graphite hierarchy and refined 16/22 px optical icons.
- Manifest schema 2 login-manager compatibility model and packaging boundaries.
- V8 migration preservation for Plasma, panel, wallpaper, PLM, and SDDM settings.

## 8.0.0

- Forge Identity editions and manifest-driven artifact graph.
- Correct KDE package roots and deterministic Store validation.
- Portable install, uninstall, migration boundary, and edition doctor.
- Three selectable wallpaper packages and compact V8 media provenance.
- Fedora and Arch packaging documentation.

Historical release notes remain under `docs/releases/` and are not current
compatibility claims.
