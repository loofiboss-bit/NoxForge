# Compatibility and dependencies

- Fedora 44 and Fedora 45 KDE Plasma, Wayland, Plasma/KWin 6.8+, Qt 6.11/6.12.
- Arch Linux with Plasma/KWin 6.8+ and Qt 6.11/6.12.
- GTK 3/4 (differentiated Libadwaita), KSyntaxHighlighting, VS Code/Cursor,
  Zed, Neovim, Helix, Yazi, Lazygit, Zellij, Tmux, Ghostty, Alacritty, Kitty,
  Foot, btop, Starship, Obsidian, Rofi, Wofi, Bat, Delta, Fzf, Eza, Fastfetch
  Kinetic Studio v2, Discord/Vesktop/Equibop, and Firefox/Zen/LibreWolf
  ecosystem templates (25 apps) are included in the complete-system and
  portable bundles.
- V22 introduces the native C++20 KDecoration3 window decoration plugin
  (complete-system default, with automatic Aurorae v2 rewrite for Store and
  Portable editions), full 16-module + RTL Plasma 6.8.4 Union CSS with SVG
  vector masks, an opt-in pure Qt 6 Plasma 6 Panel-Plasmoid, Control Center v7
  with 1-click safe repair (`noxforge-ctl repair`), Tokens Schema 18, and
  read-only Doctor Schema 15, building on V21 Duotone Surface system iconography
  (430 scalable + 896 optical icons preserving upstream app icons), Wayland
  scalable cursors, Tactile Forge Audio v2, and PNG24 dynamic wallpapers.
- Component packages are user-local and may be installed independently.
- The Global Theme depends on the other selected component packages; it does
  not install them implicitly.
- Native Qt styling, native KDecoration3, the Panel-Plasmoid C++ QML backend,
  and SDDM are system-package concerns and are not Store dependencies.
