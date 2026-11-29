# NoxForge Implementation Plan

This file is the canonical scope and release-gate index. The v21 release contract is
[`NOXFORGE_V21_PLAN.md`](NOXFORGE_V21_PLAN.md); the machine-readable companion is
[`distribution/release-manifest.json`](../distribution/release-manifest.json).

## Current release scope

NoxForge 21.0.6 is a maintenance candidate on top of v21.0.5. The patch
qualifies native Qt menus and compact Dolphin status text, makes portable
package ownership safe across upgrades and removal, and fixes concurrent
Control Center operations and Fastfetch restore. Follow
[`MANUAL_TESTING.md`](MANUAL_TESTING.md) for the patch acceptance cases.

NoxForge 21.0.0 Duotone Visual Craft, Aurorae v2, Live Control Core & Ecosystem v4
delivers optical `32x32`/`48x48`/`64x64` Duotone Surface iconography (`places/`,
`mimetypes/`, ~52 curated `apps/` icons), 6-Accent Forge Matrix (`crimson` and
`ice`), Plasma 6 Wayland `cursors_scalable/` + 4x anti-aliased Xcursors, PNG24
accent-adaptive & KDE Dynamic wallpapers (`16:10`/`32:9`), Tactile Forge Audio v2,
Aurorae v2 (`Shadow=true`, maximized frames, live accent-rail sync), Plasma SVG
Forge Notch chamfer fix + rich `notes`/`clock`/`calendar`/`glowbar` widgets,
Look-and-Feel `Osd.qml` & `SystemDialog.qml`, complete C++20 Qt 6 `libnoxforge6.so`
with `QFileSystemWatcher` & expanded `NoxForgeMotion`, modular Union CSS,
differentiated GTK3/GTK4/Libadwaita, async Control Center v6 (Named Presets,
Wallpaper Accent Extractor, Live Surface Preview), live hot-reload `noxforge-ctl`,
Ecosystem v4 (25 tools incl. Fastfetch v2, deep Neovim/VS Code/Zen/Vesktop,
`bat`, `delta`, `fzf`, `eza`, `wofi`), Tokens Schema 17, and Doctor Schema 14.
Host installation and active desktop mutation remain non-applying by default.

## Historical release evidence

- [`NOXFORGE_V20_PLAN.md`](NOXFORGE_V20_PLAN.md) records the completed 20.0.0
  Kinetic Iconography, Multi-Level Status Engine & Ecosystem v3 scope.

- [`NOXFORGE_V19_PLAN.md`](NOXFORGE_V19_PLAN.md) records the completed 19.0.0
  Plasma 6.8 Union Engine, Wayland-Native KWin & Kinetic Studio Suite scope.

- [`NOXFORGE_V18_PLAN.md`](NOXFORGE_V18_PLAN.md) records the completed 18.0.0
  Libadwaita Parity, Reversible Ecosystem Engine v2 & Dynamic Control Core scope.

- [`NOXFORGE_V17_PLAN.md`](NOXFORGE_V17_PLAN.md) records the completed 17.0.0 and
  17.0.1 Total Single-Source Authority, Dynamic Accent Ecosystem & Portable Integrity scope.

- [`NOXFORGE_V16_PLAN.md`](NOXFORGE_V16_PLAN.md) records the completed 16.0.0
  Single Source, Kinetic Accessibility & Verified Truth scope.

- [`NOXFORGE_V15_PLAN.md`](NOXFORGE_V15_PLAN.md) records the completed 15.0.0
  Kinetic Motion, Adaptive Vector Iconography & Visual Precision scope.

- [`NOXFORGE_V14_PLAN.md`](NOXFORGE_V14_PLAN.md) records the completed 14.0.0
  Unified Control, Dynamic Accents & Complete Desktop Immersion scope.

- [`NOXFORGE_V13_PLAN.md`](NOXFORGE_V13_PLAN.md) records the completed 13.0.0
  True Obsidian OLED Parity & Dual-Stack Architecture and 13.0.2 Opacity Configurator scope.

- [`NOXFORGE_V12_PLAN.md`](NOXFORGE_V12_PLAN.md) records the completed 12.0.0
  Ecosystem & App Parity and 12.0.1 Aurorae border fix scope and immutable lineage.

- [`NOXFORGE_V11_PLAN.md`](NOXFORGE_V11_PLAN.md) records the completed 11.0.0
  Deep Focus & System Completeness scope, native Qt 6 C++ style completeness,
  Konsole themes, and immutable `v11.0.0` lineage.

- [`NOXFORGE_V10_1_PLAN.md`](NOXFORGE_V10_1_PLAN.md) records the completed 10.1.0
  Lumina Edition scope, wallpaper family, SDDM preview, and immutable `v10.1.0` lineage.

- [`NOXFORGE_V9_PLAN.md`](NOXFORGE_V9_PLAN.md) records the V9 System Coherence scope and publication boundary.

- [`NOXFORGE_V10_PLAN.md`](NOXFORGE_V10_PLAN.md) records the completed 10.0.0
  Everyday Precision scope and remains historical after the 10.1.0 release.

- [`NOXFORGE_V8_PLAN.md`](NOXFORGE_V8_PLAN.md) records the completed V8 scope,
  public release, edition model, and immutable `v8.0.0` lineage.
- [`NOXFORGE_V7_PLAN.md`](NOXFORGE_V7_PLAN.md) records the completed v7 scope,
  qualification boundary, and immutable `v7.0.0` lineage.
- [`releases/v7.0.0.md`](releases/v7.0.0.md) records the historical v7 release
  without changing its source or evidence.
- [`NOXFORGE_V6_PLAN.md`](NOXFORGE_V6_PLAN.md) records the completed v6 scope,
  public release, COPR publication, and bounded live evidence.
- [`NOXFORGE_V5_PLAN.md`](NOXFORGE_V5_PLAN.md) records the completed v5 scope,
  stable release, publication and independent readback.
- [`NOXFORGE_V4_PLAN.md`](NOXFORGE_V4_PLAN.md) records the closed v4 scope and
  its source-tag-only public outcome.
- [`releases/v4.0.0.md`](releases/v4.0.0.md) records that the public v4 release
  has no attached artifacts and makes no COPR or fresh live-qualification claim.
- [`NOXFORGE_V3_PLAN.md`](NOXFORGE_V3_PLAN.md) records the completed v3.0.0
  reliability, distribution, and live-qualification release.
- [`V2_IMPLEMENTATION_PLAN.md`](V2_IMPLEMENTATION_PLAN.md) records the completed
  v2.0.0 visual rebuild scope and gates.
- [`releases/v3.0.0.md`](releases/v3.0.0.md) records the stable v3.0.0 release outcome.
- [`MANUAL_TESTING.md`](MANUAL_TESTING.md) remains authoritative for current
  live checks; unavailable graphical checks stay honestly `blocked` in the
  versioned structured evidence manifest.

Normal installation remains non-applying and reversible. No plan authorizes
automatic theme application, panel changes, SDDM activation, Plasma restarts,
publication, or external-service changes without explicit user approval.
