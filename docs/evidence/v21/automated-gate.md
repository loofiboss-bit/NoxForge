# NoxForge 21.0.6 candidate qualification

Version: 21.0.6

Release state: candidate

Working tree base: v21.0.5 (`6161b982459f75536b923a1005b2b90e7b33ea8d`)

Release lifecycle baseline: v20.0.0 (`5be527cc3fae42dfadec2125819cc84afeb89977`)

## 1. Automated repository release gate

`python3 scripts/release-check.py --baseline-source build/baseline-source` exited `0` (`NoxForge release check passed`):

- Structural validation (`scripts/validate.py`, `scripts/validate_media.py`, `scripts/validate_runtime_evidence.py`, `scripts/validate_release_manifest.py`): passed.
- Python test suite (`scripts/run_python_tests.py`): `269 passed, 0 skipped, 269 total`.
- Native Qt style sanitizers (`scripts/check_v6_phase3_sanitizers.py`): `4/4` ASan/UBSan probes passed.
- CTest suite: `85/85` passed on Fedora 45 (`Qt 6.11.2-3.fc45`, `Plasma/KWin 6.8.3-2.fc45`), including `10` `menu-*` probes exercising real `QMenu` pointer tracking, submenu hover, keyboard navigation, and >= `4.5:1` / >= `3:1` painted contrast across Graphite and Obsidian at 100%, 125%, 150%, and 200% (plus RTL at 150%).
- Migration & ownership lifecycle (`scripts/check_v10_migration.py`): passed against `v20.0.0`.
- QML static lint (`qmllint`) and dry-run boundary checks (`install.sh`, `uninstall.sh`, `install-system.sh`, `uninstall-system.sh`): passed.
- Store & portable packages (`scripts/build_store_packages.py`, `scripts/validate_store_packages.py`, `scripts/check_store_kpackages.py`): passed (`13` validated `.tar.xz` bundles).
- Reproducible source archive and Fedora RPM build (`noxforge-21.0.6-1.fc45.x86_64.rpm`, `rpmlint`: `0 errors, 1 warnings, 0 badness`): passed.

## 2. Isolated package and portable lifecycle checks

- **Fedora 45 RPM transactions** (isolated Fedora 45 container via `scripts/check_v10_rpm_lifecycle.py` with unsigned digest verification): `20.0.0-install`, `21.0.6-upgrade`, `21.0.6-reinstall`, `20.0.0-rollback`, and `uninstall` all passed with user/system configuration hashes preserved.
- **Arch Linux package lifecycle** (isolated `archlinux:base-devel` container, `Qt 6.12.1-1`, `Plasma/KWin 6.8.3-1/6.8.3-3`): `.SRCINFO` matched `makepkg --printsrcinfo`, `85/85` CTests passed, `makepkg` built `noxforge-21.0.6-1-x86_64.pkg.tar.zst` (`sha256: 88802bf3ab47eaae191169ffe1b218508b645bb8aeeaa53588bd6151225c3b44`), and `pacman -U` / `-Qkk` (`2476` files, `0` altered, with `NoExtract` man-page filter disabled for verification) / `-R` passed with user config preserved.
- **Portable bundle transactions** (unpacked `21.0.6` portable tarball): `dry-run`, clean install, upgrades from `v21.0.0` and `v21.0.5`, reinstall, and consecutive uninstalls passed while removing retired icons (`firefox.svg`) and preserving user sentinel files and `kdeglobals`.

## 3. Isolated virtual KWin Wayland session

Verified in disposable virtual `kwin_wayland` sessions on Fedora 45 (`dolphin-26.08.3-1.fc45.x86_64`, `kf6-kio-widgets-libs-6.32.0-1.fc45.x86_64`, `kwin-6.8.3-2.fc45.x86_64`, `plasma-workspace-6.8.3-1.fc45.x86_64`, `qt6-qtbase-6.11.2-3.fc45.x86_64`):

- **Menu hover & submenu matrix**: `18/18` cases passed across Graphite and Obsidian, `sv` and `en`, scales `100%`, `125%`, `150%`, `200%`, and RTL at `150%`, plus submenu hover verification.
- **Dolphin status bar**: compact status bar rendered full short text (`3 kataloger`) matching Breeze (fixing `21.0.5` elision `3 ka…oger`); full-width status bar mode also verified.
- **Built RPM plugin binding**: Dolphin loaded `libnoxforge6.so` (`sha256: 1684c27c904edeb5634280bd8480ebcaf312d70545a4b2cbed66c709410e8ca5`) unpacked from `noxforge-21.0.6-1.fc45.x86_64.rpm` (`sha256: 652ffdcf7119d5ad6e219758a9ceaf4601a28ce8d475ce4348e749cd14fe05d1`) and passed hover verification.
- **KDE KIO Swedish fallback**: reproduced `Open Folder With` / `Open Folders With` English fallback in `sv_SE` under both Breeze and NoxForge; upstream KIO triage report drafted.

## 4. Remaining limitations

Offscreen tests, container checks, and isolated virtual Wayland sessions do not substitute for physical qualification. Physical login/PAM, physical pointer/cursor, audio/power, mixed-display checks, full live motion matrix, live host Arch upgrade/rollback, and experimental biometric face authentication remain `pending`.
