# NoxForge 22.0.0 candidate qualification

Version: 22.0.0

Release state: development-candidate

Release lifecycle baseline: v21.0.6 (`13f38f661998f5b0a94a3ccf841eca29ce0780f5`)

## 1. Automated repository release gate

`QT_QPA_PLATFORM=offscreen python3 scripts/release-check.py --baseline-source /tmp/noxforge-v21.0.6-baseline` exited `0` (`NoxForge release check passed`):

- Structural & visual validation (`scripts/validate.py` 23/23 including `css_and_svg_guards` enforcing Plasma 6.8.4 `libUnion` compatibility, SVG mask binding, and RTL overrides, `scripts/check_rendered_contrast.py` 40 state/parent combinations, `scripts/validate_media.py`, `scripts/validate_runtime_evidence.py`, `scripts/validate_release_manifest.py`, `scripts/sync_version.py --check` 68 fields across 55 consumers): passed.
- Deterministic generators (`generate_design_system.py`, `generate_plasma_svgs.py`, `generate_visual_assets.py`, `generate_cursors.py`, `generate_sound_theme.py`, `render_wallpaper.py`, `render_artwork_evidence.py`, `check_plasma_rasters.py`): all `--check` gates passed (including Cyber Violet `accentPressed=#9470FA` WCAG AA on Graphite & Obsidian).
- Python test suite (`scripts/run_python_tests.py`): `278 passed, 0 skipped, 278 total`.
- Static Python lint (`ruff check scripts tools tests`) and shell syntax (`bash -n scripts/*.sh`): passed (`0` issues).
- Native Qt/C++20 sanitizers (`scripts/check_v6_phase3_sanitizers.py`): `7/7` ASan/UBSan probes passed (covering `libnoxforge6.so`, `kdecoration3_probe`, `applet_backend_probe`, `widget_behavior_probe`, and `noxforge_menu_probe`).
- CTest suite: `91/91` passed on Fedora 45 (`Qt 6.12.1-1.fc45`, `Plasma 6.8.4-2.fc45`, `KWin 6.8.4-2.fc45`, `KDecoration3 6.8.4-1.fc45`, `plasma-union 6.8.4-2.fc45`, `KF6 CoreAddons 6.33.0-2.fc45`), including `kdecoration3-plugin-and-config`, `applet-backend-probe`, and 4 `widget-behavior-*` Zero-Hotfix regression probes (Graphite/Obsidian, 100%/150% RTL).
- Migration & ownership lifecycle (`scripts/check_v10_migration.py`): passed against `v21.0.6`.
- QML static lint (`qmllint` across all 19 QML surfaces, including Graphite/Obsidian `LockScreen.qml`, `SDDM`, `Splash`, `Logout`, `Osd`, `SystemDialog`, `TabBox`, and `plasma/plasmoids/io.github.loofiboss.noxforge.applet/contents/ui/main.qml`) and dry-run boundary checks (`install.sh`, `uninstall.sh`, `install-system.sh`, `uninstall-system.sh`): passed.
- Store & portable packages (`scripts/build_store_packages.py`, `scripts/validate_store_packages.py`, `scripts/check_store_kpackages.py`): passed (`13` validated `.tar.xz` bundles with section-aware Breeze + Aurorae v2 default rewrite validation for Portable and KDE Store editions).
- Reproducible source archive and Fedora RPM build (`noxforge-22.0.0-1.fc45.x86_64.rpm`, `noxforge-22.0.0-1.fc45.src.rpm`, `rpmlint`: `0 errors, 3 warnings, 0 badness`): passed, including `%check` CTest `91/91` and RPM file-list verification for KDecoration3, Union RTL styles, Plasmoid QML module, and `noxforge_lib`.

## 2. Isolated container package lifecycle checks

- **Fedora 45 RPM transactions** (isolated Fedora 45 container via `scripts/check_v10_rpm_lifecycle.py` with `%_pkgverify_level digest` for unsigned local candidate RPMs on `Qt 6.12.1-1.fc45`, `Plasma/KWin 6.8.4-2.fc45`, `KDecoration3 6.8.4-1.fc45`, `KF6 CoreAddons 6.33.0-2.fc45`): `21.0.6-install`, `22.0.0-upgrade`, `22.0.0-reinstall`, `21.0.6-rollback`, and `uninstall` all passed with all 5 user/system configuration hashes preserved byte-for-byte.
- **Arch Linux package lifecycle** (isolated Arch container on `qt6-base 6.12.1-1`, `qt6-declarative 6.12.1-1`, `kdecoration 6.8.3-1`, `kcoreaddons 6.32.0-1`, `plasma-workspace 6.8.3-1`, `kwin 6.8.3-3`): `.SRCINFO` matched `makepkg --printsrcinfo` byte-for-byte, `91/91` CTests passed, `makepkg` built `noxforge-22.0.0-1-x86_64.pkg.tar.zst` (`sha256: 7d8f85aa38fbf850873e1cadd1f65cf4cdc1618a65d05c994e1cacdf8b217e22`), and `pacman -U` / `-Qkk` (`2537` total files, `0` altered files, `NoExtract` disabled) / `-R` (0 leftovers) passed with configuration preserved.

## 3. Isolated virtual KWin Wayland session

Verified in disposable isolated `dbus-run-session` + `kwin_wayland --virtual` sessions on Fedora 45 (`Qt 6.12.1-1.fc45`, `Plasma 6.8.4-2.fc45`, `KWin 6.8.4-2.fc45`, `KDecoration3 6.8.4-1.fc45`, `plasma-union 6.8.4-2.fc45`, `Dolphin 26.12.0`) loading binaries unpacked directly from the built `noxforge-22.0.0-1.fc45.x86_64.rpm`:

- **Live KDecoration3 plugin**: `kwin_wayland` loaded `org.kde.kdecoration3/io.github.loofiboss.noxforge.so` (`sha256: 06a2c9aaa750f1a45f300b3bba1d55fcbdc2f231caa30614ff039d612e02496a`), confirmed `Plugin: io.github.loofiboss.noxforge`, `Theme: NoxForge`, `Plugin recommends border size: Tiny` in `org.kde.KWin /KWin supportInformation`, and remained active after live `noxforgerc`/`kdeglobals` Graphite-to-Obsidian switch + `reconfigure`.
- **Live Qt 6 `libnoxforge6.so`**: rebuilt `libnoxforge6.so` (`sha256: 039de379e89bd8f27a42884decd0a456f5108b3490c262522028cd7e4d6c84be`) verified across 91 offscreen CTests, 7 ASan/UBSan probes, and isolated Wayland session with nanosecond/inode `stat()` config caching, `#RRGGBB` + `DecorationFocus` accent parsing, `SH_Menu_MouseTracking=1`, `PM_SplitterWidth=1`, and LTR/RTL layout switching.
- **Live Panel-Plasmoid (`io.github.loofiboss.noxforge.applet`)**: `plasmawindowed io.github.loofiboss.noxforge.applet` mapped `libnoxforgeappletplugin.so` (`sha256: 1017715085fe2e1c3144af1854f5b1a2858b058b6f80ab66f4b79d09124ba0ff`) with zero QML `TypeError`, `ReferenceError`, or `Binding loop` warnings across adaptive Graphite/Obsidian surfaces and System Tray layout.
- **Live Plasma 6.8.4 Union Style Engine**: `org.kde.union` (`libUnion.so.6.8.4`) loaded `noxforge`, `noxforge-rtl`, `noxforge-obsidian`, and `noxforge-obsidian-rtl` on Wayland with zero `union.css` parse errors after upstream selector, SVG mask, and RTL override alignment.

## 4. Remaining limitations

Offscreen tests, container checks, and isolated virtual Wayland sessions do not substitute for physical qualification. Physical login/PAM, physical pointer/cursor, audio/power, mixed-display checks, full live motion matrix, live host Arch upgrade/rollback, and experimental biometric face authentication remain `pending`.
