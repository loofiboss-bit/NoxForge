# NoxForge 22.1.0 — Craft, Visual Polish, Stability & Logical UX

This plan records the NoxForge `22.1.0` minor release scope and phased
implementation sequence built on the `v22.0.0` baseline across Fedora 44/45 and
Arch KDE Plasma/KWin `6.8.4+` and Qt `6.11–6.12+` (Wayland). Version `22.1.0`
preserves Tokens Schema 18, Doctor Schema 15, the three-edition packaging model
(`store`, `portable`, `complete-system`), symlink-free Plasma packages, and the
non-applying installation boundary while fixing 35+ audited bugs, contrast and
6-accent coherence defects, stability risks, and usability friction points.

## Release pillars

1. **Native C++20 Craft & Stability (`src/style/`, `src/decoration/`, `src/applet/`):**
   - Fix `CC_ScrollBar` 32-bit `int` thumb overflow UB (`qint64`), propagate live
     `AnimationDurationFactor` reloads to already-polished widgets, fast-path
     `refreshConfigCache()` on watched configs, and guard `NoxForgeMotion`
     `QEvent::Enter` with `widget->isEnabled()`.
   - Fix `CE_ProgressBarLabel` white-on-cyan contrast (two-pass clipped ink),
     solid `PE_IndicatorRadioButton` dot, `CE_MenuItem` label elision, Obsidian
     `DefaultButton` hover and visible focus stroke, clipped `CC_SpinBox`
     hover/RTL separator, disabled input surfaces, and native Qt 6 `HighContrast`
     preference support.
   - Harden KDecoration3 narrow-window button clipping, RTL caption elision
     (`Qt::ElideRight`), disabled button hover suppression, `ContextHelp` `?`
     glyph, `AnimationDurationFactor` scaling, and `DecorationResolvedColors`
     caching.
   - Harden `AppletBackend` non-blocking timeout `QProcess` cleanup, `gui` error
     clearing, synchronous `FailedToStart` status, debounced `preferences.json`
     watcher reload, and direct `#RRGGBB` `setAccent()` support.

2. **Dynamic 6-Accent Coherence & QML/CSS Craft (`plasma/`, `kwin/`, `look-and-feel/`, `sddm/`, `union/`, `themes/`):**
   - Rebind accent-bearing Plasma DesktopTheme SVG semantic recipes (`progress`,
     `selected`, `focus`) to KF6Svg-dynamic `ColorScheme-Highlight` /
     `ColorScheme-ButtonFocus` across Graphite and Obsidian.
   - Upgrade generated `Tokens.qml` to Qt 6 `import QtQuick`, expose per-accent
     `surfaceSelected` tokens in Panel-Plasmoid, and replace fixed button widths.
   - Wire dynamic `Kirigami.Theme.highlightColor` (with `Tokens.qml` fallback)
     across KWin TabBox and Look-and-Feel overlays (`LockScreen`, `Osd`, `Logout`,
     `SystemDialog`); fix TabBox `model.activate` guard, RTL key parity,
     `"Minimized"` contrast, and `MotionPolicy.qml` `shortDuration` divisor.
   - Remove hardcoded fake `network-wireless-100`/`battery-100` icons from
     LockScreen `forgeStatusPill` while keeping honest lock/auth/`CAPS LOCK`
     state, RTL `LayoutMirroring`, clipped Forge Notch, and error reset on edit;
     fix `OsdItem.qml` fractional `real` value & compact icon-only layout; fix
     SDDM `Column` anchor warning, `sddm` guards, active session name, and
     `config.showClock`.
   - Fix Union RTL `overrides.css` header/footer `inlinemessage` specificity,
     `check.css` checked-disabled masks, focus ring visibility, `textarea`
     `min-height`, and GTK 3/4 `:dir(rtl)` + GTK 4 `prefers-reduced-motion` +
     semantic `@define-color` variables.

3. **Tools Stability, Config Safety & CLI/Doctor/Ecosystem Parity (`tools/`):**
   - Prevent read-only `manage_decoration("status", profile=...)` from mutating
     `kwinrc`/`noxforgerc`, preserve custom Aurorae opacity across accent
     changes, preserve `"system"` accent mode across `sync`/presets/`export`/
     `import`, preserve `@charset` in GTK sync, harden Day/Night schedule parsing
     and `%` escaping, and align `NOXFORGE_REDUCED_MOTION` parsing.
   - Restrict `ecosystem apply all` / "Deploy All Detected Themes" to detected
     applications by default (with `--include-undetected` CLI opt-in), forward
     explicit `profile`/`accent_hex` to `manage_fastfetch()`, and expose
     `hasOriginalBackup`.
   - Add `noxforge-ctl repair --list` & `--rollback`, accurate `stale-svg-cache`
     status, enriched `noxforge-ctl status`, fixed zsh completions, real GTK
     `@import`/`@charset` validation, unified `noxforge-doctor --apply-sync`,
     and `noxforge_core` timeouts + `space_around_delimiters=False`.
   - Fix `noxforge-opacity --gui` flag forwarding and harden Plasma reload
     recovery against Breeze `"default"` fallback.

4. **Control Center v7, Opacity GUI & Portable Lifecycle Polish:**
   - Keep the 5-tab Control Center layout while replacing whole-window freezes
     with scoped action disabling + progress/cancel feedback, adding Tab 1 Custom
     Accent sync, debounced KWin/systemd controls, confirmations on destructive
     or overwrite operations, full Obsidian/accent token styling, DPR-aware SVGs,
     cached wallpaper thumbnails, responsive Health badges with tooltips,
     `"Show Detected Only"` Ecosystem filtering, and accurate Opacity slider sync
     + KDecoration3 notice.
   - Add post-install `PATH` guidance in `scripts/install.sh` and safe empty
     NoxForge-owned leaf directory pruning in `scripts/uninstall*.sh`.

5. **Zero-Hotfix QA Hardening & Release Gate:**
   - Enable `-Wall -Wextra` and sanitizer parity across C++ targets, add
     `kdecoration3_probe` paint/geometry coverage, `applet_backend_probe` real
     watcher/timeout tests, `style_probe`/`motion_probe` visual & live-motion
     regression probes, close LockScreen/Aurorae/GTK/Union validator gaps, add
     `tests/test_v22_1_contracts.py`, and pass `scripts/release-check.py` against
     the `v22.0.0` baseline.

## Sequential phases

0. **Scope, Branch & Release Contract** — branch `feat/v22.1-craft-stability-ux`
   from `v22.0.0`, bump `VERSION` to `22.1.0`, author `docs/NOXFORGE_V22_1_PLAN.md`,
   and align `distribution/release-manifest.json` and `docs/evidence/v22.1/`.
1. **Native C++20 Craft** — harden `src/style/`, `src/decoration/`, and `src/applet/`.
2. **Dynamic 6-Accent Coherence & QML/CSS Polish** — update Plasma SVG contracts,
   Plasmoid, TabBox, Look-and-Feel, SDDM, Union CSS, and GTK CSS generators.
3. **Tools Stability & CLI/Doctor/Ecosystem Parity** — fix `noxforge_core.py`,
   `desktop.py`, `ecosystem.py`, `repair.py`, `completions.py`, `doctor_checks.py`,
   `noxforge-ctl`, `noxforge-doctor`, and `noxforge-opacity`.
4. **Control Center v7 & Opacity GUI Polish** — fix responsiveness, Obsidian/accent
   theming, confirmations, Opacity slider sync, and user manuals.
5. **Portable Lifecycle Polish** — refine `scripts/install.sh` and
   `scripts/uninstall*.sh`.
6. **Zero-Hotfix QA, Packaging & Local Release Gate** — enable `-Wall -Wextra`,
   expand C++/Python/CSS/QML regression gates, refresh `docs/evidence/v22.1/`,
   and pass `scripts/release-check.py`.
