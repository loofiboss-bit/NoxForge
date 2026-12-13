# NoxForge 22.0.0 — Native Plasma 6.8 / Qt 6.12 Craft & Zero-Hotfix Quality

This plan records the NoxForge version 22 release scope and phased implementation
sequence, targeted for `22.0.0`. Building upon the hardened `v21.0.6` baseline on
Fedora 44/45 and Arch KDE Plasma/KWin `6.8.4+` and Qt `6.11–6.12+` (Wayland), V22
replaces legacy SVG and monolith bottlenecks with native Plasma 6.8 C++ craft and
comprehensive behavioral regression gates across five major pillars:

## Product contract

NoxForge 22 strictly preserves the two signature dark surfaces (**Graphite**
`#0D1419` and **Obsidian OLED** `#000000`), the 6-Accent Forge Matrix (`lime`,
`cyan`, `violet`, `amber`, `crimson`, `ice`, plus WCAG AA custom hex), Forge
Notch (`4 px`) architectural identity, Hallmark 5/5 `DESIGN.md` restraint,
three-edition packaging (`store`, `portable`, `complete-system`), symlink-free
packages, and the non-applying installation boundary.

1. **Tokens Schema 18 & Modular Python Core (`scripts/noxforge_gen/`, `scripts/noxforge_checks/`, `tools/noxforge_lib/`):**
   - Upgrades `design/tokens.json` to **Schema 18**, codifying canonical
     `kdecoration3`, `unionV2`, and `plasmoid` contracts alongside all Schema 17
     tokens and contrast pairs.
   - Modularizes the multi-thousand-line Python monoliths (`generate_design_system.py`,
     `validate.py`, `noxforge-ctl`, `noxforge-doctor`, `control_center.py`) into
     clean submodule packages while maintaining 100% backwards-compatible CLI
     entrypoints, script flags, and test exports.

2. **Native C++20 KDecoration3 Window Decoration (`src/decoration/`):**
   - Delivers a native Qt 6 / C++20 `KDecoration3` plugin
     (`org.kde.kdecoration3/io.github.loofiboss.noxforge.so`) sharing the canonical
     generated `src/style/noxforgepalette.h` tokens.
   - Paints pixel-aligned `1 px` borders, top `edgeHighlight`, crisp `4 px` Forge
     Notch accent chamfers, `16×2 px` active accent rails (vanishing on inactive
     windows), flush maximized/tiled edges, native `KDecoration3::DecorationShadow`,
     and `1.7 px` vector titlebar buttons with reduced-motion-safe hover/press.
   - Watches `~/.config/noxforgerc` and `kdeglobals` via `QFileSystemWatcher` for
     instant live reload with zero paint-loop polling and zero extra KCM binaries.
   - Becomes the complete-system (RPM/Arch) Look-and-Feel default while
     `scripts/build_store_packages.py::_rewrite_edition_defaults()` automatically
     rewrites Portable and KDE Store packages to **Aurorae v2**.

3. **Full Plasma 6.8.4 Union Style Engine Parity & RTL (`union/styles/`):**
   - Expands `union/styles/noxforge/` and `union/styles/noxforge-obsidian/` to full
     16-module structural parity with Plasma 6.8.4 (`variables.css`, `defaults.css`,
     `global.css`, `application.css`, `button.css`, `tabs.css`, `delegate.css`,
     `text.css`, `check.css`, `popup.css`, `bars.css`, `kirigami.css`, `tables.css`,
     `calendar.css`, `widgets.css`, `style.css`), adding generated vector glyph
     masks in `contents/images/` (`checkmark.svg`, `indeterminate.svg`, `radio.svg`).
   - Adds dedicated RTL variant packages (`union/styles/noxforge-rtl/` and
     `union/styles/noxforge-obsidian-rtl/`) mirroring Forge Notch leading rails and
     delegate indicators without package symlinks.

4. **Pure Plasma 6 / Qt 6 Panel-Plasmoid (`src/applet/`, `plasma/plasmoids/`):**
   - Ships an opt-in Plasma 6 panel/tray widget (`io.github.loofiboss.noxforge.applet`)
     backed by a minimal Qt 6 C++ QML module (`Qt6::Core` + `Qt6::Qml`, arg-list
     `QProcess` with strict command allowlist, `QFileSystemWatcher` live sync, zero
     `plasma5support` legacy dependency).
   - Provides 1-click Graphite/Obsidian switching, 6-accent swatches, opacity
     presets, decoration/Union mode toggles, named presets, and live Doctor status
     strictly bound to generated `Tokens.qml` and `MotionPolicy.qml` (zero hex
     literals in QML, never auto-added to panels).

5. **Control Center v7, `noxforge-ctl repair`, Doctor Schema 15, Ecosystem v4 Hardening & Zero-Hotfix QA:**
   - Adds `noxforge-ctl decoration`, `noxforge-ctl applet`, and safe opt-in
     `noxforge-ctl repair [--dry-run]` (with `.noxforge.bak` safety) while keeping
     `noxforge-doctor` **Schema 15** strictly read-only by default (`kdecoration3Status`,
     `unionStyleCoverage`, `plasmoidStatus`, and machine-readable `remediations`).
   - Upgrades Control Center to **v7** with KDecoration3/Aurorae controls, Union
     6.8.4 & Plasmoid badges, and 1-click safe Repair preview/execution.
   - Hardens all 25 Ecosystem v4 tools with universal atomic `.noxforge.bak`
     backup/restore verification, full 6-accent propagation tests, and config-drift
     repair.
   - Expands the Zero-Hotfix QA suite with offscreen C++/Qt6 probes
     (`widget_behavior_probe`, `kdecoration3_probe`, `applet_backend_probe`),
     GTK 3/4 CSS & Plasma 6.8.4 Union CSS linters, and `KF6Svg`/`.svgz` parity
     guards.

## Sequential phases

0. **Scope, Schema 18 & Release Contract** — bump `VERSION` to `22.0.0`, record
   `v21.0.6` as baseline, author `docs/NOXFORGE_V22_PLAN.md`, upgrade
   `design/tokens.json` to Schema 18, and align `distribution/release-manifest.json`.
1. **Python Monolith Modularization** — extract `scripts/noxforge_gen/`,
   `scripts/noxforge_checks/`, and `tools/noxforge_lib/` with 100% compatible
   entrypoints and zero behavioral drift.
2. **Native C++20 KDecoration3 Plugin** — implement `src/decoration/`, update
   CMake & edition defaults, and verify with `kdecoration3_probe` + ASan/UBSan.
3. **Plasma 6.8.4 Union 16-Module & RTL Parity** — generate all 16 CSS modules,
   vector masks, and `-rtl` variants, verified by the Union CSS contract linter.
4. **Pure Qt 6 Panel-Plasmoid** — implement `src/applet/` and
   `plasma/plasmoids/io.github.loofiboss.noxforge.applet/`, verified by
   `applet_backend_probe` and `qmllint`.
5. **Control Center v7, CLI Repair, Doctor Schema 15 & Ecosystem v4 Hardening** —
   implement new CLI/Doctor/GUI features and 25-tool atomic backup/6-accent tests.
6. **Zero-Hotfix QA, Packaging Parity & Local Release Gate** — add
   `widget_behavior_probe`, GTK/KF6Svg guards, `tests/test_v22_contracts.py`,
   update RPM/Arch/Portable packaging and docs, and pass `scripts/release-check.py`.

## Acceptance criteria

- `design/tokens.json` complies with Schema 18 (`kdecoration3`, `unionV2`, `plasmoid`).
- Native KDecoration3 builds cleanly with `-DNOXFORGE_BUILD_KDECORATION=ON` on
  Fedora 45 (`Plasma/KWin 6.8.4+`, `Qt 6.12+`) and passes `kdecoration3_probe`,
  while Portable and Store editions cleanly rewrite defaults to Aurorae v2.
- Plasma 6.8.4 Union ships all 16 CSS modules, 3 SVG masks, and 2 RTL variants
  across Graphite and Obsidian with zero linter violations.
- Panel-Plasmoid passes `qmllint`, `applet_backend_probe`, and zero-hex/no-`plasma5support` checks.
- `noxforge-doctor` Schema 15 remains read-only by default and emits structured
  remediations executed safely by `noxforge-ctl repair [--dry-run]`.
- All automated gates (`scripts/validate.py`, `pytest`, `ctest`, ASan/UBSan,
  `qmllint`, `ruff`, `scripts/release-check.py`) pass cleanly without mutating
  the host desktop or publishing without explicit approval.
