# NoxForge 22 compatibility

The intended compatibility target is Fedora 44 and Fedora 45 KDE and the target Arch
Plasma/KWin 6.8+ (qualified on 6.8.4) and Qt 6.11–6.12+ family on Wayland. The project makes no X11,
Plasma 6.0, Debian, Ubuntu, openSUSE, Nix, Flatpak, or AppImage claim.

## System package roots

| Component | Installed path |
| --- | --- |
| Global Theme | `/usr/share/plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/` |
| Obsidian Global Theme | `/usr/share/plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/` |
| Plasma Style | `/usr/share/plasma/desktoptheme/io.github.loofiboss.noxforge.desktop/` |
| Obsidian Plasma Style | `/usr/share/plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop/` |
| Color scheme | `/usr/share/color-schemes/NoxForgeDark.colors` |
| Obsidian color scheme | `/usr/share/color-schemes/NoxForgeObsidian.colors` |
| Konsole themes | `/usr/share/konsole/NoxForge{,Obsidian}.colorscheme` |
| GTK themes | `/usr/share/themes/NoxForge{,Obsidian}/` |
| KSyntaxHighlighting themes | `/usr/share/org.kde.syntax-highlighting/themes/NoxForge{,Obsidian}.theme` |
| Terminal configurations | `/usr/share/noxforge/terminals/` |
| VS Code/Cursor themes | `/usr/share/noxforge/editors/vscode/` |
| Neovim themes | `/usr/share/noxforge/editors/neovim/` |
| Helix themes | `/usr/share/noxforge/editors/helix/` |
| Zed themes | `/usr/share/noxforge/editors/zed/` |
| btop themes | `/usr/share/noxforge/terminals/btop/` |
| Starship prompts | `/usr/share/noxforge/terminals/starship/` |
| Fastfetch configuration template | `/usr/share/noxforge/fastfetch/` |
| System Monitor page preset | `/usr/share/noxforge/apps/systemmonitor/noxforge-telemetry.page` |
| Union CSS styles (Plasma 6.8.4) | `/usr/share/union/styles/noxforge{,-obsidian}{,-rtl}/` |
| Panel-Plasmoid (opt-in) | `/usr/share/plasma/plasmoids/io.github.loofiboss.noxforge.applet/` |
| Panel-Plasmoid Qt 6 QML backend | `/usr/lib{,64}/qt6/qml/io/github/loofiboss/noxforge/applet/` |
| Firefox CSS | `/usr/share/noxforge/browsers/firefox/` |
| Aurorae | `/usr/share/aurorae/themes/io.github.loofiboss.noxforge.desktop/` |
| Obsidian Aurorae | `/usr/share/aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop/` |
| KWin switcher | `/usr/share/kwin/tabbox/io.github.loofiboss.noxforge.desktop/` |
| Obsidian KWin switcher | `/usr/share/kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop/` |
| Icons | `/usr/share/icons/NoxForge/` |
| Cursors | `/usr/share/icons/NoxForge-Cursors/` |
| Sounds | `/usr/share/sounds/NoxForge/` |
| Wallpapers | `/usr/share/wallpapers/NoxForge{,-Quiet,-Ultrawide,-Obsidian,-Obsidian-Ultrawide}/` |
| Qt style plugin | `/usr/lib{,64}/qt6/plugins/styles/libnoxforge6.so` |
| Native KDecoration3 plugin | `/usr/lib{,64}/qt6/plugins/org.kde.kdecoration3/io.github.loofiboss.noxforge.so` |
| PLM wallpaper asset | `/usr/share/wallpapers/NoxForge-Quiet/` |
| SDDM compatibility theme | `/usr/share/sddm/themes/NoxForge/` |
| Obsidian SDDM compatibility theme | `/usr/share/sddm/themes/NoxForgeObsidian/` |
| Control Center desktop launcher | `/usr/share/applications/io.github.loofiboss.noxforge.controlcenter.desktop` |
| Control Center helper script | `/usr/share/noxforge/control_center.py` |
| Modular runtime library | `/usr/share/noxforge/noxforge_lib/` |
| Control CLI tool | `/usr/bin/noxforge-ctl` |
| Opacity CLI & GUI | `/usr/bin/noxforge-opacity` |
| Doctor | `/usr/bin/noxforge-doctor` |

Store and portable packages use Breeze application controls and Aurorae v2 window
decorations and install components separately. The complete-system edition adds the
native Qt 6 style, native C++ KDecoration3 window decoration, and opt-in Plasma 6
Panel-Plasmoid; the doctor reports a portable installation as `ok` without native C++
plugins or login-manager integration.

## Login managers

Fedora 44 and 45 default to Plasma Login Manager. NoxForge supports PLM only through
its standard wallpaper surface; arbitrary PLM QML themes are not supported.
NoxForge Quiet is the recommended asset, but it is never selected automatically.
The packaged SDDM theme supports upgraded Fedora systems that still use SDDM.
The Arch qualification journey uses optional SDDM. An installed SDDM theme does not imply that SDDM
is active.

The Graphite and Obsidian SDDM themes and Plasma lock screens include guarded,
experimental LoofiFaceID theme controls. They stay password-only unless the
matching version-pinned SDDM or KScreenLocker API is installed and an
administrator separately enables a user's face policy. See
[`EXPERIMENTAL_FACE_AUTH.md`](EXPERIMENTAL_FACE_AUTH.md).

KPackage metadata is at the Global Theme and Plasma Style archive roots, and
all packages reject symlinks. Installation, upgrade, and removal do not apply
NoxForge, edit KDE/PLM/SDDM configuration, or switch display managers.

The [v22.1 release plan](NOXFORGE_V22_1_PLAN.md) defines the qualification scope.
The [release artifacts](https://github.com/loofiboss-bit/NoxForge/releases/tag/v22.1.0)
include `qualification.json` with the automated checks and their runtime scope.
The Arch container evidence covers package build, installation, integrity, and
removal. Physical login/PAM, audio, input, mixed displays, live Arch upgrades
and rollbacks, and the full hardware scale/RTL/motion matrix remain pending.
