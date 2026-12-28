# Manual qualification

Capture evidence for each release candidate. The current versioned record is
under `docs/evidence/v22.1/`, with the visual index at `media/manifest.json`.
Record automated results in the [qualification summary](evidence/v22.1/automated-gate.md).
Offscreen, generated, and composited material is never
reported as live evidence.

## 22.1.0 Craft Polish, Dynamic 6-Accent Coherence & UX cases

- **Qt 6 Style (`libnoxforge6.so`)**: Open Dolphin, System Settings, and `noxforge_widget_gallery` in Graphite and Obsidian OLED; verify `CE_ProgressBarLabel` dark-ink contrast over cyan fill (zero text halo), solid checked radio dots, visible Tab focus rings on Obsidian primary buttons, elided long menu labels without shortcut collisions, crisp SpinBox corners/RTL separator, immediate live reload when toggling KDE Animation Speed to `Instant` (`AnimationDurationFactor=0`), and enhanced borders under High Contrast (`NOXFORGE_HIGH_CONTRAST=1`).
- **Dynamic 6-Accent Coherence**: Switch across Cyan, Violet, Amber, Crimson, Ice, Custom Hex, and System accent via Control Center or Panel-Plasmoid; confirm Plasma panel switches/sliders/scrollbars/task indicators, Panel-Plasmoid selected pills, Alt+Tab TabBox highlight, and OSD progress bar update away from Lime immediately.
- **KDecoration3 & Aurorae Opacity**: Resize a KDecoration3 window down to minimum width and confirm titlebar buttons clamp and clip cleanly without overflow; verify disabled buttons ignore hover and `ContextHelp` renders `?`. Set custom Aurorae opacity with `noxforge-opacity --aurorae`, then switch accent and verify custom titlebar opacity is preserved.
- **Control Center v7 & Opacity UX**: Confirm opening Control Center does not rewrite `kwinrc` or trigger KWin flicker; run Doctor from Tab 4 and verify tabs remain browsable with statusbar progress bar + `Cancel`; verify Obsidian mode has zero leftover Graphite/Lime colors across all 5 tabs and Health badges never clip at `880×640`; test Ecosystem `"Show Detected Only"`, `"Deploy All Detected Themes"` (zero configs written for uninstalled tools), and confirmations on `"Restore All Backups"` / `"Import Preset…"`; test `noxforge-opacity --gui -t obsidian` and confirm KDecoration3 notice + slider sync.
- **LockScreen, OSD & SDDM**: Trigger volume/brightness OSD (fractional and icon-only states); lock session (`Meta+L`) and confirm `forgeStatusPill` has no fake Wi-Fi/battery icons, Forge Notch is clipped inside the password box, and typing clears red error styling; preview SDDM (`sddm-greeter-qt6 --test-mode`) to verify zero `Column` anchor warnings, visible active session name, and `showClock` toggling.
- **CLI & Repair**: Verify `noxforge-ctl status`, `noxforge-ctl repair --list`, `noxforge-ctl repair --dry-run`, `noxforge-ctl repair --rollback --dry-run`, and `noxforge-doctor --json`.

## 22.0.0 Native Plasma 6.8.4 / Qt 6.12 Craft cases

- **Native KDecoration3**: In an isolated Fedora 45 Plasma/KWin `6.8.4+` Wayland session, inspect floating, maximized, tiled, and inactive windows across Graphite (`NoxForge`) and Obsidian (`NoxForgeObsidian`) at `100%`, `125%`, `150%`, and `200%` + RTL. Verify `1 px` razor border, top-left (or RTL top-right) `4 px` Forge Notch chamfer, active `16×2 px` accent rail vanishing on inactive windows, flush maximized/tiled edges, and instant live updates from `noxforge-ctl decoration` / `accent`.
- **Plasma 6.8.4 Union 16-module + RTL**: Enable `noxforge-ctl union --enable` and inspect System Settings, Dolphin, Discover, and Kirigami dialogs in LTR and RTL; confirm visual parity with `libnoxforge6.so`.
- **Opt-in Panel-Plasmoid**: Manually add *NoxForge Quick Control* in Plasma Edit Mode; test Graphite/Obsidian toggle, 6-accent swatches, opacity presets, KDecoration3/Union toggles, Doctor status refresh, and Control Center launch with zero shell errors.
- **Safe `noxforge-ctl repair`**: Intentionally break a user GTK `@import` line and desynchronize a surface; verify `noxforge-doctor --json` remains read-only and emits structured `remediations`, `noxforge-ctl repair --dry-run` previews exact actions, and Control Center v7 1-Click Safe Repair restores cleanly with `.noxforge.bak` backups.

## 21.0.6 maintenance cases

- In an isolated Fedora 45 KWin Wayland session, compare Breeze, NoxForge
  21.0.5, and the candidate using the same Dolphin folders and text size. In
  context menus, move between enabled rows and a disabled row, open a submenu
  by hovering, and navigate with the keyboard. Check label, shortcut, icon, and
  arrow clearance. Repeat in Graphite and Obsidian at 100%, 125%, 150%, and
  200%, with Swedish and English labels and an RTL case at 150%.
- Select short and long folder names with the compact and full-width status
  bars. Check the Places divider, verify a split pane can still be dragged,
  and open a folder menu from icon, details, and split views. Smoke-test
  System Settings and a Qt dialog in the same isolated session.
- Compare clean portable installation, real 21.0.0 and 21.0.5 upgrades,
  reinstall, and two consecutive removals. Check retired app icons, private
  file and configuration sentinels, and retry after an interrupted upgrade.
  Record package-manager lifecycle and isolated Wayland results separately.

## Required isolated session

Use a disposable Fedora 44/45 or version-pinned Arch Plasma/KWin 6.8+ Wayland session,
2560x1440 at 100%, a neutral test user, the same wallpaper/panel/app set, and
no personal data. Exercise both Graphite and Obsidian palettes across the
Global Theme, Plasma Style, color scheme, Aurorae, Qt style, wallpapers, and
editor themes. Check that doctor reports synchronized selections and flags a
deliberately mixed palette for the active surfaces it inspects. Exercise
display scales 100/125/140/150/175/200%, mixed
100+140 and 100+200, every panel edge, Aurorae and TabBox, shell/session
surfaces, keyboard focus/mnemonics, RTL, translation expansion, and normal,
reduced, and slow motion.

Store/component and portable checks must confirm user-local installation,
sentinel/configuration preservation, repeated install, precise uninstall, and
no active-settings write. Complete-system checks additionally cover native Qt
style, Fedora/Arch package lifecycle, rollback, PLM wallpaper selection, and
optional SDDM compatibility selection. A fresh Fedora 44 PLM session and an
upgraded Fedora SDDM session are separate qualification targets.

Physical cursor behavior, audio routing, PAM/login, power actions, and other
unavailable hardware evidence stay `pending` or `blocked`; they are never
promoted from CI or offscreen output.

## V13 evidence boundaries

Capture desktop, Dolphin, System Settings, launcher, and Aurorae/TabBox in a
neutral isolated session at 2560x1440. Run `python3 scripts/validate_media.py`
to check declared paths, PNG dimensions, and documented provenance. Review
each image for personal data before adding it to the manifest. A container
Wayland capture proves that isolated surface only; it cannot qualify hardware
input, host login, audio, mixed physical displays, or an Arch runtime.

For v12-to-v13 repeated installation, removal, and rollback, hash Plasma,
panel, wallpaper, PLM and SDDM configuration before and after each operation.
Compare bytes, including unrelated sentinels, in disposable roots. Exercise
blur disabled, long translations, RTL, and keyboard focus on selected items.

## Historical V10 candidate evidence

The five images in `media/v10/` were captured as disposable user `demo`
(uid 2000, display name Demo User), with private HOME, XDG directories, D-Bus
and Wayland sockets, and no network. The Fedora container image ID was
`fc8ac88f56edb31c6ff027df4bd6b629979e1a6841f3996795e2cde6222e2fd1`.
Only `/dev/dri/renderD128` was exposed for rendering; no host display or home
was mounted. Exact runtime versions and image hashes are in
`docs/evidence/v10/live-capture.json`. All five images were visually reviewed.

To reproduce inside that disposable image, build/install the candidate with
CMake and run `scripts/capture_v10_session.py --evidence-dir /evidence
--injector /build/noxforge-live-input --probe /build/noxforge-live-probe` as
the neutral user. The helper refuses execution outside Podman. Clear the
container KWin file capability with `setcap -r /usr/bin/kwin_wayland` when
required by the container capability set. Never run that command on the host.

`docs/evidence/v10/migration.json` records actual v9-to-v10-to-v9 cycles in
user and staged system roots. The final v9 rollback removal uses the fixed
v10 uninstaller against the v9 build manifest, including its unterminated
last line. Actual Fedora RPM transactions are separately recorded in
`docs/evidence/v10/rpm-lifecycle.json`: v9 install, v10 upgrade, reinstall,
v9 rollback and removal all preserve configuration bytes. Reproduce with
`scripts/check_v10_rpm_lifecycle.py` inside the disposable Fedora container.
It refuses host execution. Arch pacman lifecycle and physical session checks
remain pending.
