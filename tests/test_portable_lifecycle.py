"""Exercise portable installs in disposable data and configuration roots."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "io.github.loofiboss.noxforge.desktop"
OBSIDIAN = "io.github.loofiboss.noxforge.obsidian.desktop"
STALE_ICON = "icons/NoxForge/32x32/apps/firefox.svg"
MANIFEST = "noxforge/.owned-files"


class PortableLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="noxforge-portable-lifecycle-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.bundle = self.root / "bundle"
        self.data = self.root / "data"
        self.config = self.root / "config"
        self.env = {
            **os.environ,
            "HOME": str(self.root),
            "XDG_DATA_HOME": str(self.data),
            "XDG_CONFIG_HOME": str(self.config),
        }
        self.write(self.config / "kdeglobals", "Untouched KDE settings\n")
        (self.bundle / "scripts").mkdir(parents=True)
        for script in ("install.sh", "uninstall.sh"):
            shutil.copy2(ROOT / "scripts" / script, self.bundle / "scripts" / script)
        self.write(self.bundle / "bin/noxforge-doctor", "#!/usr/bin/env python3\n")
        self.write(self.bundle / "VERSION", "21.0.0\n")
        for path in (
            "global-theme/metadata.json",
            "global-theme-obsidian/metadata.json",
            "plasma-style/metadata.json",
            "plasma-style-obsidian/metadata.json",
            "colors/NoxForgeDark.colors",
            "colors/NoxForgeObsidian.colors",
            "konsole/NoxForge.colorscheme",
            "konsole/NoxForgeObsidian.colorscheme",
            "themes/NoxForge/index.theme",
            "themes/NoxForgeObsidian/index.theme",
            "syntax/NoxForge.theme",
            "syntax/NoxForgeObsidian.theme",
            f"aurorae/{THEME}/metadata.json",
            f"aurorae-obsidian/{OBSIDIAN}/metadata.json",
            "icons/NoxForge/index.theme",
            "cursors/NoxForge-Cursors/index.theme",
            "kwin-switcher/metadata.json",
            "kwin-switcher-obsidian/metadata.json",
            "sounds/NoxForge/index.theme",
            "wallpapers/NoxForge/metadata.json",
            "wallpapers/NoxForge-Quiet/metadata.json",
            "wallpapers/NoxForge-Ultrawide/metadata.json",
            "wallpapers/NoxForge-Obsidian/metadata.json",
            "wallpapers/NoxForge-Obsidian-Ultrawide/metadata.json",
            "terminals/config",
            "editors/vscode/config",
            "editors/neovim/config",
            "editors/helix/config",
            "editors/zed/config",
            "browsers/config",
            "apps/config",
            "fastfetch/config",
            "union/styles/noxforge/metadata.json",
            "union/styles/noxforge-rtl/metadata.json",
            "union/styles/noxforge-obsidian/metadata.json",
            "union/styles/noxforge-obsidian-rtl/metadata.json",
            STALE_ICON,
        ):
            self.write(self.bundle / "components" / path, f"Fixture for {path}\n")

    @staticmethod
    def write(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_script(self, action: str, *args: str, success: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            ["bash", str(self.bundle / "scripts" / f"{action}.sh"), "--user", *args],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def snapshot(self) -> dict[str, bytes]:
        return {
            str(path.relative_to(self.root)): path.read_bytes()
            for directory in (self.data, self.config)
            for path in directory.rglob("*")
            if path.is_file()
        }

    def update_bundle(self) -> None:
        (self.bundle / "components" / STALE_ICON).unlink()
        self.write(self.bundle / "VERSION", "21.0.5\n")
        self.write(self.bundle / "components/icons/NoxForge/32x32/places/folder.svg", "<svg/>\n")

    def test_upgrade_dry_run_reinstall_and_repeated_uninstall(self) -> None:
        self.run_script("install", "--dry-run")
        self.assertFalse(self.data.exists())
        sentinel = self.data / "icons/NoxForge/32x32/apps/keep.txt"
        self.write(sentinel, "Keep this file\n")
        self.run_script("install")
        self.assertTrue((self.data / STALE_ICON).is_file())

        self.update_bundle()
        before = self.snapshot()
        self.assertIn("1 obsolete owned files", self.run_script("install", "--dry-run").stdout)
        self.assertEqual(self.snapshot(), before)
        self.run_script("install")
        self.assertFalse((self.data / STALE_ICON).exists())
        self.assertEqual((self.data / "noxforge/VERSION").read_text(), "21.0.5\n")
        manifest = set((self.data / MANIFEST).read_text().splitlines())
        actual = {
            str(path.relative_to(self.data)) for path in self.data.rglob("*") if path.is_file() and path != sentinel
        }
        self.assertEqual(manifest, actual)
        installed = self.snapshot()
        self.run_script("install")
        self.run_script("uninstall", "--dry-run")
        self.assertEqual(self.snapshot(), installed)

        self.run_script("uninstall")
        self.run_script("uninstall")
        self.assertEqual(
            self.snapshot(),
            {
                "config/kdeglobals": b"Untouched KDE settings\n",
                f"data/{sentinel.relative_to(self.data)}": b"Keep this file\n",
            },
        )

    def test_missing_manifest_preserves_existing_files(self) -> None:
        self.write(self.data / STALE_ICON, "Unmanaged icon\n")
        before = self.snapshot()
        self.run_script("uninstall")
        self.assertIn("unowned file", self.run_script("install", success=False).stderr)
        self.assertEqual(self.snapshot(), before)

    def test_manifest_is_validated_in_full_before_changes(self) -> None:
        self.run_script("install")
        manifest = self.data / MANIFEST
        self.write(self.data / "other.txt", "Unmanaged data\n")
        with manifest.open("a", encoding="utf-8") as handle:
            handle.write("other.txt")
        before = self.snapshot()
        for action in ("install", "uninstall"):
            with self.subTest(action=action):
                self.assertIn("unmanaged portable path", self.run_script(action, success=False).stderr)
                self.assertEqual(self.snapshot(), before)

    def test_target_path_cannot_be_a_symlink(self) -> None:
        outside = self.root / "outside"
        self.write(outside / "keep", "Private sentinel\n")
        self.data.mkdir()
        (self.data / "icons").symlink_to(outside, target_is_directory=True)
        before = self.snapshot()
        self.assertIn("unsafe portable target directory", self.run_script("install", success=False).stderr)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((outside / "keep").read_text(), "Private sentinel\n")

    def test_failed_upgrade_restores_previous_files_and_manifest(self) -> None:
        self.run_script("install")
        self.update_bundle()
        before = self.snapshot()
        real_mv = shutil.which("mv")
        self.assertIsNotNone(real_mv)
        injection = self.root / "fault-bin/mv"
        self.write(
            injection,
            '#!/usr/bin/env bash\n'
            'if [[ "${@: -1}" == "${XDG_DATA_HOME}/noxforge/.owned-files" && ! -e "${HOME}/fault-seen" ]]; then\n'
            '    touch "${HOME}/fault-seen"\n'
            '    exit 1\n'
            'fi\n'
            'exec "${NOXFORGE_TEST_REAL_MV}" "$@"\n',
        )
        injection.chmod(0o755)
        self.env["PATH"] = f"{injection.parent}{os.pathsep}{os.environ['PATH']}"
        self.env["NOXFORGE_TEST_REAL_MV"] = real_mv
        self.run_script("install", success=False)
        self.assertTrue((self.root / "fault-seen").exists())
        self.assertEqual(self.snapshot(), before)

    def test_install_prints_path_tip_and_uninstall_prunes_empty_owned_dirs(self) -> None:
        install_res = self.run_script("install")
        self.assertIn("noxforge/bin:$PATH", install_res.stdout)
        self.assertTrue((self.data / "noxforge/bin").is_dir())
        self.assertTrue((self.data / "themes/NoxForge").is_dir())
        self.assertTrue((self.data / "plasma/desktoptheme" / THEME).is_dir())

        # Keep a non-NoxForge sibling inside shared XDG roots to ensure shared parents stay intact.
        sibling = self.data / "themes/OtherTheme/index.theme"
        self.write(sibling, "Other theme\n")
        sentinel = self.data / "icons/NoxForge/32x32/apps/user-custom.txt"
        self.write(sentinel, "User file\n")

        self.run_script("uninstall")

        # Empty NoxForge-owned subtrees are pruned cleanly:
        self.assertFalse((self.data / "noxforge").exists())
        self.assertFalse((self.data / "themes/NoxForge").exists())
        self.assertFalse((self.data / "plasma/desktoptheme" / THEME).exists())
        self.assertFalse((self.data / "wallpapers/NoxForge").exists())
        # Non-empty owned subtree (with user file) and shared XDG roots remain untouched:
        self.assertTrue(sentinel.is_file())
        self.assertTrue(sibling.is_file())
        self.assertTrue((self.data / "themes").is_dir())
        self.assertTrue((self.data / "icons").is_dir())
        self.assertTrue((self.data / "plasma/desktoptheme").is_dir())
