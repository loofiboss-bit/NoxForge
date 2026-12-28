# NoxForge doctor

`noxforge-doctor` is read-only. The portable invocation is
`$XDG_DATA_HOME/noxforge/bin/noxforge-doctor`; the complete-system invocation
is `/usr/bin/noxforge-doctor`.

Use `--json` for automation and `--root /absolute/staged/root` for an isolated
package tree or a portable data root. JSON schema 7 includes the top-level
`loginSurface`, `edition`, and `paletteSynchronization` objects.
`loginSurface` contains:

- `manager`: `plasmalogin`, `sddm`, `other`, or `not-detected`;
- `serviceState`: `active`, `inactive`, `unknown`, or `not-applicable`;
- `integration`: `wallpaper`, `custom-theme`, or `none`;
- `asset`, `available`, `selected`, and `status`.

The `edition` object contains:

- `kind`: `component`, `portable`, `complete-system`, `mixed`, or `absent`;
- `status`, capabilities, user/system shadowing, and wallpaper variants;
- `missingMandatory`, which excludes Qt and login-manager assets for component
  and portable editions.

An active `widgetStyle=NoxForge` without the native plugin is an action-required
`mixed` state. An unselected login wallpaper or SDDM theme is valid and does
not make an installation incomplete. With active PLM, an installed SDDM theme
is reported only as a compatibility capability. PLM settings are read with
`/usr/lib` defaults first and `/etc` overrides last.

The doctor never applies a theme by default, writes KDE or login-manager configuration,
asks for privileges, or claims unavailable physical evidence. System-service
queries time out and degrade to `unknown` instead of blocking the report.

## Schema 15 diagnostics (v22.0.0 – v22.1.0)

Schema 15 extends Schema 14 while keeping `noxforge-doctor` strictly read-only by default:
- `kdecoration3Status`: Discovers `org.kde.kdecoration3/io.github.loofiboss.noxforge.so` across plugin paths (including shadowed copy detection), inspects active `[org.kde.kdecoration2]` bindings, reports `aurorae-fallback` cleanly on Portable installs, and flags `missing-plugin` if `library=io.github.loofiboss.noxforge` is configured without the plugin.
- `unionStyleCoverage`: Audits all 16 Plasma 6.8.4 Union CSS modules, 3 vector SVG masks (`checkmark.svg`, `indeterminate.svg`, `radio.svg`), and both RTL variants (`noxforge-rtl`, `noxforge-obsidian-rtl`).
- `plasmoidStatus`: Audits the opt-in `io.github.loofiboss.noxforge.applet` package for metadata coherence, zero symlinks, zero `plasma5support` imports, and Qt 6 QML backend plugin presence.
- `gtkImportIntegrity`: Verifies every `@import url("file://...")` target exists **and** appears before any CSS style rules (after optional leading `@charset`), reporting `status: "misordered"` with `misorderedImports` when user CSS rules precede the NoxForge `@import`.
- `remediations`: Emits structured `{id, severity, title, safeAutoFix, command}` records consumable by `noxforge-ctl repair [--list|--dry-run|--rollback]` and Control Center v7's 1-click Safe Repair workflow.

## Schema 14 diagnostics (v21.0.0)

Schema 14 hardens version metadata extraction (removing the blind `expected` fallback so `metadata-unknown` genuinely detects missing headers across all component formats) and adds six live/staged health checks:
- `qtStyleLoadable`: Verifies `libnoxforge6.so` presence and read accessibility.
- `kwinBlurStatus`: Audits `kwinrc` blur plugin enabled state, blur strength, and noise strength.
- `gtkImportIntegrity`: Verifies every `@import url("file://...")` line in user `gtk-3.0/gtk.css` and `gtk-4.0/gtk.css` points to an existing theme file.
- `flatpakIconAccess`: Checks `~/.local/share/flatpak/overrides/global` for read-only access to `xdg-data/themes`, `xdg-data/icons`, `xdg-data/cursors`, and `xdg-config/gtk-{3,4}.0`.
- `dayNightTimerStatus`: Reports whether `noxforge-daynight.{timer,service}` are installed and active.
- `ecosystemState.configDrift` & 25-tool `ecosystem.themeTemplates`: Audits all 25 Ecosystem v4 templates (including `bat`, `delta`, `fzf`, `eza`, `wofi`, and Fastfetch Kinetic Studio v2) and flags missing deployed files.

## Schema 13 diagnostics (v20.0.0)

Schema 13 extends Schema 12 with Kinetic Iconography, optical size matrix, and animated sprite audits:
- `iconLevelMatrix`: Audits the deployed `NoxForge` icon theme for multi-level SVG completeness across battery (charging/discharging 10% ladders), Wi-Fi, signal, brightness, microphone, and volume (20%/25% ladders + mute/overdrive), true `16x16` and `22x22` optical directories, and synchronized `index.theme` structure.
- `animations`: Verifies presence and structure of 16-frame sprite animations (`process-working.svg`, `process-syncing.svg`) in `animations/22`.
- Full recognition of Ecosystem v3 application states (`Yazi`, `Lazygit`, `Zellij`, `Tmux`, plus all prior integrations) in `ecosystemState` alongside `gtkChainStatus`, `unionStyleStatus`, and `waylandCompositor`.

## Schema 12 diagnostics (v19.0.0)

Schema 12 introduces KDE Plasma 6.8 Union Style Engine and Wayland compositor diagnostics alongside deterministic version propagation across all packaged components:
- `unionStyleStatus`: Reports installed Union style packages (`noxforge`, `noxforge-obsidian`), active `kdeglobals` `widgetStyle` and `unionStyle`, whether `plasma-union` is available, and whether the session is in `hybrid` (`widgetStyle=NoxForge` + `unionStyle=noxforge*`) or `full-union` (`widgetStyle=Union`) mode.
- `waylandCompositor`: Reports session type (`wayland`), KWin version (`>= 6.8`), and KWin 6.8 CSD rule synchronization status (`kwinCsdRuleConfigured`).
- Zero false-positive `metadata-unknown` warnings on real installations by inheriting package version authority from `noxforge/VERSION` when individual asset formats (`.colors`, `.theme`, `.toml`, `.lua`) do not embed version headers.
- Full recognition of all 5 NoxForge wallpapers (`NoxForge`, `NoxForge-Quiet`, `NoxForge-Ultrawide`, `NoxForge-Obsidian`, `NoxForge-Obsidian-Ultrawide`) across both desktop `plasma-org.kde.plasma.desktop-appletsrc` and Plasma 6.8 `plasmalogin` (`plasma-login-manager`).

## Schema 9–11 diagnostics

Schema 9 introduces comprehensive checks for QML variant synchronization,
kinetic reduced-motion policies, custom accent contrast, experimental face authentication,
and cross-component version coherence:
- `qmlVariantDrift`: Verifies that installed QML variant files (SDDM, LockScreen, TabBox) remain byte-for-byte identical to what the canonical generator (`scripts/generate_design_system.py`) produces from `qml/shared/`.
- `reducedMotion`: Audits active motion policy (`respect-system`, `NOXFORGE_REDUCED_MOTION`, and `AnimationDurationFactor`).
- `customAccentContrast`: Audits active custom accent colors for mathematical relative luminance and enforces WCAG AA 4.5:1 minimum contrast on graphite and obsidian canvases.
- `faceAuthApi`: Audits SDDM theme configuration and system PAM module presence for experimental LoofiFaceID integration.
- `versionCoherence`: Reports detected component versions and highlights any divergent legacy copies.

Schema 9 also retains all prior diagnostics: discovers the standard and Obsidian Konsole schemes, GTK 3/4 themes,
Kate/KWrite syntax themes, packaged terminal/editor assets, and the
Obsidian Plasma Style, Aurorae, wallpapers, SDDM theme, Neovim, Helix,
Zed, btop, Starship, Firefox, and lock screens. The `ecosystem.flatpakThemesOverride` field reports whether Flatpak applications
have a read-only `xdg-data/themes` override. The doctor also reports
fractional scaling factors when the inspected root provides them.

The `--remediation-plan` option emits non-destructive shell guidance and preserves
the report's status-derived exit code; it never claims that a suggested action
was executed.

The `--apply-sync [graphite|obsidian]` option delegates to the unified
`noxforge-ctl sync` (`sync_desktop()`) pipeline to align color scheme, Plasma
style, window decorations (preserving native KDecoration3 vs Aurorae v2),
TabBox, splash screen, wallpaper, GTK 3/4 (`@charset`-safe), Konsole, and
tracked ecosystem apps to the designated palette.

`paletteSynchronization.status` is `synchronized`, `desynchronized`, or
`not-active`. Its `targets` object reports detected variants for active color
scheme, Plasma Style, Aurorae, splash, and wallpaper surfaces. A
`palette-desynchronization` issue is a warning to review those selections.
The remediation plan can print suggested commands for either palette, but it
does not change settings. The native Qt plugin is discovered as an installed
component; filesystem discovery does not prove which plugin Qt loaded.

Each component exposes ordered `paths`, `effectivePath`, `shadowedPaths`,
`copyVersions`, `metadataStatus`, and `duplicateStatus`. Data components use
user data followed by ordered absolute `$XDG_DATA_DIRS` entries (default
`/usr/local/share:/usr/share`) precedence. User paths are
shown relative to `$XDG_DATA_HOME` to avoid exposing account names. Native Qt
plugin paths are discovered candidates; `effectivePath` is null because the
loader's choice is not inferred from filesystem presence.

`duplicateStatus` is `none`, `identical`, `conflict`, `customized`, or `unknown` for data
components and `not-applicable` for native plugin candidates. Identical payload
copies are warnings; differing payloads fail even when version strings match unless
the difference is a valid user customization (e.g. customized SVG opacity with matching
component version metadata), in which case `duplicateStatus` is `customized`.
An unreadable comparison remains unknown. Review the listed shadowed copies
manually; doctor never removes them. `metadataStatus: unknown` is informational,
including component formats without version metadata.

`issues` contains `code`, `component`, `severity`, and `message`. Codes are
`duplicate-identical`, `duplicate-conflict`, `duplicate-customized`, `duplicate-unknown`,
`metadata-unknown`, `mixed-versions`, `missing-required`, and
`palette-desynchronization`. Text output renders the same issues and paths.
Error issues yield exit status 1; warnings and informational issues alone do
not fail an otherwise valid installation.

A standalone component is valid without the rest of the suite. The global theme
requires the portable component set, matching its Store dependency declaration.
A portable manifest or installer ownership marker requires that set. A native
plugin or installed `noxforge/release-manifest.json` identifies a system edition
and requires that set plus the native plugin. Optional login assets do not fail those editions.
The next action names Store components, the portable installer, or the system
package manager according to the detected edition.

`--root` never reads the source repository's VERSION or host session settings.
Only VERSION markers inside the inspected root are used; missing or invalid
markers produce `expectedVersion: null`. Staged session fields are
`not-applicable`; runtime scales and active configuration are not queried.
