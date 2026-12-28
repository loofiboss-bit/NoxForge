# NoxForge 22.1.0 — Graphite & Obsidian for Plasma 6

NoxForge 22.1.0 Visual Craft Polish, Dynamic 6-Accent Coherence & UX Refinements is an original MIT-licensed Linux
visual system with Graphite (`#0D1419`) and True Obsidian OLED (`#000000`) surfaces, 6 WCAG-AA verified accents
(Electric Lime, Forge Cyan, Cyber Violet, Molten Amber, Forge Crimson, Titanium Ice) propagated dynamically across
Plasma DesktopTheme SVGs, Panel-Plasmoid, TabBox, OSD, LockScreen, Logout/SystemDialog, GTK, and Control Center,
and the signature Forge Notch. It extends KDE Plasma 6.8 with Duotone Surface system iconography (430 scalable + 896
optical icons across 16–64px while preserving authentic upstream icons for third-party and KDE apps), 96 4× AA
Xcursors + Plasma 6 scalable Wayland cursors, Tactile Forge Audio v2 (32 events), true PNG24 wallpapers (`16:10`,
`32:9`, dynamic `images_dark/`), pixel-exact Aurorae v2 seamless gradient shadows & slim 2px floating / solid flush
maximized frames (plus native C++20 KDecoration3 in system packages), canonical OSD & SystemDialog QML, full
16-module + RTL Plasma 6.8.4 Union CSS, opt-in pure Qt 6 Panel-Plasmoid (system packages), token-driven GTK 3/4
Libadwaita themes with RTL & reduced-motion support, Control Center v7 (with non-blocking scoped progress/Cancel and
1-click safe repair including `stale-user-overrides`), Doctor Schema 15, and detected-only Ecosystem v4 (25 apps
including Bat, Delta, Fzf, Eza, Wofi, Fastfetch Kinetic Studio v2, Neovim, VS Code, Zed, Yazi, Lazygit, Zellij, Tmux,
Firefox, and Discord) while preserving the read-only, user-local installation boundary.

The **Files** tab contains both the Graphite and Obsidian Global Themes. Each coordinates separately installed components. Install the matching Plasma Style, colors, Aurorae, icons, cursors, task switcher, sounds and wallpapers from the individual archives in the GitHub release using their matching KDE package managers. Store and portable editions use Breeze application controls and Aurorae v2 window decorations. Complete system packages (Fedora COPR/RPM and Arch) additionally supply the native Qt 6 style, native KDecoration3 window engine, and opt-in Panel-Plasmoid backend.

Installation never applies the theme, changes panels or wallpaper, or switches the display manager. Plasma Login Manager integration remains standard wallpaper integration, with NoxForge Quiet recommended. SDDM is an optional compatibility component of the system edition.

Use the exact `noxforge-22.1.0-*.tar.xz` files and verify them against the
release `SHA256SUMS`: https://github.com/loofiboss-bit/NoxForge/releases/tag/v22.1.0

Fedora 44 and Fedora 45 pass all offscreen and sanitizer tests in the release gate. Physical
login/PAM, audio, pointer/input, mixed physical displays, and the full live hardware
scale/RTL/motion matrix remain pending physical hardware sign-off. No X11,
Plasma 6.0 or other distribution support is claimed.
