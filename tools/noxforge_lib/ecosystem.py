"""Reversible Ecosystem v4 deployment, state tracking, and Fastfetch management."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = ROOT / "tools"

for _local in reversed((str(SCRIPT_DIR), str(ROOT / "tools"), str(ROOT))):
    if _local in sys.path:
        sys.path.remove(_local)
    sys.path.insert(0, _local)
for _fallback in (
    "/usr/share/noxforge",
    str(Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "noxforge"),
    str(Path.home() / ".local/share/noxforge"),
):
    if _fallback not in sys.path:
        sys.path.append(_fallback)

import noxforge_core  # noqa: E402

THEME_GRAPHITE_ID = noxforge_core.THEME_GRAPHITE_ID
THEME_OBSIDIAN_ID = noxforge_core.THEME_OBSIDIAN_ID
ACCENT_COLORS = noxforge_core.ACCENT_COLORS
GRAPHITE_SURFACE = noxforge_core.GRAPHITE_SURFACE
OBSIDIAN_SURFACE = noxforge_core.OBSIDIAN_SURFACE
BACKUP_SUFFIX = ".noxforge.bak"

FASTFETCH_PRESETS: dict[str, tuple[str, str]] = {
    "main": ("noxforge.jsonc", "logo.txt"),
    "cyber": ("noxforge-cyber.jsonc", "logo_cyber.txt"),
    "minimal": ("noxforge-minimal.jsonc", "logo_minimal.txt"),
}


def _load_preferences() -> dict[str, Any]:
    from .desktop import _load_preferences as _impl

    return _impl()


def _save_preferences(prefs: dict[str, Any]) -> None:
    from .desktop import _save_preferences as _impl

    _impl(prefs)


def get_active_accent_hex() -> str:
    from .desktop import get_active_accent_hex as _impl

    return _impl()


def get_current_status() -> dict[str, Any]:
    from .desktop import get_current_status as _impl

    return _impl()

relative_luminance = noxforge_core.relative_luminance
contrast_ratio = noxforge_core.contrast_ratio
validate_custom_accent_contrast = noxforge_core.validate_custom_accent_contrast
run_cmd = noxforge_core.run_cmd
get_kde_config_dir = noxforge_core.get_kde_config_dir
get_xdg_data_home = noxforge_core.get_xdg_data_home
read_kconfig = noxforge_core.read_kconfig
write_kconfig = noxforge_core.write_kconfig
delete_kconfig = noxforge_core.delete_kconfig
resolve_accent_palette = noxforge_core.resolve_accent_palette


def find_asset(rel_path: str) -> Path | None:
    data_home = get_xdg_data_home()
    for base in [ROOT, data_home / "noxforge", Path("/usr/share/noxforge")]:
        candidate = base / rel_path
        if candidate.exists():
            return candidate
    return None


def get_firefox_chrome_dirs() -> list[Path]:
    """Discover chrome/ directories across Firefox, Zen Browser, and LibreWolf profiles."""
    dirs: list[Path] = []
    for base in (
        Path.home() / ".mozilla/firefox",
        Path.home() / ".zen",
        Path.home() / ".librewolf",
    ):
        if base.is_dir():
            for p in sorted(base.glob("*.default*")):
                if p.is_dir():
                    dirs.append(p / "chrome")
            for p in sorted(base.glob("*default-release*")):
                if p.is_dir() and (p / "chrome") not in dirs:
                    dirs.append(p / "chrome")
    return dirs


def get_firefox_chrome_dir() -> Path | None:
    dirs = get_firefox_chrome_dirs()
    return dirs[0] if dirs else None


def get_discord_theme_dirs() -> list[Path]:
    """Discover Discord mod theme directories across Vencord, Vesktop, Equibop, BetterDiscord, and Flatpak."""
    cfg_dir = get_kde_config_dir()
    candidates = [
        cfg_dir / "Vencord/themes",
        cfg_dir / "vesktop/themes",
        cfg_dir / "equibop/themes",
        cfg_dir / "BetterDiscord/themes",
        Path.home() / ".var/app/dev.vencord.Vesktop/config/vesktop/themes",
        Path.home() / ".var/app/com.discordapp.Discord/config/Vencord/themes",
    ]
    found = [d for d in candidates if d.parent.is_dir()]
    return found


def get_discord_theme_dir() -> Path | None:
    dirs = get_discord_theme_dirs()
    return dirs[0] if dirs else (get_kde_config_dir() / "Vencord/themes")


def get_ecosystem_state_path() -> Path:
    return get_kde_config_dir() / "noxforge/ecosystem-state.json"


def load_ecosystem_state() -> dict[str, Any]:
    path = get_ecosystem_state_path()
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"schemaVersion": 1, "apps": {}}


def save_ecosystem_state(state: dict[str, Any]) -> None:
    path = get_ecosystem_state_path().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    file = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary_path = Path(file.name)
    try:
        with file:
            file.write(json.dumps(state, indent=2) + "\n")
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


SUPPORTED_ECOSYSTEM_APPS: dict[str, dict[str, Any]] = {
    "zed": {
        "name": "Zed Editor",
        "description": "NoxForge & Obsidian theme JSON definitions",
        "detect": lambda: shutil.which("zed") is not None or (get_kde_config_dir() / "zed").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "zed/themes",
        "source_subpath": "editors/zed/themes",
        "check": lambda: (get_kde_config_dir() / "zed/themes/noxforge.json").is_file(),
    },
    "btop": {
        "name": "btop System Monitor",
        "description": "NoxForge & Obsidian color themes for btop++",
        "detect": lambda: shutil.which("btop") is not None or (get_kde_config_dir() / "btop").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "btop/themes",
        "source_subpath": "terminals/btop/themes",
        "check": lambda: (get_kde_config_dir() / "btop/themes/noxforge.theme").is_file(),
    },
    "discord": {
        "name": "Discord (Vencord / Vesktop / Equibop)",
        "description": "Graphite & Obsidian CSS theme overlays across native & Flatpak clients",
        "detect": lambda: bool(get_discord_theme_dirs()),
        "target_dir": lambda: get_discord_theme_dir(),
        "source_subpath": "apps/discord",
        "check": lambda: any((d / "noxforge.theme.css").is_file() for d in get_discord_theme_dirs()),
    },
    "firefox": {
        "name": "Firefox / Zen / LibreWolf",
        "description": "Precision userChrome.css + userContent.css with Forge Notch tabs across profiles",
        "detect": lambda: bool(get_firefox_chrome_dirs()),
        "target_dir": lambda: get_firefox_chrome_dir(),
        "source_subpath": "browsers/firefox",
        "check": lambda: any((d / "userChrome.css").is_file() for d in get_firefox_chrome_dirs()),
    },
    "starship": {
        "name": "Starship Prompt",
        "description": "Minimalist Graphite & Obsidian shell prompt with Forge glyph cues",
        "detect": lambda: shutil.which("starship") is not None or (get_kde_config_dir() / "starship.toml").is_file(),
        "target_dir": lambda: get_kde_config_dir(),
        "source_subpath": "terminals/starship",
        "check": lambda: (get_kde_config_dir() / "starship.toml").is_file(),
    },
    "fastfetch": {
        "name": "Fastfetch Kinetic Studio",
        "description": "Opt-in Kinetic Studio v2 telemetry presets (Main / Cyber / Minimal) + ANSI logos",
        "opt_in": True,
        "detect": lambda: shutil.which("fastfetch") is not None or (get_kde_config_dir() / "fastfetch").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "fastfetch",
        "source_subpath": "tools/fastfetch",
        "check": lambda: (
            (get_kde_config_dir() / "fastfetch/config.jsonc").is_file()
            and "fastfetch" in load_ecosystem_state().get("apps", {})
        ),
    },
    "systemmonitor": {
        "name": "Plasma System Monitor",
        "description": "Plasma 6.8 telemetry page with GPU VRAM % & CPU/RAM sensors",
        "detect": lambda: shutil.which("plasma-systemmonitor") is not None or (get_xdg_data_home() / "plasma-systemmonitor").is_dir(),
        "target_dir": lambda: get_xdg_data_home() / "plasma-systemmonitor",
        "source_subpath": "apps/systemmonitor",
        "check": lambda: (get_xdg_data_home() / "plasma-systemmonitor/noxforge-telemetry.page").is_file(),
    },
    "vscode": {
        "name": "VS Code / Cursor",
        "description": "NoxForge dark color theme extension package",
        "detect": lambda: shutil.which("code") is not None or (Path.home() / ".vscode").is_dir(),
        "target_dir": lambda: Path.home() / ".vscode/extensions/noxforge-theme",
        "source_subpath": "editors/vscode",
        "check": lambda: (Path.home() / ".vscode/extensions/noxforge-theme/package.json").is_file(),
    },
    "helix": {
        "name": "Helix Editor",
        "description": "NoxForge TOML color themes for Helix",
        "detect": lambda: shutil.which("hx") is not None or (get_kde_config_dir() / "helix").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "helix/themes",
        "source_subpath": "editors/helix/themes",
        "check": lambda: (get_kde_config_dir() / "helix/themes/noxforge.toml").is_file(),
    },
    "neovim": {
        "name": "Neovim",
        "description": "Lua color schemes for Neovim",
        "detect": lambda: shutil.which("nvim") is not None or (get_kde_config_dir() / "nvim").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "nvim/colors",
        "source_subpath": "editors/neovim/colors",
        "check": lambda: (get_kde_config_dir() / "nvim/colors/noxforge.lua").is_file(),
    },
    "ghostty": {
        "name": "Ghostty Terminal",
        "description": "Ghostty terminal palette configs",
        "detect": lambda: shutil.which("ghostty") is not None or (get_kde_config_dir() / "ghostty").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "ghostty/themes",
        "source_subpath": "terminals/ghostty",
        "check": lambda: (get_kde_config_dir() / "ghostty/themes/noxforge").is_file(),
    },
    "kitty": {
        "name": "Kitty Terminal",
        "description": "Kitty color scheme configs",
        "detect": lambda: shutil.which("kitty") is not None or (get_kde_config_dir() / "kitty").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "kitty",
        "source_subpath": "terminals/kitty",
        "check": lambda: (get_kde_config_dir() / "kitty/noxforge.conf").is_file(),
    },
    "alacritty": {
        "name": "Alacritty Terminal",
        "description": "Alacritty TOML theme configurations",
        "detect": lambda: shutil.which("alacritty") is not None or (get_kde_config_dir() / "alacritty").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "alacritty/themes",
        "source_subpath": "terminals/alacritty",
        "check": lambda: (get_kde_config_dir() / "alacritty/themes/noxforge.toml").is_file(),
    },
    "foot": {
        "name": "Foot Terminal",
        "description": "Foot INI theme configurations",
        "detect": lambda: shutil.which("foot") is not None or (get_kde_config_dir() / "foot").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "foot/themes",
        "source_subpath": "terminals/foot",
        "check": lambda: (get_kde_config_dir() / "foot/themes/noxforge.ini").is_file(),
    },
    "obsidian": {
        "name": "Obsidian Note-Taking App",
        "description": "NoxForge & Obsidian OLED CSS snippet themes",
        "detect": lambda: (get_kde_config_dir() / "obsidian").is_dir() or (Path.home() / "Obsidian").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "obsidian/snippets",
        "source_subpath": "apps/obsidian",
        "check": lambda: (get_kde_config_dir() / "obsidian/snippets/noxforge.css").is_file(),
    },
    "rofi": {
        "name": "Rofi / Wofi Launcher",
        "description": "Precision dark .rasi configuration with Forge Notch geometry",
        "detect": lambda: shutil.which("rofi") is not None or (get_kde_config_dir() / "rofi").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "rofi",
        "source_subpath": "apps/rofi",
        "check": lambda: (get_kde_config_dir() / "rofi/noxforge.rasi").is_file(),
    },
    "yazi": {
        "name": "Yazi File Manager",
        "description": "Kinetic accent & Obsidian/Graphite theme.toml rules",
        "detect": lambda: shutil.which("yazi") is not None or (get_kde_config_dir() / "yazi").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "yazi",
        "source_subpath": "apps/yazi",
        "check": lambda: (get_kde_config_dir() / "yazi/theme.toml").is_file(),
    },
    "lazygit": {
        "name": "Lazygit TUI",
        "description": "Forge border & diff status colors (config.yml)",
        "detect": lambda: shutil.which("lazygit") is not None or (get_kde_config_dir() / "lazygit").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "lazygit",
        "source_subpath": "apps/lazygit",
        "check": lambda: (get_kde_config_dir() / "lazygit/config.yml").is_file(),
    },
    "zellij": {
        "name": "Zellij Multiplexer",
        "description": "KDL terminal palette theme definitions",
        "detect": lambda: shutil.which("zellij") is not None or (get_kde_config_dir() / "zellij").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "zellij/themes",
        "source_subpath": "terminals/zellij",
        "check": lambda: (get_kde_config_dir() / "zellij/themes/noxforge.kdl").is_file(),
    },
    "tmux": {
        "name": "tmux Multiplexer",
        "description": "Forge statusline and pane border conf",
        "detect": lambda: shutil.which("tmux") is not None or (get_kde_config_dir() / "tmux").is_dir() or (Path.home() / ".tmux.conf").is_file(),
        "target_dir": lambda: get_kde_config_dir() / "tmux",
        "source_subpath": "terminals/tmux",
        "check": lambda: (get_kde_config_dir() / "tmux/noxforge.conf").is_file(),
    },
    "bat": {
        "name": "bat Syntax Highlighter",
        "description": "Sublime/TextMate NoxForge & Obsidian .tmTheme syntax palettes",
        "detect": lambda: shutil.which("bat") is not None or shutil.which("batcat") is not None or (get_kde_config_dir() / "bat").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "bat/themes",
        "source_subpath": "terminals/bat",
        "check": lambda: (get_kde_config_dir() / "bat/themes/NoxForge.tmTheme").is_file(),
    },
    "delta": {
        "name": "git-delta Diff Viewer",
        "description": "Precision syntax-highlighted git diff theme (noxforge.gitconfig)",
        "detect": lambda: shutil.which("delta") is not None or (get_kde_config_dir() / "delta").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "delta",
        "source_subpath": "terminals/delta",
        "check": lambda: (get_kde_config_dir() / "delta/noxforge.gitconfig").is_file(),
    },
    "fzf": {
        "name": "fzf Fuzzy Finder",
        "description": "FZF_DEFAULT_OPTS theme exports for POSIX shells and Fish",
        "detect": lambda: shutil.which("fzf") is not None or (get_kde_config_dir() / "fzf").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "fzf",
        "source_subpath": "terminals/fzf",
        "check": lambda: (get_kde_config_dir() / "fzf/noxforge.sh").is_file(),
    },
    "eza": {
        "name": "eza Directory Listing",
        "description": "Semantic file-type color palette (theme.yml)",
        "detect": lambda: shutil.which("eza") is not None or (get_kde_config_dir() / "eza").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "eza",
        "source_subpath": "terminals/eza",
        "check": lambda: (get_kde_config_dir() / "eza/theme.yml").is_file(),
    },
    "wofi": {
        "name": "Wofi Wayland Launcher",
        "description": "Wayland-native GTK CSS launcher theme with Forge Notch selection",
        "detect": lambda: shutil.which("wofi") is not None or (get_kde_config_dir() / "wofi").is_dir(),
        "target_dir": lambda: get_kde_config_dir() / "wofi",
        "source_subpath": "apps/wofi",
        "check": lambda: (get_kde_config_dir() / "wofi/style.css").is_file(),
    },
}


def render_ecosystem_content(raw_text: str, profile: str, accent_hex: str) -> str:
    """Inject active profile surface and full 6-accent palette into a deployed ecosystem file."""
    is_obsidian = profile.strip().lower() == "obsidian"
    pal = resolve_accent_palette(accent_hex, is_obsidian=is_obsidian)
    acc = pal["accent"]
    acc_pressed = pal["accentPressed"]
    acc_soft = pal.get("accentSoft", pal["surfaceSelected"])
    acc_muted = pal.get("accentMuted", acc_pressed)
    surf_sel = pal["surfaceSelected"]

    text = raw_text
    if acc.upper() != "#A3FF47":
        text = text.replace("#A3FF47", acc).replace("#a3ff47", acc.lower())
        text = text.replace("A3FF47", acc.lstrip("#")).replace("a3ff47", acc.lstrip("#").lower())
        text = text.replace("#82D936", acc_pressed).replace("#82d936", acc_pressed.lower())
        text = text.replace("#243528", acc_soft).replace("#243528".lower(), acc_soft.lower())
        text = text.replace("#71994F", acc_muted).replace("#71994f", acc_muted.lower())
        text = text.replace("#223429", surf_sel).replace("#192D1E", surf_sel)
        text = text.replace("#223429".lower(), surf_sel.lower()).replace("#192d1e", surf_sel.lower())
        r, g, b = noxforge_core.hex_to_rgb_tuple(acc)
        text = text.replace("38;2;163;255;71", f"38;2;{r};{g};{b}")
        text = text.replace("163,255,71", f"{r},{g},{b}")
        text = text.replace("163, 255, 71", f"{r}, {g}, {b}")
    elif is_obsidian:
        text = text.replace("#223429", surf_sel).replace("#223429".lower(), surf_sel.lower())
    return text


def _deploy_tracked_file(
    src_file: Path,
    dst_file: Path,
    profile: str,
    accent_hex: str,
    existing_meta: dict[str, dict[str, Any]] | None = None,
    *,
    replacements: dict[str, str] | None = None,
    record_ownership: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Safely back up existing user file or symlink before writing rendered NoxForge content."""
    is_binary = False
    rendered = ""
    try:
        raw = src_file.read_text(encoding="utf-8")
        rendered = render_ecosystem_content(raw, profile=profile, accent_hex=accent_hex)
        for marker, value in (replacements or {}).items():
            rendered = rendered.replace(marker, value)
    except UnicodeDecodeError:
        is_binary = True

    bak_file = Path(str(dst_file) + BACKUP_SUFFIX)
    dst_key = str(dst_file)
    had_original = False
    was_symlink = False
    symlink_target: str | None = None
    prev_meta = existing_meta.get(dst_key) if existing_meta is not None else None

    if bak_file.is_symlink():
        had_original = True
        was_symlink = True
        symlink_target = os.readlink(bak_file)
    elif bak_file.is_file():
        had_original = True
    elif prev_meta is not None:
        # Target is already managed by NoxForge; preserve original metadata without backing up NoxForge output
        had_original = bool(prev_meta.get("hadOriginal", False))
        was_symlink = bool(prev_meta.get("wasSymlink", False))
        symlink_target = prev_meta.get("symlinkTarget")
    elif dst_file.is_symlink():
        symlink_target = os.readlink(dst_file)
        was_symlink = True
        had_original = True
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(symlink_target, bak_file)
    elif dst_file.is_file():
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dst_file, bak_file)
        had_original = True

    ownership: dict[str, Any] = {
        "target": dst_key,
        "backup": str(bak_file) if had_original else None,
        "hadOriginal": had_original,
    }
    if was_symlink and symlink_target is not None:
        ownership["wasSymlink"] = True
        ownership["symlinkTarget"] = symlink_target

    dst_file.parent.mkdir(parents=True, exist_ok=True)
    if record_ownership is not None:
        record_ownership(ownership)

    if is_binary:
        tmp_file = tempfile.NamedTemporaryFile(mode="wb", dir=dst_file.parent, delete=False)
        tmp_path = Path(tmp_file.name)
        try:
            tmp_file.close()
            shutil.copy2(src_file, tmp_path)
            tmp_path.replace(dst_file)
        finally:
            tmp_path.unlink(missing_ok=True)
    else:
        tmp_file = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dst_file.parent, delete=False)
        tmp_path = Path(tmp_file.name)
        try:
            with tmp_file:
                tmp_file.write(rendered)
            tmp_path.replace(dst_file)
        finally:
            tmp_path.unlink(missing_ok=True)
    return ownership


def ecosystem_status() -> dict[str, Any]:
    state = load_ecosystem_state().get("apps", {})
    result: dict[str, Any] = {}
    for app_id, app in SUPPORTED_ECOSYSTEM_APPS.items():
        detected = bool(app["detect"]())
        installed = bool(app["check"]())
        app_state = state.get(app_id, {})
        files_meta = app_state.get("files", [])
        has_original_backup = any(
            bool(
                f.get("hadOriginal", False)
                or (f.get("backup") and (Path(f["backup"]).is_file() or Path(f["backup"]).is_symlink()))
            )
            for f in files_meta
            if isinstance(f, dict)
        )
        has_backup = has_original_backup or bool(app_id in state and installed)
        result[app_id] = {
            "name": app["name"],
            "description": app["description"],
            "detected": detected,
            "installed": installed,
            "hasBackup": has_backup,
            "hasOriginalBackup": has_original_backup,
            "syncedProfile": app_state.get("profile"),
            "syncedAccent": app_state.get("accent"),
        }
    return result


def ecosystem_apply(
    app_names: list[str] | None = None,
    dry_run: bool = False,
    profile: str | None = None,
    accent_hex: str | None = None,
    include_undetected: bool = False,
) -> dict[str, Any]:
    explicit_targets = bool(app_names and "all" not in app_names)
    if explicit_targets and app_names:
        targets = app_names
    else:
        targets = [
            app_id
            for app_id, meta in SUPPORTED_ECOSYSTEM_APPS.items()
            if not meta.get("opt_in", False)
        ]
    applied: list[str] = []
    skipped: list[str] = []
    errors: dict[str, str] = {}

    status = get_current_status()
    active_profile = (profile or status.get("profile") or "graphite").lower()
    if active_profile not in ("graphite", "obsidian"):
        active_profile = "graphite"
    is_obsidian = active_profile == "obsidian"
    active_accent = accent_hex or status.get("accentHex") or get_active_accent_hex()

    state = load_ecosystem_state()
    apps_state: dict[str, Any] = state.setdefault("apps", {})

    primary_pairs = {
        "zed": ("noxforge.json", "noxforge_obsidian.json"),
        "btop": ("noxforge.theme", "noxforge_obsidian.theme"),
        "helix": ("noxforge.toml", "noxforge_obsidian.toml"),
        "neovim": ("noxforge.lua", "noxforge_obsidian.lua"),
        "ghostty": ("noxforge", "noxforge-obsidian"),
        "kitty": ("noxforge.conf", "noxforge-obsidian.conf"),
        "alacritty": ("noxforge.toml", "noxforge-obsidian.toml"),
        "foot": ("noxforge.ini", "noxforge-obsidian.ini"),
        "obsidian": ("noxforge.css", "noxforge_obsidian.css"),
        "rofi": ("noxforge.rasi", "noxforge_obsidian.rasi"),
        "yazi": ("theme.toml", "theme_obsidian.toml"),
        "lazygit": ("config.yml", "config_obsidian.yml"),
        "zellij": ("noxforge.kdl", "noxforge_obsidian.kdl"),
        "tmux": ("noxforge.conf", "noxforge_obsidian.conf"),
        "bat": ("NoxForge.tmTheme", "NoxForgeObsidian.tmTheme"),
        "delta": ("noxforge.gitconfig", "noxforge_obsidian.gitconfig"),
        "fzf": ("noxforge.sh", "noxforge_obsidian.sh"),
        "eza": ("theme.yml", "theme_obsidian.yml"),
        "wofi": ("style.css", "style_obsidian.css"),
    }

    for app_id in targets:
        if app_id not in SUPPORTED_ECOSYSTEM_APPS:
            errors[app_id] = f"Unknown ecosystem application: {app_id}"
            continue
        app = SUPPORTED_ECOSYSTEM_APPS[app_id]
        if not explicit_targets and not include_undetected and not bool(app["detect"]()):
            skipped.append(app_id)
            continue
        src = find_asset(app["source_subpath"]) or (find_asset("fastfetch") if app_id == "fastfetch" else None)
        if not src or not src.exists():
            errors[app_id] = f"Source assets not found: {app['source_subpath']}"
            continue
        target_dir = app["target_dir"]()
        if not target_dir:
            skipped.append(app_id)
            continue
        try:
            deployed_files: list[dict[str, Any]] = []
            existing_list = apps_state.get(app_id, {}).get("files", [])
            existing_meta = {
                str(f["target"]): f
                for f in existing_list
                if isinstance(f, dict) and "target" in f
            }
            if not dry_run:
                prev_app_state = apps_state.get(app_id, {})
                tracked_files = dict(existing_meta)

                def _record_ownership(
                    entry: dict[str, Any],
                    _app_id: str = app_id,
                    _prev: dict[str, Any] = prev_app_state,
                    _tracked: dict[str, dict[str, Any]] = tracked_files,
                ) -> None:
                    _tracked[entry["target"]] = entry
                    apps_state[_app_id] = {**_prev, "files": list(_tracked.values())}
                    save_ecosystem_state(state)

                target_dir.mkdir(parents=True, exist_ok=True)
                if app_id == "starship":
                    starship_src = src / ("starship-obsidian.toml" if is_obsidian and (src / "starship-obsidian.toml").is_file() else "starship.toml")
                    deployed_files.append(
                        _deploy_tracked_file(
                            starship_src,
                            target_dir / "starship.toml",
                            active_profile,
                            active_accent,
                            existing_meta,
                            record_ownership=_record_ownership,
                        )
                    )
                elif app_id == "fastfetch":
                    ff_preset = str(_load_preferences().get("fastfetchPreset") or "main")
                    if ff_preset not in FASTFETCH_PRESETS:
                        ff_preset = "main"
                    manage_fastfetch(
                        preset=ff_preset,
                        profile=active_profile,
                        accent_hex=active_accent,
                        state=state,
                    )
                    applied.append(app_id)
                    continue
                elif app_id == "firefox":
                    chrome_dirs = get_firefox_chrome_dirs() or [target_dir]
                    src_chrome = src / ("userChrome_obsidian.css" if is_obsidian and (src / "userChrome_obsidian.css").is_file() else "userChrome.css")
                    src_content = src / ("userContent_obsidian.css" if is_obsidian and (src / "userContent_obsidian.css").is_file() else "userContent.css")
                    for cdir in chrome_dirs:
                        cdir.mkdir(parents=True, exist_ok=True)
                        deployed_files.append(
                            _deploy_tracked_file(
                                src_chrome,
                                cdir / "userChrome.css",
                                active_profile,
                                active_accent,
                                existing_meta,
                                record_ownership=_record_ownership,
                            )
                        )
                        if src_content.is_file():
                            deployed_files.append(
                                _deploy_tracked_file(
                                    src_content,
                                    cdir / "userContent.css",
                                    active_profile,
                                    active_accent,
                                    existing_meta,
                                    record_ownership=_record_ownership,
                                )
                            )
                elif app_id == "discord":
                    disc_dirs = get_discord_theme_dirs() or [target_dir]
                    for ddir in disc_dirs:
                        ddir.mkdir(parents=True, exist_ok=True)
                        for item in sorted(src.iterdir()):
                            if item.is_file():
                                item_src = item
                                if item.name == "noxforge.theme.css" and is_obsidian and (src / "noxforge_obsidian.theme.css").is_file():
                                    item_src = src / "noxforge_obsidian.theme.css"
                                deployed_files.append(
                                    _deploy_tracked_file(
                                        item_src,
                                        ddir / item.name,
                                        active_profile,
                                        active_accent,
                                        existing_meta,
                                        record_ownership=_record_ownership,
                                    )
                                )
                elif src.is_dir():
                    std_name, obs_name = primary_pairs.get(app_id, ("", ""))
                    for item in sorted(src.iterdir()):
                        if item.is_file():
                            item_src = item
                            if std_name and item.name == std_name and is_obsidian and (src / obs_name).is_file():
                                item_src = src / obs_name
                            deployed_files.append(
                                _deploy_tracked_file(
                                    item_src,
                                    target_dir / item.name,
                                    active_profile,
                                    active_accent,
                                    existing_meta,
                                    record_ownership=_record_ownership,
                                )
                            )
                        elif item.is_dir():
                            sub_dst = target_dir / item.name
                            sub_dst.mkdir(parents=True, exist_ok=True)
                            for sub_item in sorted(item.iterdir()):
                                if sub_item.is_file():
                                    deployed_files.append(
                                        _deploy_tracked_file(
                                            sub_item,
                                            sub_dst / sub_item.name,
                                            active_profile,
                                            active_accent,
                                            existing_meta,
                                            record_ownership=_record_ownership,
                                        )
                                    )
                elif src.is_file():
                    deployed_files.append(
                        _deploy_tracked_file(
                            src,
                            target_dir / src.name,
                            active_profile,
                            active_accent,
                            existing_meta,
                            record_ownership=_record_ownership,
                        )
                    )

                apps_state[app_id] = {
                    "profile": active_profile,
                    "accent": active_accent,
                    "files": deployed_files,
                }
            applied.append(app_id)
        except Exception as err:
            errors[app_id] = str(err)

    if not dry_run and applied:
        save_ecosystem_state(state)

    return {
        "status": "applied" if not dry_run else "dry-run",
        "profile": active_profile,
        "accent": active_accent,
        "applied": applied,
        "skipped": skipped,
        "errors": errors,
    }


def ecosystem_restore(app_names: list[str] | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Restore .noxforge.bak backups or remove NoxForge-deployed files for ecosystem apps."""
    state = load_ecosystem_state()
    apps_state: dict[str, Any] = state.get("apps", {})
    targets = app_names if app_names and "all" not in app_names else list(apps_state.keys() or SUPPORTED_ECOSYSTEM_APPS.keys())

    restored: list[str] = []
    skipped: list[str] = []
    errors: dict[str, str] = {}

    for app_id in targets:
        if app_id not in SUPPORTED_ECOSYSTEM_APPS:
            errors[app_id] = f"Unknown ecosystem application: {app_id}"
            continue
        app_entry = apps_state.get(app_id)
        target_dir = SUPPORTED_ECOSYSTEM_APPS[app_id]["target_dir"]()
        files_meta: list[dict[str, Any]] = app_entry.get("files", []) if isinstance(app_entry, dict) else []

        # Fallback discovery of .noxforge.bak files across target directories if state entry is absent
        if not files_meta:
            search_dirs: list[Path] = []
            if app_id == "firefox":
                search_dirs = get_firefox_chrome_dirs()
            elif app_id == "discord":
                search_dirs = get_discord_theme_dirs()
            elif target_dir:
                search_dirs = [target_dir]
            seen_baks: set[str] = set()
            for sdir in search_dirs:
                if not sdir.is_dir():
                    continue
                for bak in sorted(sdir.rglob(f"*{BACKUP_SUFFIX}")):
                    bak_key = str(bak)
                    if bak_key in seen_baks:
                        continue
                    seen_baks.add(bak_key)
                    orig = Path(bak_key[: -len(BACKUP_SUFFIX)])
                    meta_entry: dict[str, Any] = {"target": str(orig), "backup": bak_key, "hadOriginal": True}
                    if bak.is_symlink():
                        meta_entry["wasSymlink"] = True
                        meta_entry["symlinkTarget"] = os.readlink(bak)
                    files_meta.append(meta_entry)

        if not files_meta and app_id not in apps_state:
            skipped.append(app_id)
            continue

        try:
            if not dry_run:
                for fmeta in files_meta:
                    target_path = Path(fmeta["target"])
                    backup_str = fmeta.get("backup")
                    backup_path = Path(backup_str) if backup_str else Path(str(target_path) + BACKUP_SUFFIX)
                    if fmeta.get("wasSymlink") and fmeta.get("symlinkTarget"):
                        if target_path.is_symlink() or target_path.is_file():
                            target_path.unlink()
                        target_path.parent.mkdir(parents=True, exist_ok=True)
                        os.symlink(str(fmeta["symlinkTarget"]), target_path)
                        if backup_path.is_symlink() or backup_path.is_file():
                            backup_path.unlink()
                    elif backup_path.is_symlink():
                        link_target = os.readlink(backup_path)
                        if target_path.is_symlink() or target_path.is_file():
                            target_path.unlink()
                        target_path.parent.mkdir(parents=True, exist_ok=True)
                        os.symlink(link_target, target_path)
                        backup_path.unlink()
                    elif backup_path.is_file():
                        target_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(backup_path, target_path)
                        backup_path.unlink()
                    elif not fmeta.get("hadOriginal", False) and (target_path.is_file() or target_path.is_symlink()):
                        target_path.unlink()
                apps_state.pop(app_id, None)
            restored.append(app_id)
        except Exception as err:
            errors[app_id] = str(err)

    if not dry_run:
        save_ecosystem_state(state)

    return {
        "status": "restored" if not dry_run else "dry-run",
        "restored": restored,
        "skipped": skipped,
        "errors": errors,
    }


def sync_tracked_ecosystem(
    profile: str | None = None,
    accent_hex: str | None = None,
    dry_run: bool = False,
) -> list[str]:
    """Automatically synchronize all previously deployed ecosystem apps."""
    state = load_ecosystem_state()
    tracked_apps = list(state.get("apps", {}).keys())
    if not tracked_apps:
        return []
    res = ecosystem_apply(app_names=tracked_apps, dry_run=dry_run, profile=profile, accent_hex=accent_hex)
    return list(res.get("applied", []))


def manage_fastfetch(
    preset: str = "main",
    action: str = "apply",
    dry_run: bool = False,
    *,
    profile: str | None = None,
    accent_hex: str | None = None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Configure or inspect Fastfetch Kinetic Studio v2 presets (main, cyber, minimal)."""
    act = (action or "apply").strip().lower()
    cfg_dir = get_kde_config_dir() / "fastfetch"
    target_cfg = cfg_dir / "config.jsonc"
    prefs = _load_preferences()
    active_preset = str(prefs.get("fastfetchPreset") or "main")

    if act == "status":
        return {
            "status": "ok",
            "installed": target_cfg.is_file(),
            "preset": active_preset,
            "availablePresets": list(FASTFETCH_PRESETS.keys()),
            "configPath": str(target_cfg),
        }

    chosen = (preset or "main").strip().lower()
    if chosen not in FASTFETCH_PRESETS:
        raise ValueError(f"Unknown fastfetch preset: {preset!r}. Expected one of: {', '.join(FASTFETCH_PRESETS)}")

    cfg_name, logo_name = FASTFETCH_PRESETS[chosen]
    src_dir = find_asset("tools/fastfetch") or find_asset("fastfetch")
    if not src_dir or not (src_dir / cfg_name).is_file():
        raise FileNotFoundError(f"Fastfetch preset asset not found: {cfg_name}")

    status = get_current_status()
    raw_profile = (profile or status.get("profile") or "graphite").strip().lower()
    active_profile = raw_profile if raw_profile in ("graphite", "obsidian") else "graphite"
    active_accent = accent_hex or status.get("accentHex") or get_active_accent_hex()

    if not dry_run:
        ecosystem_state = load_ecosystem_state() if state is None else state
        apps = ecosystem_state.setdefault("apps", {})
        previous = apps.get("fastfetch", {})
        tracked = {
            str(entry["target"]): entry for entry in previous.get("files", [])
            if isinstance(entry, dict) and "target" in entry
        }

        def record_ownership(entry: dict[str, Any]) -> None:
            tracked[entry["target"]] = entry
            # Persist each receipt before its write so an interrupted apply remains restorable.
            apps["fastfetch"] = {**previous, "files": list(tracked.values())}
            save_ecosystem_state(ecosystem_state)

        logo_dst = cfg_dir / logo_name
        if (src_dir / logo_name).is_file():
            _deploy_tracked_file(
                src_dir / logo_name, logo_dst, active_profile, active_accent, tracked,
                record_ownership=record_ownership,
            )
        _deploy_tracked_file(
            src_dir / cfg_name, target_cfg, active_profile, active_accent, tracked,
            replacements={"__NOXFORGE_FASTFETCH_LOGO__": json.dumps(str(logo_dst), ensure_ascii=False)[1:-1]},
            record_ownership=record_ownership,
        )

        apps["fastfetch"] = {
            "profile": active_profile,
            "accent": active_accent,
            "preset": chosen,
            "files": list(tracked.values()),
        }
        save_ecosystem_state(ecosystem_state)
        prefs["fastfetchPreset"] = chosen
        _save_preferences(prefs)

    return {
        "status": "applied" if not dry_run else "dry-run",
        "preset": chosen,
        "configPath": str(target_cfg),
        "logoPath": str(cfg_dir / logo_name),
        "accent": active_accent,
    }
