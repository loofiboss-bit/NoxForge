# Install the complete edition on Arch

Download the exact 22.0.0 archive and `SHA256SUMS` from the
[GitHub release](https://github.com/loofiboss-bit/NoxForge/releases/tag/v22.0.0).
Verify its checksum before installation.

The intended target is Arch Linux with Plasma/KWin 6.8+ and Qt 6.11/6.12. The
repository provides the [tagged Arch recipe](https://github.com/loofiboss-bit/NoxForge/tree/v22.0.0/packaging/arch)
for local builds.

Run these commands from the tagged `packaging/arch` directory. Replace the
example path with the location of your verified download.

```bash
export SRCDEST="$(mktemp -d)"
cp /path/to/noxforge-22.0.0-source.tar.xz "$SRCDEST/"
makepkg --verifysource
makepkg --cleanbuild
```

Install the resulting package with an isolated pacman root for qualification,
then run `noxforge-doctor --json`. Pacman owns rollback and removal; no
scriptlet applies the theme or changes KDE configuration. The SDDM theme is an
optional compatibility component; package installation does not install,
enable, or configure SDDM. V22 Arch physical hardware live-login qualification
remains pending.
