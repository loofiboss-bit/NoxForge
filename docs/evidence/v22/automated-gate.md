# NoxForge 22.0.0 candidate qualification

Version: 22.0.0

Release state: development-candidate

Release lifecycle baseline: v21.0.6 (`13f38f661998f5b0a94a3ccf841eca29ce0780f5`)

## 1. Automated repository release gate

`QT_QPA_PLATFORM=offscreen python3 scripts/release-check.py --baseline-source /tmp/noxforge-v21.0.6-baseline` exited `0` (`NoxForge release check passed`):

- Structural & visual validation (`scripts/validate.py` 23/23 including `css_and_svg_guards`, `scripts/check_rendered_contrast.py` 40 state/parent combinations, `scripts/validate_media.py`, `scripts/validate_runtime_evidence.py`, `scripts/validate_release_manifest.py`, `scripts/sync_version.py --check` 68 fields across 55 consumers): passed.
- Deterministic generators (`generate_design_system.py`, `generate_plasma_svgs.py`, `generate_visual_assets.py`, `generate_cursors.py`, `generate_sound_theme.py`, `render_wallpaper.py`, `render_artwork_evidence.py`, `check_plasma_rasters.py`): all `--check` gates passed.
- Python test suite (`scripts/run_python_tests.py`): `277 passed, 0 skipped, 277 total`.
- Static Python lint (`ruff check scripts/noxforge_gen scripts/noxforge_checks tools/noxforge_lib tests/test_v22_contracts.py`): passed (`0` issues).
- Native Qt/C++20 sanitizers (`scripts/check_v6_phase3_sanitizers.py`): `7/7` ASan/UBSan probes passed (covering `libnoxforge6.so`, `kdecoration3_probe`, `applet_backend_probe`, and `widget_behavior_probe`).
- CTest suite: `91/91` passed on Fedora 45 (`Qt 6.12.1-1.fc45`, `Plasma 6.8.4-2.fc45`, `KWin 6.8.4-2.fc45`, `KDecoration3 6.8.4-1.fc45`, `plasma-union 6.8.4-2.fc45`, `KF6 CoreAddons 6.33.0-2.fc45`), including `kdecoration3-plugin-and-config`, `applet-backend-probe`, and 4 `widget-behavior-*` Zero-Hotfix regression probes (Graphite/Obsidian, 100%/150% RTL).
- Migration & ownership lifecycle (`scripts/check_v10_migration.py`): passed against `v21.0.6`.
- QML static lint (`qmllint`, including `plasma/plasmoids/io.github.loofiboss.noxforge.applet/contents/ui/main.qml`) and dry-run boundary checks (`install.sh`, `uninstall.sh`, `install-system.sh`, `uninstall-system.sh`): passed.
- Store & portable packages (`scripts/build_store_packages.py`, `scripts/validate_store_packages.py`, `scripts/check_store_kpackages.py`): passed (`13` validated `.tar.xz` bundles with automatic Aurorae v2 default rewrite for Portable and KDE Store editions).
- Reproducible source archive and Fedora RPM build (`noxforge-22.0.0-1.fc45.x86_64.rpm`, `noxforge-22.0.0-1.fc45.src.rpm`, `rpmlint`: `0 errors, 3 warnings, 0 badness`): passed, including `%check` CTest `91/91` and RPM file-list verification for KDecoration3, Union RTL styles, Plasmoid QML module, and `noxforge_lib`.

## 2. Pending isolated container & live verification

- Isolated Fedora RPM upgrade/rollback container transactions (`scripts/check_v10_rpm_lifecycle.py` for `v21.0.6 -> v22.0.0`) remain `pending`.
- Isolated Arch Linux `makepkg` / `pacman` container build and live host Arch upgrade/rollback remain `pending`.
- Isolated virtual KWin Wayland session checks for V22 (live KDecoration3 decoration rendering, Panel-Plasmoid loading in `plasmashell`, and Plasma 6.8.4 Union 16-module + RTL styling) remain `pending`.

## 3. Remaining limitations

Offscreen tests, container checks, and isolated virtual Wayland sessions do not substitute for physical qualification. Physical login/PAM, physical pointer/cursor, audio/power, mixed-display checks, full live motion matrix, live host Arch upgrade/rollback, and experimental biometric face authentication remain `pending`.
