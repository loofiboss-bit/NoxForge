# Troubleshooting NoxForge 22

## Collect a read-only report

```bash
noxforge-doctor --json
# or for portable:
"${XDG_DATA_HOME:-$HOME/.local/share}/noxforge/bin/noxforge-doctor" --json
```

The report includes package/component discovery, the edition object, active
names that can be read safely, the stable `loginSurface` object, and a concise
session summary. It never writes
files, changes settings, applies a theme, clears caches, restarts services, or
requests privileges.

## Edition is mixed or incomplete

Read Schema 15 `issues`, `remediations`, `edition.missingMandatory`, and each component's
`effectivePath` and `shadowedPaths`. Text output uses the same findings. Inspect available
remediations with `noxforge-ctl repair --list`, preview changes with `noxforge-ctl repair --dry-run`,
apply with `noxforge-ctl repair`, or undo config changes cleanly with `noxforge-ctl repair --rollback`.

| Finding | Interpretation and next action |
| --- | --- |
| `missing-required` | Install the named Store dependency, rerun the matching portable installer, or repair the system package according to `edition.kind`. |
| `duplicate-identical` | Equivalent copies are present; review the shadowed path before removing an unwanted copy with its matching uninstaller or package manager. |
| `duplicate-conflict` | Payloads differ, even if versions match; retain the intended installation and remove only the identified conflicting copy. |
| `duplicate-unknown` | Contents could not be compared; inspect permissions and the listed paths before deciding what to remove. |
| `mixed-versions` | Reinstall the affected components from the same candidate or release. |
| `version-incoherence` | Installed components report differing versions; run package update or reinstall matching components. |
| `qml-variant-drift` | Installed variant QML files deviate from the canonical single-source generator. Re-run `scripts/generate_design_system.py` or reinstall the package. |
| `custom-accent-low-contrast` | The active custom accent color fails the WCAG AA 4.5:1 minimum contrast requirement on graphite or obsidian canvases. Adjust accent via `noxforge-ctl accent custom '#RRGGBB'` or Control Center. |
| `metadata-unknown` | Version metadata is unavailable; this informational finding alone does not make a component broken. |

A standalone component does not require the full suite. A Global Theme has
its declared component dependencies; portable and system editions require their
respective component sets, including GTK, syntax, editor, terminal, Obsidian,
and Konsole assets. Schema 15 audits native KDecoration3 plugin readiness
(`kdecoration3Status`), 16-module + RTL Plasma 6.8.4 Union CSS coverage
(`unionStyleCoverage`), opt-in Panel-Plasmoid integrity (`plasmoidStatus`),
structured repair proposals (`remediations`), Kinetic multi-level SVG ladders
(`iconLevelMatrix`), 16-frame sprite animations (`animations`), Plasma 6.8
Union integration (`unionStyleStatus`), QML variant synchronization (`qmlVariantDrift`),
motion policies (`reducedMotion`), and experimental face authentication (`faceAuthApi`).
Doctor also reports selected palette variants through
`paletteSynchronization`; a `palette-desynchronization` issue means detected
NoxForge surfaces use mixed Graphite and Obsidian variants. You can quickly
align your configuration (including GTK 3/4, Konsole, and active decoration mode) using
`noxforge-doctor --apply-sync graphite` or `noxforge-doctor --apply-sync obsidian`, or via
`noxforge-ctl sync --profile {graphite|obsidian}` / `noxforge-ctl switch {graphite|obsidian}`.
The `ecosystem.flatpakThemesOverride` field reports whether Flatpak applications
have read-only access to the theme data root. Native Qt and login assets are
not portable requirements. An active
`widgetStyle=NoxForge` without the native plugin requires selecting Breeze or
installing the complete system package.

Do not infer the active Qt plugin from candidate file paths: its
`effectivePath` remains null. Doctor reports discovery, not runtime loader
proof. Never remove all user-local theme directories to resolve one finding.

## Inspect an isolated installation

```bash
noxforge-doctor --root /absolute/path/to/stage --json
```

`--root` reads version markers only inside that root. `expectedVersion: null`
means no valid marker was found; it never substitutes the source checkout's
version. Host session settings and runtime scale are not queried for a stage.

## System Settings does not refresh

Close and reopen System Settings, then log out and back in if discovery remains
stale. Cache removal is not part of installation or diagnosis. Verify the
selected components individually because KDE stores them in separate roots.

## Dolphin context menu and status bar

The native Qt style in 21.0.6 enables pointer tracking in context menus.
If hover is missing, compare on Breeze and verify which NoxForge plugin Qt
loads in a disposable session with `QT_DEBUG_PLUGINS=1`.

If long status text is shortened in Dolphin, choose the full-width status bar
in Dolphin's Status and Location Bars settings. The compact mode still elides
text when the view is too narrow. Dolphin also has an
[upstream compact status bar fix](https://github.com/KDE/dolphin/commit/2eaa4a974a1f5c9fd93188019f67444bbcdb484a)
after 26.08.3.

Dolphin gets **Open Folder With** and its plural form from KDE KIO. The Swedish
KIO 6.32 catalog on Fedora 45 falls back to English for this entry. For KDE
localization triage, start Dolphin in Swedish, select one folder (then two),
and open the context menu with applications registered to open folders.
Compare the submenu under Breeze and NoxForge. The relevant KIO translation
context is `@title:menu`.

## Login surface is available but not selected

This is not an installation failure. For active PLM, `loginSurface` reports the
effective wallpaper after applying `/usr/lib` defaults, `/etc/plasmalogin.conf`,
and sorted `/etc/plasmalogin.conf.d` overrides. Select NoxForge Quiet manually
if desired. For active SDDM, the object reports the effective `Current` theme.
If PLM is active, an installed NoxForge SDDM theme remains only an available
compatibility asset.

## Roll back safely

Select a known-good Global Theme, application style, decoration, icons, cursors,
sounds, wallpaper, and login surface (if explicitly selected) before removal.
Portable rollback is file-precise:

```bash
./scripts/uninstall.sh --user --dry-run
./scripts/uninstall.sh --user
```

If the portable ownership manifest is missing, removal leaves the existing
files in place. Recover a verified manifest from the original installation
before removing its components. Inspect files left by older installers
individually, including icons retained after an earlier upgrade.

Fedora rollback is package-owned:

```bash
sudo dnf remove --no-autoremove noxforge
```
