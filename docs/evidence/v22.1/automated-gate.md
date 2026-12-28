# NoxForge 22.1.0 candidate qualification

Version: 22.1.0

Release state: release-candidate

Release lifecycle baseline: v22.0.0 (`0575a9306cce6646d858666b88bcde7e5c9bb517`)

## 1. Automated repository release gate

`QT_QPA_PLATFORM=offscreen python3 scripts/release-check.py --baseline-source /tmp/noxforge-v22.0.0-baseline` exited `0` (`NoxForge release check passed`):

- Structural & visual validation (`scripts/validate.py` 23/23 including expanded LockScreen/Aurorae `metadata.json` checks and `css_and_svg_guards` enforcing GTK `:dir(rtl)`, GTK 4 `prefers-reduced-motion`, zero raw hex literals outside `@define-color`, Union RTL header/footer `inlinemessage` parity, and banning `background-image-mask-color`; `scripts/check_rendered_contrast.py`; `scripts/validate_media.py`; `scripts/validate_runtime_evidence.py`; `scripts/validate_release_manifest.py`; `scripts/sync_version.py --check` 68 fields across 55 consumers): passed.
- Deterministic generators (`generate_design_system.py`, `generate_plasma_svgs.py`, `generate_visual_assets.py`, `generate_cursors.py`, `generate_sound_theme.py`, `render_wallpaper.py`, `render_artwork_evidence.py`, `check_plasma_rasters.py`): all `--check` gates passed.
- Python test suite (`scripts/run_python_tests.py`): `294 passed, 0 skipped, 294 total` (including `tests/test_v22_1_contracts.py` and expanded `tests/test_portable_lifecycle.py`).
- Static Python lint (`ruff check scripts tools tests`) and shell syntax (`bash -n scripts/*.sh`): passed (`0` issues).
- Native Qt/C++20 sanitizers (`scripts/check_v6_phase3_sanitizers.py`): `7/7` ASan/UBSan probes passed (covering expanded `style_probe`, `kdecoration3_probe` with full `Decoration::init()`/`paint()`/button harness, `applet_backend_probe`, `widget_behavior_probe`, `motion_probe`, `motion_qualification_probe`, and `accessibility_probe`).
- CTest suite: `91/91` passed with `-Wall -Wextra` zero compiler warnings across all C++ targets.
- Migration & ownership lifecycle (`scripts/check_v10_migration.py`): passed against `v22.0.0`.
- QML static lint (`qmllint` across all 19 QML surfaces) and dry-run boundary checks (`install.sh`, `uninstall.sh`, `install-system.sh`, `uninstall-system.sh`): passed.
- Store & portable packages (`scripts/build_store_packages.py`, `scripts/validate_store_packages.py`, `scripts/check_store_kpackages.py`): passed (`13` validated `.tar.xz` bundles).
- Reproducible source archive and Fedora RPM build (`noxforge-22.1.0-1.fc45.x86_64.rpm`, `noxforge-22.1.0-1.fc45.src.rpm`, `rpmlint`, `%check` CTest `91/91`, and RPM file-list verification): passed.

## 2. Remaining limitations

Offscreen tests and local packaging checks do not substitute for live or physical qualification. Physical login/PAM, physical pointer/cursor, audio/power, mixed-display checks, live Wayland session verification of 22.1.0 changes, isolated Fedora container RPM transactions, Arch `makepkg`/`pacman` lifecycle, and experimental biometric face authentication remain `pending`.
