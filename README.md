# NoxForge 22.1.0 — Native Plasma 6.8 / Qt 6.12 Craft, Dynamic 6-Accent Coherence & UX Polish

NoxForge is an original MIT-licensed Plasma visual system: quiet graphite
surfaces, true-black OLED variants, an adaptive 6-accent engine, restrained
detail, and a compact Forge Notch. Version 22.1.0 targets Fedora 44, Fedora 45, and Arch
Plasma/KWin 6.8+ with Qt 6.11/6.12 on Wayland. It delivers a native C++20
KDecoration3 window decoration plugin (`io.github.loofiboss.noxforge.so`) with
Aurorae v2 portable fallback, full 16-module + RTL Plasma 6.8.4 Union CSS
(`union/styles/noxforge*`), an opt-in pure Qt 6 Plasma 6 Panel-Plasmoid
(`io.github.loofiboss.noxforge.applet`), Duotone Surface system iconography
(`430` scalable + `896` optical variants preserving upstream app icons), Plasma 6
Wayland `cursors_scalable/` + 4× AA Xcursors, Tactile Forge Audio v2, true PNG24
wallpapers (`16:10`, `32:9`, dynamic `images_dark/`), native Qt 6 style plugin
(`libnoxforge6.so`) with live reduced-motion and HighContrast preference support,
token-driven GTK 3/4 Libadwaita themes with RTL & reduced-motion support, Control Center v7
with non-blocking scoped progress/Cancel and 1-click safe repair (`noxforge-ctl repair --list|--dry-run|--rollback`),
detected-only Ecosystem v4 (`25` tools), Tokens Schema 18, and read-only Doctor Schema 15 diagnostics.
See the [22.1.0 release notes](https://github.com/loofiboss-bit/NoxForge/releases/tag/v22.1.0)
and the [v22.1 release plan](docs/NOXFORGE_V22_1_PLAN.md).

![NoxForge Hero Showcase](media/store/01_hero_desktop_showcase_2560x1440.png)

Capture provenance and dimensions are recorded
in [media/manifest.json](media/manifest.json).

## Choose an installation

| Journey | What it includes | Boundary |
| --- | --- | --- |
| Store/component | [KDE Store](https://store.kde.org/p/2367662/) Global Themes for Graphite and Obsidian, with companion archives on GitHub | User-local; Breeze controls and Aurorae v2 |
| Portable | All user-local components, Breeze controls, Aurorae v2 decorations, installer, uninstaller, doctor | No login-manager integration, native plugins, or active-settings write |
| Complete system | Portable content plus native Qt 6 style, native KDecoration3 plugin, opt-in Panel-Plasmoid backend, and system doctor | PLM wallpaper asset on Fedora; Graphite and Obsidian SDDM themes remain selectable |

Start with [Quick start](docs/QUICKSTART.md), or read the dedicated
[portable](docs/INSTALL_PORTABLE.md), [Fedora COPR](docs/INSTALL_FEDORA.md), and
[Arch](docs/INSTALL_ARCH.md) guides. Package installation never applies a
theme, resets a panel, edits KDE configuration, or restarts Plasma.

## Gallery

![NoxForge Hero Desktop Showcase](media/store/01_hero_desktop_showcase_2560x1440.png)
![Dual Palettes: Graphite and Obsidian OLED](media/store/02_dual_palettes_obsidian_2560x1440.png)
![Aurorae Window Craft and Forge Notch](media/store/03_window_craft_aurorae_2560x1440.png)
![Unified Control Center and Native Qt 6 Suite](media/store/04_system_completeness_qt6_2560x1440.png)
![Application Launcher, Plasma Shell and Lock Screen](media/store/05_launcher_and_plasma_shell_2560x1440.png)
![Original Vector Iconography and File Hierarchy](media/store/06_original_iconography_2560x1440.png)
![Recommended NoxForge Quiet login wallpaper](wallpapers/NoxForge-Quiet/contents/images/1920x1080.png)

Fedora 44 and Fedora 45 use Plasma Login Manager (PLM) by default. NoxForge Quiet is the
recommended PLM wallpaper; NoxForge does not ship or claim a custom PLM QML
greeter and never writes the active PLM configuration. Graphite and Obsidian
SDDM themes are optional compatibility components and are never selected
automatically.

Both SDDM themes and both Plasma lock screens can expose the experimental
LoofiFaceID factor when the matching version-pinned SDDM or KScreenLocker API
is installed. NoxForge does not install or enable biometric authentication;
ordinary SDDM and KScreenLocker continue to use their password paths. See the
[experimental face-authentication integration](docs/EXPERIMENTAL_FACE_AUTH.md).

These images carry explicit capture provenance in the media manifest. They are not a substitute for pending physical input,
cursor, audio, PAM/login, power, and live-session gates.

## Components

- Graphite and Obsidian Global Themes, Plasma Styles, native C++20 KDecoration3
  window decoration plugin (`io.github.loofiboss.noxforge.so`, complete-system
  default), and Aurorae v2 portable/Store decorations with KDE-correct package roots;
- opt-in pure Qt 6 Plasma 6 Panel-Plasmoid (`io.github.loofiboss.noxforge.applet`)
  backed by `libnoxforgeappletplugin.so` (`Qt6::Core` + `Qt6::Qml`, zero `plasma5support`);
- NoxForge Dark and Obsidian colors, matching Konsole themes, KWin switchers
  (Graphite and Obsidian), icons, cursors, and sounds;
- native Plasma 6 / Wayland Lock Screen with kinetic password focus, OSD, and
  SystemDialog QML for both Graphite and Obsidian look-and-feel packages;
- GTK 3 and GTK 4 themes, Kate/KWrite syntax themes, and VS Code/Cursor editor
  themes in standard and Obsidian palettes;
- KDE Plasma 6.8.4 Union Style Engine 16-module packages (`union/styles/noxforge`,
  `noxforge-obsidian`, plus hidden RTL variants `noxforge-rtl` and
  `noxforge-obsidian-rtl`) with SVG vector masks, hybrid `unionStyle` orchestration,
  and optional full Union widget style toggling (`noxforge-ctl union`);
- Zed editor themes, btop monitors, Starship prompt, Plasma 6.8 System Monitor
  telemetry page (`noxforge-telemetry.page`), Discord / Vesktop CSS, and Firefox browser
  theming (`userChrome.css`, `userContent.css`, and extension manifest);
- Ghostty, Alacritty, Kitty, and Foot configurations for both terminal palettes;
- five selectable wallpapers: **NoxForge Forge** (`NoxForge`), **NoxForge
  Quiet** (`NoxForge-Quiet`), **NoxForge Ultrawide** (`NoxForge-Ultrawide`),
  **NoxForge Obsidian** (`NoxForge-Obsidian`), and **NoxForge Obsidian
  Ultrawide** (`NoxForge-Obsidian-Ultrawide`);
- a native Qt 6 style (`libnoxforge6.so`) that dynamically adapts to the active
  NoxForge palette and 6-accent Forge Accent Matrix (Lime, Cyan, Violet, Amber,
  Crimson, Ice, or custom WCAG-AA hex) via `NOXFORGE_ACCENT` and reactive
  `kdeglobals` watching;
- Duotone Surface & Kinetic iconography engine featuring `430` scalable SVGs and
  `896` optical icons (`16px`–`64px`, preserving authentic upstream icons for
  third-party apps), 16-frame sprite animations, and 8 Plasma Desktop Theme icon
  sheets per palette;
- dynamic QMenu and menubar layout preventing text truncation across fractional display scales;
- unified orchestration suite: live hot-reload `noxforge-ctl` CLI (with `decoration`,
  `applet`, `repair`, `preset`, `accent --from-wallpaper`, and `fastfetch`) and
  5-tab PySide6 Control Center v7 (`io.github.loofiboss.noxforge.controlcenter.desktop`);
- `noxforge-opacity` CLI utility and Qt 6 GUI configurator (with seamless Control Center integration)
  for adjusting panel, popup, and Aurorae window decoration transparency levels;
- Developer Ecosystem v4 supporting 25 tools (`bat`, `delta`, `fzf`, `eza`, `wofi`, Fastfetch
  Kinetic Studio v2, Yazi, Lazygit, Zellij, Tmux, Zed, Neovim, Helix, VS Code, Ghostty,
  Alacritty, Kitty, Foot, btop, Starship, Obsidian, Rofi, Discord/Vesktop/Equibop, Firefox/Zen/LibreWolf,
  and Plasma System Monitor);
- strictly read-only edition-aware diagnostics (`noxforge-doctor` **Schema 15**),
  safe reversible opt-in repairs (`noxforge-ctl repair`), and deterministic checksums.

Store descriptions state that components install separately and that the Global
Theme archive is not a complete one-click transaction. Store and portable
defaults use `widgetStyle=Breeze` with Aurorae v2 decorations; complete-system
packages use `widgetStyle=NoxForge` with native KDecoration3.

## Compatibility and rollback

See [compatibility](docs/COMPATIBILITY.md), [troubleshooting](docs/TROUBLESHOOTING.md),
the [control center manual](docs/CONTROL_CENTER_MANUAL.md), the [opacity manual](docs/OPACITY_MANUAL.md),
and the [doctor manual](docs/DOCTOR_MANUAL.md). Always select a known-good
theme and login surface before rollback. Portable removal is file-precise and
RPM/Arch removal touches only package-owned paths.

## Development and evidence

The v22 release scope is recorded in
[NOXFORGE_V22_PLAN.md](docs/NOXFORGE_V22_PLAN.md), indexed by
[IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md). Run the release gate with:

```bash
mkdir -p build/baseline-source
baseline_commit=$(python3 -c 'import json; from pathlib import Path; print(json.loads(Path("distribution/release-manifest.json").read_text())["release"]["baseline"]["commit"])')
git archive "$baseline_commit" | tar -x -C build/baseline-source
python3 scripts/release-check.py --baseline-source build/baseline-source
```

Full matrices remain temporary CI evidence; compact manifests and curated
representatives are tracked. See [CONTRIBUTING.md](docs/CONTRIBUTING.md) and
[MANUAL_TESTING.md](docs/MANUAL_TESTING.md) for boundaries.

## License

See [LICENSES.md](LICENSES.md). All NoxForge artwork and generated audio are
original project work.
