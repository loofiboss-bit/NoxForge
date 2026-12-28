"""Desktop profile, accent, GTK, Aurorae, Union, KWin CSD, Flatpak, schedule, and live reload orchestration."""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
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
VERSION = noxforge_core.get_app_version()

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

from .ecosystem import (  # noqa: F401
    FASTFETCH_PRESETS,
    SUPPORTED_ECOSYSTEM_APPS,
    ecosystem_apply,
    ecosystem_restore,
    ecosystem_status,
    find_asset,
    load_ecosystem_state,
    manage_fastfetch,
    render_ecosystem_content,
    save_ecosystem_state,
    sync_tracked_ecosystem,
)


def notify_plasma_kwin() -> None:
    """Notify KWin window decorations safely without triggering SIGSEGV or shell teardown."""
    qdbus = shutil.which("qdbus-qt6") or shutil.which("qdbus6") or shutil.which("qdbus")
    if qdbus:
        run_cmd([qdbus, "org.kde.KWin", "/KWin", "reconfigure"])
    elif shutil.which("dbus-send"):
        run_cmd(["dbus-send", "--session", "--type=method_call", "--dest=org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure"])


def _is_live_user_session() -> bool:
    """Return True only when operating on the real user config dir and reload is not suppressed."""
    if os.environ.get("NOXFORGE_SKIP_LIVE_RELOAD") == "1":
        return False
    try:
        return get_kde_config_dir().resolve() == (Path.home() / ".config").resolve()
    except OSError:
        return False


def _signal_own_processes(comm_names: tuple[str, ...], sig: int) -> list[str]:
    """Send a signal only to processes owned by the current UID matching comm_names."""
    signaled: list[str] = []
    my_uid = os.getuid()
    proc_root = Path("/proc")
    if not proc_root.is_dir():
        return signaled
    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            comm = (entry / "comm").read_text(encoding="utf-8", errors="ignore").strip()
            if comm not in comm_names:
                continue
            status_txt = (entry / "status").read_text(encoding="utf-8", errors="ignore")
            uid_match = re.search(r"^Uid:\s+(\d+)", status_txt, re.MULTILINE)
            if not uid_match or int(uid_match.group(1)) != my_uid:
                continue
            os.kill(int(entry.name), sig)
            if comm not in signaled:
                signaled.append(comm)
        except (OSError, ValueError):
            continue
    return signaled


def reload_running_apps(
    profile: str | None = None,
    accent_hex: str | None = None,
    *,
    dry_run: bool = False,
    no_reload: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Perform live hot-reload across Plasma, KWin, GTK/gsettings, terminals, tmux, and Neovim."""
    if dry_run or no_reload or (not force and not _is_live_user_session()):
        return {"status": "skipped", "reloaded": []}

    reloaded: list[str] = []
    is_obsidian = (profile or "").strip().lower() == "obsidian"
    gtk_theme = "NoxForgeObsidian" if is_obsidian else "NoxForge"

    # 1. Purge stale KF6Svg / icon / Plasma caches so updated SVG/icon trees render immediately
    cache_dir = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    if cache_dir.is_dir():
        for pattern in (
            "ksvg-elements",
            "icon-cache.kcache",
            "plasma_theme_*.kcache",
            "plasma-svgelements-*",
            "plasma_svgelements*",
        ):
            for match in cache_dir.glob(pattern):
                try:
                    if match.is_dir():
                        shutil.rmtree(match, ignore_errors=True)
                    else:
                        match.unlink(missing_ok=True)
                except OSError:
                    pass
        reloaded.append("caches")

    # Remove orphaned user-local icon-theme.cache if no local index.theme shadows system icons
    user_icon_dir = get_xdg_data_home() / "icons/NoxForge"
    if user_icon_dir.is_dir() and not (user_icon_dir / "index.theme").is_file():
        orphan_cache = user_icon_dir / "icon-theme.cache"
        if orphan_cache.is_file():
            try:
                orphan_cache.unlink(missing_ok=True)
            except OSError:
                pass

    # 2. KGlobalSettings PaletteChanged (0) + IconChanged (4) & KWin reconfigure
    qdbus = shutil.which("qdbus-qt6") or shutil.which("qdbus6") or shutil.which("qdbus")
    if qdbus:
        run_cmd([qdbus, "org.kde.KGlobalSettings", "/KGlobalSettings", "notifyChange", "0", "0"])
        run_cmd([qdbus, "org.kde.KGlobalSettings", "/KGlobalSettings", "notifyChange", "4", "0"])
        reloaded.append("kglobalsettings")
    notify_plasma_kwin()
    reloaded.append("kwin")

    # 2. GTK / Libadwaita gsettings refresh
    if shutil.which("gsettings"):
        run_cmd(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", gtk_theme])
        run_cmd(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", "prefer-dark"])
        reloaded.append("gsettings")

    # 3. Current-UID terminal hot-reload via SIGUSR1 (Kitty, Foot, Ghostty)
    for proc_name in _signal_own_processes(("kitty", "foot", "ghostty"), signal.SIGUSR1):
        reloaded.append(f"sigusr1:{proc_name}")

    # 4. Active tmux server reload
    tmux_conf = Path.home() / ".config/tmux/noxforge.conf"
    if shutil.which("tmux") and tmux_conf.is_file():
        probe = run_cmd(["tmux", "list-sessions"])
        if probe.returncode == 0:
            run_cmd(["tmux", "source-file", str(tmux_conf)])
            reloaded.append("tmux")

    # 5. Active Neovim RPC sockets reload
    runtime_dir = Path(os.environ.get("XDG_RUNTIME_DIR", ""))
    if shutil.which("nvim") and runtime_dir.is_dir():
        scheme_cmd = "noxforge_obsidian" if is_obsidian else "noxforge"
        for sock in sorted(runtime_dir.glob("nvim.*.0")):
            run_cmd(["nvim", "--server", str(sock), "--remote-send", f"<C-\\><C-N>:colorscheme {scheme_cmd}<CR>"])
            if "neovim" not in reloaded:
                reloaded.append("neovim")

    return {"status": "reloaded", "reloaded": reloaded, "accent": accent_hex}


def sync_aurorae_accent(
    accent_hex: str,
    profile: str | None = None,
    dry_run: bool = False,
) -> list[str]:
    """Re-tint user-local Aurorae decoration.svg accent rail to match active Forge accent."""
    if not accent_hex or not accent_hex.startswith("#"):
        return []
    pal = resolve_accent_palette(accent_hex, is_obsidian=((profile or "").strip().lower() == "obsidian"))
    target_accent = pal["accent"]
    data_home = get_xdg_data_home()
    updated: list[str] = []

    theme_ids = (
        (THEME_OBSIDIAN_ID,)
        if (profile or "").strip().lower() == "obsidian"
        else ((THEME_GRAPHITE_ID,) if (profile or "").strip().lower() == "graphite" else (THEME_GRAPHITE_ID, THEME_OBSIDIAN_ID))
    )
    def _aurorae_version(directory: Path) -> tuple[int, ...]:
        meta = directory / "metadata.json"
        if meta.is_file():
            try:
                ver_str = str(json.loads(meta.read_text(encoding="utf-8")).get("KPlugin", {}).get("Version", ""))
                nums = [int(p) for p in re.findall(r"\d+", ver_str)]
                if nums:
                    return tuple(nums)
            except Exception:
                pass
        return ()

    for theme_id in theme_ids:
        user_dir = data_home / "aurorae/themes" / theme_id
        user_deco = user_dir / "decoration.svg"
        base_deco = user_dir / ".decoration.base.svg"

        upstream_dir = next(
            (
                cand
                for cand in (
                    Path("/usr/share/aurorae/themes") / theme_id,
                    ROOT / "aurorae" / theme_id,
                )
                if (cand / "decoration.svg").is_file()
            ),
            None,
        )
        source_dir = user_dir if user_deco.is_file() else upstream_dir
        if source_dir is None:
            continue

        if not dry_run:
            # Refresh stale user-local Aurorae copies when a newer system/repo version exists,
            # while preserving any user opacity customization applied via noxforge-opacity.
            needs_refresh = (
                upstream_dir is not None
                and user_deco.is_file()
                and _aurorae_version(upstream_dir) > _aurorae_version(user_dir)
            )
            if (source_dir.resolve() != user_dir.resolve() and not user_deco.is_file()) or needs_refresh:
                preserved_opacity: str | None = None
                if needs_refresh and base_deco.is_file():
                    m_op = re.search(r'\bfill-opacity="([^"]+)"', base_deco.read_text(encoding="utf-8", errors="ignore"))
                    if m_op:
                        preserved_opacity = m_op.group(1)
                copy_from = upstream_dir if needs_refresh and upstream_dir is not None else source_dir
                user_dir.mkdir(parents=True, exist_ok=True)
                for item in copy_from.iterdir():
                    if item.is_file():
                        shutil.copy2(item, user_dir / item.name)
                if user_deco.is_file():
                    fresh_base = user_deco.read_text(encoding="utf-8")
                    if preserved_opacity:
                        fresh_base = re.sub(
                            r'(\.NoxForge-Panel\s*\{[^}]*fill-opacity:\s*)([0-9.]+)',
                            rf"\g<1>{preserved_opacity}",
                            fresh_base,
                        )
                    base_deco.write_text(fresh_base, encoding="utf-8")
            if not base_deco.is_file() and user_deco.is_file():
                shutil.copy2(user_deco, base_deco)
            # Preserve any user-customized active/inactive titlebar opacity applied via noxforge-opacity
            # so accent switches never silently wipe custom Aurorae transparency.
            custom_active_op: float | None = None
            custom_inactive_op: float | None = None
            receipt_path = user_dir / ".noxforge-customization.json"
            if receipt_path.is_file():
                try:
                    receipt_data = json.loads(receipt_path.read_text(encoding="utf-8"))
                    rec = receipt_data.get("recipe", {})
                    if isinstance(rec, dict):
                        if isinstance(rec.get("aurorae_active"), (int, float)):
                            custom_active_op = float(rec["aurorae_active"])
                        if isinstance(rec.get("aurorae_inactive"), (int, float)):
                            custom_inactive_op = float(rec["aurorae_inactive"])
                except (OSError, ValueError, TypeError):
                    pass
            if custom_active_op is None and user_deco.is_file():
                existing_svg = user_deco.read_text(encoding="utf-8", errors="ignore")
                m_act = re.search(r'id="decoration-top"[^>]*?fill-opacity="([0-9.]+)"', existing_svg)
                m_inact = re.search(r'id="decoration-inactive-top"[^>]*?fill-opacity="([0-9.]+)"', existing_svg)
                if m_act:
                    try:
                        custom_active_op = float(m_act.group(1))
                    except ValueError:
                        pass
                if m_inact:
                    try:
                        custom_inactive_op = float(m_inact.group(1))
                    except ValueError:
                        pass

            src_svg = base_deco if base_deco.is_file() else user_deco
            if src_svg.is_file():
                text = src_svg.read_text(encoding="utf-8")
                if custom_active_op is not None or custom_inactive_op is not None:
                    act_val = f"{custom_active_op:.2f}" if custom_active_op is not None else None
                    inact_val = f"{custom_inactive_op:.2f}" if custom_inactive_op is not None else None

                    def _preserve_opacity(match: re.Match[str]) -> str:
                        tag = match.group(0)
                        is_inact = 'id="decoration-inactive-' in tag
                        op_str = inact_val if is_inact else act_val
                        if not op_str:
                            return tag
                        if 'fill-opacity="' in tag:
                            return re.sub(r'fill-opacity="[0-9.]+"', f'fill-opacity="{op_str}"', tag)
                        return tag

                    text = re.sub(
                        r'<g\s+id="decoration-(?:inactive-)?(?:top|topleft|topright|center|left|right|bottom|bottomleft|bottomright)"[^>]*>.*?</g>',
                        _preserve_opacity,
                        text,
                        flags=re.DOTALL,
                    )
                recolored = text.replace("#A3FF47", target_accent).replace("#a3ff47", target_accent.lower())
                user_deco.write_text(recolored, encoding="utf-8")
                # Keep decoration.svgz in sync because KWin/Aurorae prefers .svgz over .svg
                try:
                    import gzip
                    (user_dir / "decoration.svgz").write_bytes(
                        gzip.compress(recolored.encode("utf-8"), mtime=0)
                    )
                except OSError:
                    pass
        updated.append(str(user_deco))
    return updated


def get_active_accent_hex() -> str:
    """Return the active accent hex color from kdeglobals or default Electric Lime."""
    accent_rgb = read_kconfig("kdeglobals", "General", "AccentColor", "").strip()
    if accent_rgb:
        parts = [p.strip() for p in accent_rgb.split(",")]
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            r, g, b = (max(0, min(255, int(p))) for p in parts)
            return f"#{r:02X}{g:02X}{b:02X}"
    return ACCENT_COLORS["lime"]


def find_gtk_theme_css(gtk_theme: str, gtk_dir: str) -> Path | None:
    """Locate the installed or repository GTK CSS base file for @import chaining."""
    data_home = get_xdg_data_home()
    candidates = [
        data_home / "themes" / gtk_theme / gtk_dir / "gtk.css",
        Path("/usr/share/themes") / gtk_theme / gtk_dir / "gtk.css",
        ROOT / "themes" / gtk_theme / gtk_dir / "gtk.css",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    return None


def sync_gtk_config(
    profile: str | None = None,
    accent_hex: str | None = None,
    dry_run: bool = False,
) -> list[str]:
    """Maintain non-destructive @import + @define-color chain in ~/.config/gtk-{3,4}.0/gtk.css."""
    config_dir = get_kde_config_dir()
    active_profile = (profile or "").strip().lower()
    if active_profile not in ("graphite", "obsidian"):
        status = get_current_status()
        active_profile = "obsidian" if status.get("profile") == "obsidian" else "graphite"

    is_obsidian = active_profile == "obsidian"
    gtk_theme = "NoxForgeObsidian" if is_obsidian else "NoxForge"
    effective_hex = accent_hex if accent_hex is not None else get_active_accent_hex()

    modified: list[str] = []
    for gtk_dir in ("gtk-3.0", "gtk-4.0"):
        css_file = config_dir / gtk_dir / "gtk.css"
        existing = css_file.read_text(encoding="utf-8") if css_file.is_file() else ""
        charset_lines: list[str] = []
        lines: list[str] = []
        for line in existing.splitlines():
            stripped = line.strip()
            if re.match(r"^@charset\b", stripped, re.IGNORECASE):
                if not charset_lines:
                    charset_lines.append(stripped)
                continue
            if (
                line.startswith("/* NoxForge Dynamic Accent")
                or line.startswith("/* END NoxForge Dynamic Accent")
                or "@define-color accent_" in line
                or "@define-color theme_selected_bg_color" in line
                or "@define-color theme_selected_fg_color" in line
                or "@define-color theme_view_active" in line
                or "@define-color success_color" in line
                or "@define-color success_bg_color" in line
                or "@define-color success_fg_color" in line
                or re.match(r"^@import\b.*noxforge", stripped, re.IGNORECASE)
            ):
                continue
            lines.append(line)

        base_css_path = find_gtk_theme_css(gtk_theme, gtk_dir)
        import_block: list[str] = []
        color_block: list[str] = []
        if base_css_path or effective_hex:
            # CSS specification requires @charset first, then @import before any style rules.
            if base_css_path:
                import_block.append("/* NoxForge Dynamic Accent & Libadwaita Chain */")
                import_block.append(f'@import url("file://{base_css_path.as_posix()}");')
            if effective_hex:
                pal = resolve_accent_palette(effective_hex, is_obsidian=is_obsidian)
                if not import_block:
                    color_block.append("/* NoxForge Dynamic Accent & Libadwaita Chain */")
                color_block.extend(
                    [
                        f"@define-color accent_color {pal['accent']};",
                        f"@define-color accent_bg_color {pal['accent']};",
                        f"@define-color accent_fg_color {pal['accentInk']};",
                        f"@define-color accent_pressed_color {pal['accentPressed']};",
                        f"@define-color theme_selected_bg_color {pal['accent']};",
                        f"@define-color theme_selected_fg_color {pal['accentInk']};",
                        f"@define-color theme_view_active {pal['surfaceSelected']};",
                        f"@define-color success_color {pal['accent']};",
                        f"@define-color success_bg_color {pal['accent']};",
                        f"@define-color success_fg_color {pal['accentInk']};",
                    ]
                )
            color_block.append("/* END NoxForge Dynamic Accent */")

        cleaned = "\n".join(lines).strip()
        sections: list[str] = []
        if charset_lines:
            sections.append("\n".join(charset_lines))
        if import_block:
            if not cleaned and color_block:
                sections.append("\n".join(import_block + color_block))
                color_block = []
            else:
                sections.append("\n".join(import_block))
        if cleaned:
            sections.append(cleaned)
        if color_block:
            sections.append("\n".join(color_block))
        new_text = ("\n\n".join(sections) + "\n") if sections else ""

        if not dry_run:
            css_file.parent.mkdir(parents=True, exist_ok=True)
            css_file.write_text(new_text, encoding="utf-8")
        modified.append(str(css_file))
    return modified


def sync_gtk_accent(hex_color: str, dry_run: bool = False) -> list[str]:
    """Backwards-compatible entry point delegating to sync_gtk_config."""
    return sync_gtk_config(profile=None, accent_hex=hex_color, dry_run=dry_run)


def sync_konsole_profile(profile: str, dry_run: bool = False) -> str:
    """Synchronize Konsole default profile and colorscheme with active NoxForge surface."""
    is_obsidian = profile.strip().lower() == "obsidian"
    scheme_name = "NoxForgeObsidian" if is_obsidian else "NoxForgeDark"
    prof_filename = "NoxForgeObsidian.profile" if is_obsidian else "NoxForge.profile"
    prof_display = "NoxForge Obsidian" if is_obsidian else "NoxForge"

    if not dry_run:
        konsole_dir = get_xdg_data_home() / "konsole"
        konsole_dir.mkdir(parents=True, exist_ok=True)
        prof_path = konsole_dir / prof_filename
        prof_content = (
            "[Appearance]\n"
            f"ColorScheme={scheme_name}\n\n"
            "[General]\n"
            f"Name={prof_display}\n"
            "Parent=FALLBACK/\n"
        )
        prof_path.write_text(prof_content, encoding="utf-8")
        write_kconfig("konsolerc", "Desktop Entry", "DefaultProfile", prof_filename)
    return prof_filename


def switch_profile(profile: str, dry_run: bool = False, no_reload: bool = False) -> dict[str, Any]:
    target = profile.lower().strip()
    if target not in ("graphite", "obsidian"):
        raise ValueError(f"Unknown profile: {profile}. Must be 'graphite' or 'obsidian'.")

    is_obsidian = target == "obsidian"
    theme_id = THEME_OBSIDIAN_ID if is_obsidian else THEME_GRAPHITE_ID
    color_scheme = "NoxForgeObsidian" if is_obsidian else "NoxForgeDark"
    union_style = "noxforge-obsidian" if is_obsidian else "noxforge"
    aurorae_theme = f"__aurorae__svg__{theme_id}"
    tabbox_layout = theme_id
    gtk_theme = "NoxForgeObsidian" if is_obsidian else "NoxForge"
    konsole_profile = sync_konsole_profile(target, dry_run=dry_run)
    _accent_rgb_cur = read_kconfig("kdeglobals", "General", "AccentColor", "").strip()
    _gtk_accent_cur = get_active_accent_hex() if _accent_rgb_cur else ""
    gtk_synced = sync_gtk_config(profile=target, accent_hex=_gtk_accent_cur, dry_run=dry_run)

    cur_deco_lib = read_kconfig("kwinrc", "org.kde.kdecoration2", "library").strip()
    using_kdec3 = cur_deco_lib == "io.github.loofiboss.noxforge"
    deco_theme = ("NoxForgeObsidian" if is_obsidian else "NoxForge") if using_kdec3 else aurorae_theme
    changes: dict[str, Any] = {
        "profile": target,
        "colorScheme": color_scheme,
        "plasmaStyle": theme_id,
        "unionStyle": union_style,
        "decorationEngine": "kdecoration3" if using_kdec3 else "aurorae",
        "decorationTheme": deco_theme,
        "auroraeTheme": aurorae_theme,
        "kwinTabBox": tabbox_layout,
        "splashTheme": theme_id,
        "gtkTheme": gtk_theme,
        "konsoleProfile": konsole_profile,
        "gtkSynced": gtk_synced,
    }

    if dry_run:
        return {"status": "dry-run", "changes": changes}

    # Apply KDE Settings
    # Apply colorscheme via plasma-apply-colorscheme BEFORE writing kdeglobals[General]ColorScheme
    # because plasma-apply-colorscheme skips updating [Colors:*] if ColorScheme already matches.
    applied_scheme_live = False
    if _is_live_user_session() and shutil.which("plasma-apply-colorscheme"):
        accent_rgb = read_kconfig("kdeglobals", "General", "AccentColor", "").strip()
        cmd = ["plasma-apply-colorscheme"]
        if accent_rgb:
            cmd.extend(["-a", get_active_accent_hex()])
        cmd.append(color_scheme)
        applied_scheme_live = run_cmd(cmd).returncode == 0
    if not applied_scheme_live:
        write_kconfig("kdeglobals", "General", "ColorScheme", color_scheme)
    write_kconfig("kdeglobals", "KDE", "unionStyle", union_style)
    write_kconfig("plasmarc", "Theme", "name", theme_id)
    if using_kdec3:
        write_kconfig("kwinrc", "org.kde.kdecoration2", "theme", deco_theme)
        write_kconfig("noxforgerc", "Decoration", "Variant", target)
    else:
        write_kconfig("kwinrc", "org.kde.kdecoration2", "theme", aurorae_theme)
    write_kconfig("kwinrc", "TabBox", "LayoutName", tabbox_layout)
    write_kconfig("ksplashrc", "KSplash", "Theme", theme_id)

    # Apply GTK 3 & 4 user settings
    for gtk_dir in ("gtk-3.0", "gtk-4.0"):
        try:
            write_kconfig(f"{gtk_dir}/settings.ini", "Settings", "gtk-theme-name", gtk_theme)
        except Exception:
            pass

    # Plasma live CLI appliers (gentle and safe)
    if _is_live_user_session():
        if shutil.which("plasma-apply-desktoptheme"):
            run_cmd(["plasma-apply-desktoptheme", theme_id])

    # Auto-sync any tracked ecosystem apps
    eco_synced = sync_tracked_ecosystem(profile=target, accent_hex=None, dry_run=False)
    if eco_synced:
        changes["ecosystemSynced"] = eco_synced

    if manage_kwin_csd("status", profile=target).get("enabled"):
        manage_kwin_csd("enable", profile=target, dry_run=False)

    reload_res = reload_running_apps(profile=target, dry_run=False, no_reload=no_reload)
    changes["liveReload"] = reload_res
    return {"status": "applied", "changes": changes}


def sync_desktop(profile: str | None = None, dry_run: bool = False, no_reload: bool = False) -> dict[str, Any]:
    """Perform complete synchronization of all NoxForge desktop layers."""
    target = (profile or "").lower().strip()
    if not target:
        status = get_current_status()
        target = status.get("profile", "graphite")
    if target not in ("graphite", "obsidian"):
        target = "graphite"

    is_obsidian = target == "obsidian"
    theme_id = THEME_OBSIDIAN_ID if is_obsidian else THEME_GRAPHITE_ID
    color_scheme = "NoxForgeObsidian" if is_obsidian else "NoxForgeDark"
    union_style = "noxforge-obsidian" if is_obsidian else "noxforge"
    aurorae_theme = f"__aurorae__svg__{theme_id}"
    tabbox_layout = theme_id
    gtk_theme = "NoxForgeObsidian" if is_obsidian else "NoxForge"
    konsole_profile = sync_konsole_profile(target, dry_run=dry_run)
    _accent_rgb_cur = read_kconfig("kdeglobals", "General", "AccentColor", "").strip()
    _gtk_accent_cur = get_active_accent_hex() if _accent_rgb_cur else ""
    gtk_synced = sync_gtk_config(profile=target, accent_hex=_gtk_accent_cur, dry_run=dry_run)

    prefs = _load_preferences()
    widget_style = "Union" if bool(prefs.get("unionFullMode", False)) else "NoxForge"

    cur_deco_lib = read_kconfig("kwinrc", "org.kde.kdecoration2", "library").strip()
    kdec3_available = find_kdecoration3_plugin() is not None
    use_kdec3 = cur_deco_lib == "io.github.loofiboss.noxforge" and kdec3_available
    target_deco_lib = "io.github.loofiboss.noxforge" if use_kdec3 else "org.kde.kwin.aurorae"
    target_deco_theme = ("NoxForgeObsidian" if is_obsidian else "NoxForge") if use_kdec3 else aurorae_theme

    changes: dict[str, Any] = {
        "profile": target,
        "colorScheme": color_scheme,
        "plasmaStyle": theme_id,
        "widgetStyle": widget_style,
        "unionStyle": union_style,
        "decorationEngine": "kdecoration3" if use_kdec3 else "aurorae",
        "decorationTheme": target_deco_theme,
        "auroraeTheme": aurorae_theme,
        "kwinTabBox": tabbox_layout,
        "cursorTheme": "NoxForge-Cursors",
        "iconTheme": "NoxForge",
        "soundTheme": "NoxForge",
        "splashTheme": theme_id,
        "gtkTheme": gtk_theme,
        "konsoleProfile": konsole_profile,
        "gtkSynced": gtk_synced,
    }

    if dry_run:
        return {"status": "dry-run", "changes": changes}

    # KDE Configuration files
    applied_scheme_live = False
    if _is_live_user_session() and shutil.which("plasma-apply-colorscheme"):
        accent_rgb = read_kconfig("kdeglobals", "General", "AccentColor", "").strip()
        cmd = ["plasma-apply-colorscheme"]
        if accent_rgb:
            cmd.extend(["-a", get_active_accent_hex()])
        cmd.append(color_scheme)
        applied_scheme_live = run_cmd(cmd).returncode == 0
    if not applied_scheme_live:
        write_kconfig("kdeglobals", "General", "ColorScheme", color_scheme)
    write_kconfig("kdeglobals", "KDE", "widgetStyle", widget_style)
    write_kconfig("kdeglobals", "KDE", "unionStyle", union_style)
    write_kconfig("kdeglobals", "Icons", "Theme", "NoxForge")
    write_kconfig("kdeglobals", "Sounds", "Theme", "NoxForge")
    write_kconfig("kcminputrc", "Mouse", "cursorTheme", "NoxForge-Cursors")
    write_kconfig("kdeglobals", "Mouse", "cursorTheme", "NoxForge-Cursors")
    write_kconfig("plasmarc", "Theme", "name", theme_id)
    write_kconfig("kwinrc", "org.kde.kdecoration2", "library", target_deco_lib)
    write_kconfig("kwinrc", "org.kde.kdecoration2", "theme", target_deco_theme)
    if use_kdec3:
        write_kconfig("noxforgerc", "Decoration", "Variant", target)
    write_kconfig("kwinrc", "TabBox", "LayoutName", tabbox_layout)
    write_kconfig("ksplashrc", "KSplash", "Theme", theme_id)

    # GTK 3 & 4 settings
    for gtk_dir in ("gtk-3.0", "gtk-4.0"):
        try:
            write_kconfig(f"{gtk_dir}/settings.ini", "Settings", "gtk-theme-name", gtk_theme)
            write_kconfig(f"{gtk_dir}/settings.ini", "Settings", "gtk-icon-theme-name", "NoxForge")
        except Exception:
            pass

    # Plasma live CLI appliers (gentle and safe)
    if _is_live_user_session():
        if shutil.which("plasma-apply-desktoptheme"):
            run_cmd(["plasma-apply-desktoptheme", theme_id])
        if shutil.which("plasma-apply-cursortheme"):
            run_cmd(["plasma-apply-cursortheme", "NoxForge-Cursors"])

    eco_synced = sync_tracked_ecosystem(profile=target, accent_hex=None, dry_run=False)
    if eco_synced:
        changes["ecosystemSynced"] = eco_synced

    if manage_kwin_csd("status", profile=target).get("enabled"):
        manage_kwin_csd("enable", profile=target, dry_run=False)

    reload_res = reload_running_apps(profile=target, dry_run=False, no_reload=no_reload)
    changes["liveReload"] = reload_res
    return {"status": "applied", "changes": changes}


def find_wallpaper_image(wallpaper_name: str) -> Path | None:
    """Locate the wallpaper image file in repo, system, or user directory."""
    candidates = [
        ROOT / f"wallpapers/{wallpaper_name}/contents/images/2560x1440.png",
        ROOT / f"wallpapers/{wallpaper_name}/contents/images/1920x1080.png",
        Path(f"/usr/share/wallpapers/{wallpaper_name}/contents/images/2560x1440.png"),
        Path(f"/usr/share/wallpapers/{wallpaper_name}/contents/images/1920x1080.png"),
        Path.home() / f".local/share/wallpapers/{wallpaper_name}/contents/images/2560x1440.png",
        Path.home() / f".local/share/wallpapers/{wallpaper_name}/contents/images/1920x1080.png",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def apply_setup(
    profile: str | None = None,
    apply_layout: bool = False,
    dry_run: bool = False,
    no_reload: bool = False,
) -> dict[str, Any]:
    """Apply complete NoxForge setup: Global Theme, styles, icons, Aurorae, wallpaper, and optional desktop layout."""
    target = (profile or "").lower().strip()
    if not target:
        status = get_current_status()
        target = status.get("profile", "graphite")
    if target not in ("graphite", "obsidian"):
        target = "graphite"

    is_obsidian = target == "obsidian"
    theme_id = THEME_OBSIDIAN_ID if is_obsidian else THEME_GRAPHITE_ID
    wallpaper_name = "NoxForge-Obsidian" if is_obsidian else "NoxForge"

    sync_res = sync_desktop(profile=target, dry_run=dry_run, no_reload=True)
    changes = dict(sync_res.get("changes", {}))
    changes["wallpaper"] = wallpaper_name
    changes["globalTheme"] = theme_id
    if apply_layout:
        changes["desktopLayout"] = "floating-panel"

    if dry_run:
        return {"status": "dry-run", "changes": changes}

    if _is_live_user_session():
        if shutil.which("plasma-apply-lookandfeel"):
            cmd = ["plasma-apply-lookandfeel", "-a", theme_id]
            if apply_layout:
                cmd.append("--resetLayout")
            run_cmd(cmd)
            if bool(_load_preferences().get("unionFullMode", False)):
                write_kconfig("kdeglobals", "KDE", "widgetStyle", "Union")

        wp_path = find_wallpaper_image(wallpaper_name)
        if wp_path and shutil.which("plasma-apply-wallpaperimage"):
            run_cmd(["plasma-apply-wallpaperimage", str(wp_path)])

    reload_running_apps(profile=target, dry_run=False, no_reload=no_reload)
    return {"status": "applied", "changes": changes}


def set_accent(
    accent: str,
    custom_hex: str | None = None,
    dry_run: bool = False,
    *,
    from_wallpaper: str | None = None,
    sync_wallpaper: bool = False,
    no_reload: bool = False,
) -> dict[str, Any]:
    target = (accent or "").strip()
    hex_color = ""
    contrast_info: dict[str, float] = {}
    extracted_from: str | None = None

    if from_wallpaper is not None:
        if from_wallpaper in ("", "__ACTIVE__"):
            st = get_current_status()
            wp_name = "NoxForge-Obsidian" if st.get("profile") == "obsidian" else "NoxForge"
            wp_path = find_wallpaper_image(wp_name)
            if wp_path is None:
                raise FileNotFoundError("Could not locate an active wallpaper image to extract accent from.")
        else:
            wp_path = Path(from_wallpaper).expanduser()
        hex_color = noxforge_core.extract_wallpaper_accent(wp_path).upper()
        c_g, c_o = validate_custom_accent_contrast(hex_color)
        target = "custom"
        extracted_from = str(wp_path)
        contrast_info = {"contrastGraphite": round(c_g, 2), "contrastObsidian": round(c_o, 2)}
    elif target.lower() == "custom":
        if not custom_hex:
            raise ValueError("Missing custom hex color. Usage: noxforge-ctl accent custom '#RRGGBB'")
        c_g, c_o = validate_custom_accent_contrast(custom_hex)
        target = "custom"
        hex_color = custom_hex.upper()
        contrast_info = {"contrastGraphite": round(c_g, 2), "contrastObsidian": round(c_o, 2)}
    elif target.startswith("#"):
        c_g, c_o = validate_custom_accent_contrast(target)
        hex_color = target.upper()
        target = "custom"
        contrast_info = {"contrastGraphite": round(c_g, 2), "contrastObsidian": round(c_o, 2)}
    elif target.lower() in ACCENT_COLORS:
        target = target.lower()
        hex_color = ACCENT_COLORS[target]
    elif target.lower() == "system":
        target = "system"
        hex_color = ""
    else:
        valid_names = ", ".join(ACCENT_COLORS.keys())
        raise ValueError(f"Unknown accent: {accent}. Must be one of: {valid_names}, system, custom, or '#RRGGBB'.")

    if dry_run:
        res: dict[str, Any] = {"status": "dry-run", "accent": target, "hex": hex_color}
        if extracted_from:
            res["extractedFrom"] = extracted_from
        if contrast_info:
            res.update(contrast_info)
        res["gtkSynced"] = sync_gtk_accent(hex_color, dry_run=True)
        res["auroraeSynced"] = sync_aurorae_accent(hex_color or ACCENT_COLORS["lime"], dry_run=True)
        if sync_wallpaper:
            res["wallpaperSynced"] = "dry-run"
        return res

    if target == "system":
        delete_kconfig("kdeglobals", "General", "AccentColor")
        delete_kconfig("kdeglobals", "General", "accentColorFromWallpaper")
    else:
        r = int(hex_color[1:3], 16)
        g = int(hex_color[3:5], 16)
        b = int(hex_color[5:7], 16)
        rgb_str = f"{r},{g},{b}"
        write_kconfig("kdeglobals", "General", "AccentColor", rgb_str)
        write_kconfig("kdeglobals", "General", "accentColorFromWallpaper", "false")

    gtk_synced = sync_gtk_accent(hex_color, dry_run=False)
    status_now = get_current_status()
    active_profile = status_now.get("profile") if status_now.get("profile") in ("graphite", "obsidian") else "graphite"
    aurorae_synced = sync_aurorae_accent(hex_color or ACCENT_COLORS["lime"], profile=None, dry_run=False)

    wallpaper_synced: str | None = None
    if sync_wallpaper:
        wp_out = noxforge_core.render_accent_wallpaper(active_profile, hex_color or ACCENT_COLORS["lime"])
        if wp_out is not None:
            wallpaper_synced = str(wp_out)
            if _is_live_user_session() and shutil.which("plasma-apply-wallpaperimage"):
                run_cmd(["plasma-apply-wallpaperimage", str(wp_out)])

    active_scheme = read_kconfig("kdeglobals", "General", "ColorScheme", "NoxForgeDark")
    if _is_live_user_session() and shutil.which("plasma-apply-colorscheme"):
        scheme_cmd = ["plasma-apply-colorscheme"]
        if hex_color:
            scheme_cmd.extend(["-a", hex_color])
        scheme_cmd.append(active_scheme)
        run_cmd(scheme_cmd)

    eco_synced = sync_tracked_ecosystem(profile=None, accent_hex=hex_color or ACCENT_COLORS["lime"], dry_run=False)

    reload_res = reload_running_apps(
        profile=active_profile,
        accent_hex=hex_color or ACCENT_COLORS["lime"],
        dry_run=False,
        no_reload=no_reload,
    )
    res = {
        "status": "applied",
        "accent": target,
        "hex": hex_color,
        "gtkSynced": gtk_synced,
        "auroraeSynced": aurorae_synced,
        "liveReload": reload_res,
    }
    if extracted_from:
        res["extractedFrom"] = extracted_from
    if wallpaper_synced:
        res["wallpaperSynced"] = wallpaper_synced
    if eco_synced:
        res["ecosystemSynced"] = eco_synced
    if contrast_info:
        res.update(contrast_info)
    return res


def get_current_status() -> dict[str, Any]:
    scheme = read_kconfig("kdeglobals", "General", "ColorScheme", "unknown")
    plasma_style = read_kconfig("plasmarc", "Theme", "name", "unknown")
    aurorae = read_kconfig("kwinrc", "org.kde.kdecoration2", "theme", "unknown")
    tabbox = read_kconfig("kwinrc", "TabBox", "LayoutName", "unknown")
    accent_rgb = read_kconfig("kdeglobals", "General", "AccentColor", "")
    union_style = read_kconfig("kdeglobals", "KDE", "unionStyle", "")
    widget_style = read_kconfig("kdeglobals", "KDE", "widgetStyle", "")

    is_obsidian = "obsidian" in scheme.lower() or "obsidian" in plasma_style.lower()
    profile = "obsidian" if is_obsidian else ("graphite" if "noxforge" in scheme.lower() else "custom")

    accent_name = "custom"
    accent_hex = ACCENT_COLORS["lime"]
    if accent_rgb:
        parts = [p.strip() for p in accent_rgb.split(",")]
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            r, g, b = (max(0, min(255, int(p))) for p in parts)
            accent_hex = f"#{r:02X}{g:02X}{b:02X}"
        for name, hex_code in ACCENT_COLORS.items():
            r = int(hex_code[1:3], 16)
            g = int(hex_code[3:5], 16)
            b = int(hex_code[5:7], 16)
            if accent_rgb.strip() == f"{r},{g},{b}":
                accent_name = name
                accent_hex = hex_code
                break
    elif not accent_rgb:
        accent_name = "system"

    return {
        "version": VERSION,
        "profile": profile,
        "colorScheme": scheme,
        "plasmaStyle": plasma_style,
        "unionStyle": union_style or ("noxforge-obsidian" if is_obsidian else "noxforge"),
        "widgetStyle": widget_style or "NoxForge",
        "aurorae": aurorae,
        "kwinTabBox": tabbox,
        "accent": accent_name,
        "accentRgb": accent_rgb,
        "accentHex": accent_hex,
    }


def _find_union_style_dir(style_id: str) -> Path | None:
    data_home = get_xdg_data_home()
    for base in (
        data_home / "union/styles",
        Path("/usr/share/union/styles"),
        ROOT / "union/styles",
    ):
        cand = base / style_id
        if (cand / "metadata.json").is_file() and (cand / "contents/css/style.css").is_file():
            return cand
    return None


def manage_union(
    action: str = "status",
    profile: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Configure or inspect KDE Plasma 6.8 Union Style Engine (plasma-union) orchestration."""
    act = (action or "status").strip().lower()
    if act not in ("status", "enable", "disable"):
        raise ValueError(f"Unknown union action: {action!r}. Expected 'status', 'enable', or 'disable'.")

    status = get_current_status()
    target_profile = (profile or status.get("profile") or "graphite").strip().lower()
    if target_profile not in ("graphite", "obsidian"):
        target_profile = "graphite"
    is_obsidian = target_profile == "obsidian"
    target_union_style = "noxforge-obsidian" if is_obsidian else "noxforge"

    current_widget = read_kconfig("kdeglobals", "KDE", "widgetStyle", "NoxForge").strip() or "NoxForge"
    current_union = read_kconfig("kdeglobals", "KDE", "unionStyle", "").strip()

    engine_available = bool(
        shutil.which("union-styletool")
        or Path("/usr/lib64/qt6/plugins/union/input/union-input-css.so").is_file()
        or Path("/usr/lib/qt6/plugins/union/input/union-input-css.so").is_file()
    )
    graphite_dir = _find_union_style_dir("noxforge")
    obsidian_dir = _find_union_style_dir("noxforge-obsidian")
    styles_installed = graphite_dir is not None and obsidian_dir is not None

    if act == "status":
        return {
            "status": "ok",
            "enabled": current_widget.lower() == "union",
            "mode": "union-full" if current_widget.lower() == "union" else "hybrid",
            "profile": target_profile,
            "widgetStyle": current_widget,
            "unionStyle": current_union or target_union_style,
            "targetUnionStyle": target_union_style,
            "engineAvailable": engine_available,
            "stylesInstalled": styles_installed,
            "stylePaths": {
                "noxforge": str(graphite_dir) if graphite_dir else None,
                "noxforge-obsidian": str(obsidian_dir) if obsidian_dir else None,
            },
        }

    prefs = _load_preferences()
    if act == "enable":
        if not dry_run:
            if current_widget.lower() != "union":
                prefs["previousWidgetStyle"] = current_widget
            prefs["unionFullMode"] = True
            _save_preferences(prefs)
            write_kconfig("kdeglobals", "KDE", "unionStyle", target_union_style)
            write_kconfig("kdeglobals", "KDE", "widgetStyle", "Union")
            notify_plasma_kwin()
        return {
            "status": "enabled" if not dry_run else "dry-run",
            "enabled": True,
            "mode": "union-full",
            "profile": target_profile,
            "widgetStyle": "Union",
            "unionStyle": target_union_style,
            "engineAvailable": engine_available,
            "stylesInstalled": styles_installed,
        }

    restored_widget = str(prefs.get("previousWidgetStyle") or "NoxForge")
    if restored_widget.lower() == "union":
        restored_widget = "NoxForge"
    if not dry_run:
        prefs["unionFullMode"] = False
        _save_preferences(prefs)
        write_kconfig("kdeglobals", "KDE", "widgetStyle", restored_widget)
        write_kconfig("kdeglobals", "KDE", "unionStyle", target_union_style)
        notify_plasma_kwin()
    return {
        "status": "disabled" if not dry_run else "dry-run",
        "enabled": False,
        "mode": "hybrid",
        "profile": target_profile,
        "widgetStyle": restored_widget,
        "unionStyle": target_union_style,
        "engineAvailable": engine_available,
        "stylesInstalled": styles_installed,
    }


def manage_kwin_csd(
    action: str = "status",
    profile: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Configure or inspect reversible KWin 6.8 CSD window rule synchronization."""
    act = (action or "status").strip().lower()
    if act not in ("status", "enable", "disable"):
        raise ValueError(f"Unknown kwin-csd action: {action!r}. Expected 'status', 'enable', or 'disable'.")

    rules_file = get_kde_config_dir() / "kwinrulesrc"
    bak_file = Path(str(rules_file) + BACKUP_SUFFIX)
    rule_group = "noxforge-csd-harmonizer"

    status = get_current_status()
    target_profile = (profile or status.get("profile") or "graphite").strip().lower()
    if target_profile not in ("graphite", "obsidian"):
        target_profile = "graphite"
    deco_color = "NoxForgeObsidian" if target_profile == "obsidian" else "NoxForgeDark"

    parser = noxforge_core.configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str  # type: ignore[assignment]
    if rules_file.is_file():
        try:
            parser.read(rules_file, encoding="utf-8")
        except Exception:
            pass

    if act == "status":
        is_enabled = parser.has_section(rule_group)
        active_deco = parser.get(rule_group, "decocolor", fallback=deco_color) if is_enabled else None
        return {
            "status": "ok",
            "enabled": is_enabled,
            "profile": target_profile,
            "decoColor": active_deco or deco_color,
            "path": str(rules_file),
            "hasBackup": bak_file.is_file(),
        }

    if act == "enable":
        if not dry_run:
            rules_file.parent.mkdir(parents=True, exist_ok=True)
            if rules_file.is_file() and not bak_file.is_file() and not parser.has_section(rule_group):
                shutil.copy2(rules_file, bak_file)
            if not parser.has_section("General"):
                parser.add_section("General")
            existing_rules_raw = parser.get("General", "rules", fallback="")
            rule_list = [r.strip() for r in existing_rules_raw.split(",") if r.strip()]
            if rule_group not in rule_list:
                rule_list.append(rule_group)
            parser.set("General", "rules", ",".join(rule_list))
            parser.set("General", "count", str(len(rule_list)))

            if not parser.has_section(rule_group):
                parser.add_section(rule_group)
            parser.set(rule_group, "Description", "NoxForge KWin 6.8 CSD Harmonizer")
            parser.set(rule_group, "decocolor", deco_color)
            parser.set(rule_group, "decocolorrule", "2")
            parser.set(rule_group, "wmclass", ".*")
            parser.set(rule_group, "wmclasscomplete", "false")
            parser.set(rule_group, "wmclassmatch", "3")
            parser.set(rule_group, "types", "1")
            with rules_file.open("w", encoding="utf-8") as handle:
                parser.write(handle, space_around_delimiters=False)
            notify_plasma_kwin()
        return {
            "status": "enabled" if not dry_run else "dry-run",
            "enabled": True,
            "profile": target_profile,
            "decoColor": deco_color,
            "path": str(rules_file),
            "hasBackup": bak_file.is_file(),
        }

    if not dry_run:
        if bak_file.is_file():
            shutil.copy2(bak_file, rules_file)
            bak_file.unlink()
        elif rules_file.is_file():
            if parser.has_section(rule_group):
                parser.remove_section(rule_group)
            if parser.has_section("General"):
                existing_rules_raw = parser.get("General", "rules", fallback="")
                rule_list = [r.strip() for r in existing_rules_raw.split(",") if r.strip() and r.strip() != rule_group]
                if rule_list:
                    parser.set("General", "rules", ",".join(rule_list))
                    parser.set("General", "count", str(len(rule_list)))
                else:
                    parser.set("General", "rules", "")
                    parser.set("General", "count", "0")
            with rules_file.open("w", encoding="utf-8") as handle:
                parser.write(handle, space_around_delimiters=False)
        notify_plasma_kwin()
    return {
        "status": "disabled" if not dry_run else "dry-run",
        "enabled": False,
        "profile": target_profile,
        "decoColor": deco_color,
        "path": str(rules_file),
        "hasBackup": False,
    }


def manage_flatpak(action: str = "status", dry_run: bool = False) -> dict[str, Any]:
    """Configure or inspect user Flatpak overrides for GTK 3/4, Libadwaita, icons, and cursors."""
    override_file = get_xdg_data_home() / "flatpak/overrides/global"
    required_tokens = (
        "xdg-data/themes:ro",
        "xdg-data/icons:ro",
        "xdg-data/cursors:ro",
        "xdg-config/gtk-3.0:ro",
        "xdg-config/gtk-4.0:ro",
    )

    if action == "status":
        if not override_file.is_file():
            return {"status": "absent", "enabled": False, "hasIcons": False, "hasCursors": False, "path": str(override_file)}
        try:
            text = override_file.read_text(encoding="utf-8", errors="ignore")
            has_themes = "xdg-data/themes" in text
            has_gtk = "xdg-config/gtk-3.0" in text and "xdg-config/gtk-4.0" in text
            has_icons = "xdg-data/icons" in text
            has_cursors = "xdg-data/cursors" in text
            return {
                "status": "configured" if (has_themes and has_gtk) else ("partial" if has_themes else "not-configured"),
                "enabled": bool(has_themes and has_gtk),
                "hasIcons": has_icons,
                "hasCursors": has_cursors,
                "path": str(override_file),
            }
        except OSError:
            return {"status": "unreadable", "enabled": False, "hasIcons": False, "hasCursors": False, "path": str(override_file)}

    if action == "enable":
        if not dry_run:
            override_file.parent.mkdir(parents=True, exist_ok=True)
            parser = noxforge_core.configparser.ConfigParser(interpolation=None, strict=False)
            parser.optionxform = str  # type: ignore[assignment]
            if override_file.is_file():
                try:
                    parser.read(override_file, encoding="utf-8")
                except Exception:
                    pass
            if not parser.has_section("Context"):
                parser.add_section("Context")
            existing_fs = parser.get("Context", "filesystems", fallback="")
            items = [item.strip() for item in existing_fs.split(";") if item.strip()]
            for req in required_tokens:
                base_req = req.split(":")[0]
                if not any(it.startswith(base_req) for it in items):
                    items.append(req)
            parser.set("Context", "filesystems", ";".join(items) + ";")
            with override_file.open("w", encoding="utf-8") as handle:
                parser.write(handle, space_around_delimiters=False)
        return {
            "status": "enabled" if not dry_run else "dry-run",
            "enabled": True,
            "path": str(override_file),
            "filesystems": list(required_tokens),
        }

    if action == "disable":
        if not dry_run and override_file.is_file():
            parser = noxforge_core.configparser.ConfigParser(interpolation=None, strict=False)
            parser.optionxform = str  # type: ignore[assignment]
            try:
                parser.read(override_file, encoding="utf-8")
                if parser.has_section("Context") and parser.has_option("Context", "filesystems"):
                    existing_fs = parser.get("Context", "filesystems", fallback="")
                    prefixes = tuple(t.split(":")[0] for t in required_tokens)
                    items = [
                        item.strip()
                        for item in existing_fs.split(";")
                        if item.strip() and not item.strip().startswith(prefixes)
                    ]
                    if items:
                        parser.set("Context", "filesystems", ";".join(items) + ";")
                    else:
                        parser.remove_option("Context", "filesystems")
                    with override_file.open("w", encoding="utf-8") as handle:
                        parser.write(handle, space_around_delimiters=False)
            except Exception:
                pass
        return {"status": "disabled" if not dry_run else "dry-run", "enabled": False, "path": str(override_file)}

    raise ValueError(f"Unknown flatpak action: {action!r}")


def manage_schedule(
    action: str,
    day_time: str = "07:00",
    night_time: str = "20:00",
    now_hm: str | None = None,
    dry_run: bool = False,
    day_preset: str | None = None,
    night_preset: str | None = None,
) -> dict[str, Any]:
    systemd_user = get_kde_config_dir() / "systemd/user"
    service_path = systemd_user / "noxforge-daynight.service"
    timer_path = systemd_user / "noxforge-daynight.timer"
    can_use_systemctl = bool(
        not dry_run
        and shutil.which("systemctl")
        and systemd_user.resolve() == (Path.home() / ".config/systemd/user").resolve()
    )

    if action == "status":
        has_timer = timer_path.is_file()
        is_active = False
        sched_desc = "none"
        parsed_day = day_time
        parsed_night = night_time
        parsed_day_preset = day_preset
        parsed_night_preset = night_preset
        if has_timer:
            try:
                txt = timer_path.read_text(encoding="utf-8")
                time_re_check = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
                times: list[str] = []
                for raw_line in txt.splitlines():
                    stripped = raw_line.strip()
                    if not stripped.startswith("OnCalendar="):
                        continue
                    rhs = stripped.split("=", 1)[1].strip()
                    if not rhs:
                        continue
                    candidate = rhs.split()[-1][:5]
                    if time_re_check.match(candidate):
                        times.append(candidate)
                if len(times) >= 2:
                    parsed_day = times[0]
                    parsed_night = times[1]
                    sched_desc = f"{parsed_day} (Graphite) / {parsed_night} (Obsidian)"
                else:
                    sched_desc = "configured"
            except Exception:
                sched_desc = "configured"
        if service_path.is_file():
            try:
                svc_txt = service_path.read_text(encoding="utf-8")
                def _unescape_systemd_arg(raw_val: str) -> str:
                    return raw_val.replace("%%", "%").replace('\\"', '"').replace("\\\\", "\\")
                m_dp = re.search(r'--day-preset\s+(?:"((?:[^"\\]|\\.)*)"|\'([^\']+)\'|(\S+))', svc_txt)
                m_np = re.search(r'--night-preset\s+(?:"((?:[^"\\]|\\.)*)"|\'([^\']+)\'|(\S+))', svc_txt)
                if m_dp:
                    parsed_day_preset = _unescape_systemd_arg(next(g for g in m_dp.groups() if g is not None))
                if m_np:
                    parsed_night_preset = _unescape_systemd_arg(next(g for g in m_np.groups() if g is not None))
            except Exception:
                pass
        if has_timer and shutil.which("systemctl"):
            res = run_cmd(["systemctl", "--user", "is-active", "noxforge-daynight.timer"])
            is_active = res.stdout.strip() == "active"
        return {
            "scheduled": has_timer,
            "active": is_active,
            "schedule": sched_desc,
            "dayTime": parsed_day,
            "nightTime": parsed_night,
            "dayPreset": parsed_day_preset,
            "nightPreset": parsed_night_preset,
        }

    if action == "disable":
        if can_use_systemctl:
            run_cmd(["systemctl", "--user", "disable", "--now", "noxforge-daynight.timer"])
        if not dry_run:
            if timer_path.exists():
                timer_path.unlink()
            if service_path.exists():
                service_path.unlink()
        return {"status": "disabled" if not dry_run else "dry-run"}

    if action == "apply-now":
        info = manage_schedule("status", day_time=day_time, night_time=night_time)
        eff_day = info.get("dayTime") or day_time
        eff_night = info.get("nightTime") or night_time
        eff_day_preset = day_preset or info.get("dayPreset")
        eff_night_preset = night_preset or info.get("nightPreset")
        if not now_hm:
            import datetime

            now_hm = datetime.datetime.now().strftime("%H:%M")
        target_profile = noxforge_core.evaluate_schedule_profile(now_hm, eff_day, eff_night)
        chosen_preset = eff_day_preset if target_profile == "graphite" else eff_night_preset
        if chosen_preset and noxforge_core.get_preset(chosen_preset):
            preset_res = manage_presets("apply", name=chosen_preset, dry_run=dry_run)
            return {
                "status": "applied" if not dry_run else "dry-run",
                "now": now_hm,
                "dayTime": eff_day,
                "nightTime": eff_night,
                "profile": preset_res.get("preset", {}).get("profile", target_profile),
                "appliedPreset": chosen_preset,
                "changes": preset_res,
            }
        switch_res = switch_profile(target_profile, dry_run=dry_run)
        return {
            "status": "applied" if not dry_run else "dry-run",
            "now": now_hm,
            "dayTime": eff_day,
            "nightTime": eff_night,
            "profile": target_profile,
            "changes": switch_res.get("changes", {}),
        }

    if action == "enable":
        time_re = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
        if not time_re.match(day_time) or not time_re.match(night_time):
            raise ValueError(f"Invalid time format (expected HH:MM): day={day_time!r}, night={night_time!r}")
        if day_preset is None or night_preset is None:
            existing_sched = manage_schedule("status", day_time=day_time, night_time=night_time)
            if day_preset is None:
                day_preset = existing_sched.get("dayPreset")
            if night_preset is None:
                night_preset = existing_sched.get("nightPreset")
        if not dry_run:
            systemd_user.mkdir(parents=True, exist_ok=True)
            ctl_candidates = [
                ROOT / "tools/noxforge-ctl",
                get_xdg_data_home() / "noxforge/bin/noxforge-ctl",
                Path(shutil.which("noxforge-ctl") or "/usr/bin/noxforge-ctl"),
                Path.home() / ".local/bin/noxforge-ctl",
                Path("/usr/bin/noxforge-ctl"),
            ]
            ctl_bin = next((p.resolve() for p in ctl_candidates if p.is_file()), Path("/usr/bin/noxforge-ctl"))
            extra_flags = ""
            if day_preset:
                safe_dp = day_preset.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
                extra_flags += f' --day-preset "{safe_dp}"'
            if night_preset:
                safe_np = night_preset.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
                extra_flags += f' --night-preset "{safe_np}"'
            service_content = f"""[Unit]
Description=NoxForge Day/Night Profile Switcher
After=graphical-session.target

[Service]
Type=oneshot
ExecStart="{sys.executable}" "{ctl_bin}" schedule --apply-now --day-time {day_time} --night-time {night_time}{extra_flags}
"""
            service_path.write_text(service_content, encoding="utf-8")

            timer_content = f"""[Unit]
Description=NoxForge Day/Night Transition Timer

[Timer]
OnCalendar=*-*-* {day_time}:00
OnCalendar=*-*-* {night_time}:00
Persistent=true

[Install]
WantedBy=timers.target
"""
            timer_path.write_text(timer_content, encoding="utf-8")

            if can_use_systemctl:
                run_cmd(["systemctl", "--user", "daemon-reload"])
                run_cmd(["systemctl", "--user", "enable", "--now", "noxforge-daynight.timer"])
        return {
            "status": "enabled" if not dry_run else "dry-run",
            "schedule": f"{day_time} ({day_preset or 'Graphite'}) / {night_time} ({night_preset or 'Obsidian'})",
            "dayTime": day_time,
            "nightTime": night_time,
            "dayPreset": day_preset,
            "nightPreset": night_preset,
        }

    return {"status": "unknown"}


def manage_motion(action: str = "status", dry_run: bool = False) -> dict[str, Any]:
    """Inspect or configure KDE Plasma / NoxForge Reduced Motion policy."""
    act = action.strip().lower()
    if act == "status":
        factor_raw = read_kconfig("kdeglobals", "KDE", "AnimationDurationFactor", "").strip()
        try:
            factor_val = float(factor_raw) if factor_raw else 1.0
        except ValueError:
            factor_val = 1.0
        is_reduced = factor_val <= 0.0 or noxforge_core.parse_reduced_motion_env()
        return {
            "status": "ok",
            "mode": "reduced" if is_reduced else "standard",
            "reducedMotion": is_reduced,
            "animationDurationFactor": factor_val,
        }

    if act in ("reduced", "enable"):
        if not dry_run:
            write_kconfig("kdeglobals", "KDE", "AnimationDurationFactor", "0")
            notify_plasma_kwin()
        return {
            "status": "applied" if not dry_run else "dry-run",
            "mode": "reduced",
            "reducedMotion": True,
            "animationDurationFactor": 0.0,
        }

    if act in ("standard", "disable"):
        if not dry_run:
            write_kconfig("kdeglobals", "KDE", "AnimationDurationFactor", "1")
            notify_plasma_kwin()
        return {
            "status": "applied" if not dry_run else "dry-run",
            "mode": "standard",
            "reducedMotion": False,
            "animationDurationFactor": 1.0,
        }

    raise ValueError(f"Unknown motion action: {action!r}. Expected 'status', 'reduced', or 'standard'.")


def _get_preferences_path() -> Path:
    return get_kde_config_dir() / "noxforge/preferences.json"


def _load_preferences() -> dict[str, Any]:
    path = _get_preferences_path()
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_preferences(prefs: dict[str, Any]) -> None:
    path = _get_preferences_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(prefs, indent=2) + "\n", encoding="utf-8")


def manage_wallpaper(variant: str = "list", dry_run: bool = False) -> dict[str, Any]:
    """List or apply any of the 5 NoxForge wallpaper variants."""
    variants_map = noxforge_core.WALLPAPER_VARIANTS
    prefs = _load_preferences()
    active_key = prefs.get("wallpaperVariant")
    if not active_key:
        status = get_current_status()
        active_key = "obsidian" if status.get("profile") == "obsidian" else "standard"

    clean = (variant or "list").strip()
    if clean.lower() in ("list", "status"):
        available: dict[str, Any] = {}
        for k, meta in variants_map.items():
            img = find_wallpaper_image(meta["id"])
            available[k] = {
                "id": meta["id"],
                "label": meta["label"],
                "profile": meta["profile"],
                "available": img is not None,
                "path": str(img) if img else None,
            }
        return {
            "status": "ok",
            "activeVariant": active_key,
            "activeId": variants_map.get(active_key, variants_map["standard"])["id"],
            "variants": available,
        }

    matched_key = clean.lower() if clean.lower() in variants_map else next(
        (k for k, m in variants_map.items() if m["id"].lower() == clean.lower()),
        None,
    )
    if not matched_key:
        valid = ", ".join(variants_map.keys())
        raise ValueError(f"Unknown wallpaper variant {variant!r}. Choose from: {valid}")

    meta = variants_map[matched_key]
    wp_path = find_wallpaper_image(meta["id"])
    if not dry_run:
        prefs["wallpaperVariant"] = matched_key
        prefs["wallpaperId"] = meta["id"]
        _save_preferences(prefs)
        if wp_path and shutil.which("plasma-apply-wallpaperimage"):
            run_cmd(["plasma-apply-wallpaperimage", str(wp_path)])
    return {
        "status": "applied" if not dry_run else "dry-run",
        "variant": matched_key,
        "wallpaperId": meta["id"],
        "label": meta["label"],
        "path": str(wp_path) if wp_path else None,
    }


def manage_presets(
    action: str = "list",
    name: str | None = None,
    *,
    dry_run: bool = False,
    no_reload: bool = False,
) -> dict[str, Any]:
    """Manage named NoxForge presets (list, save, apply, delete)."""
    act = (action or "list").strip().lower()
    if act == "list":
        presets = noxforge_core.load_presets()
        return {"status": "ok", "count": len(presets), "presets": presets}

    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError(f"Preset name is required for action {act!r}.")

    if act == "save":
        status = get_current_status()
        motion = manage_motion("status")
        wp = manage_wallpaper("status")
        union_st = manage_union("status")
        profile = status.get("profile") if status.get("profile") in ("graphite", "obsidian") else "graphite"
        raw_acc = str(status.get("accent") or "").strip().lower()
        if raw_acc in ("system", "default"):
            accent_val = "system"
        elif raw_acc in ACCENT_COLORS:
            accent_val = raw_acc
        else:
            accent_val = status.get("accentHex", ACCENT_COLORS["lime"])
        prefs_data = _load_preferences()
        payload: dict[str, Any] = {
            "profile": profile,
            "accent": accent_val,
            "opacity": prefs_data.get("opacity", 94),
            "opacityPreset": prefs_data.get("opacityPreset", "default"),
            "wallpaper": wp.get("activeVariant", "obsidian" if profile == "obsidian" else "standard"),
            "reduced_motion": bool(motion.get("reducedMotion", False)),
            "union_mode": bool(union_st.get("enabled", False)),
        }
        if dry_run:
            return {"status": "dry-run", "action": "save", "name": clean_name, "preset": payload}
        saved = noxforge_core.save_preset(clean_name, payload)
        return {"status": "saved", "name": clean_name, "preset": saved}

    if act == "apply":
        preset = noxforge_core.get_preset(clean_name)
        if not preset:
            raise KeyError(f"Unknown preset: {clean_name!r}")
        profile = str(preset.get("profile", "graphite")).lower()
        if profile not in ("graphite", "obsidian"):
            profile = "graphite"
        accent_raw = str(preset.get("accent", "lime")).strip()
        if accent_raw.lower() in ACCENT_COLORS or accent_raw.lower() == "system":
            set_accent(accent_raw.lower(), dry_run=dry_run, no_reload=True)
        elif accent_raw.startswith("#"):
            set_accent("custom", custom_hex=accent_raw, dry_run=dry_run, no_reload=True)
        else:
            set_accent("lime", dry_run=dry_run, no_reload=True)

        switch_profile(profile, dry_run=dry_run, no_reload=True)
        manage_motion("reduced" if preset.get("reduced_motion") else "standard", dry_run=dry_run)
        manage_union("enable" if preset.get("union_mode") else "disable", profile=profile, dry_run=dry_run)
        wp_var = str(preset.get("wallpaper", "obsidian" if profile == "obsidian" else "standard"))
        if wp_var in noxforge_core.WALLPAPER_VARIANTS:
            manage_wallpaper(wp_var, dry_run=dry_run)
        if not dry_run:
            op_preset = str(preset.get("opacityPreset") or "").strip().lower()
            op_level = preset.get("opacity")
            opacity_bin = next(
                (
                    p
                    for p in (
                        ROOT / "tools/noxforge-opacity",
                        get_xdg_data_home() / "noxforge/bin/noxforge-opacity",
                        Path(shutil.which("noxforge-opacity") or "/usr/bin/noxforge-opacity"),
                        Path("/usr/bin/noxforge-opacity"),
                    )
                    if p.is_file()
                ),
                None,
            )
            if opacity_bin:
                if op_preset in ("solid", "default", "original", "frost", "glass", "ultra"):
                    run_cmd([sys.executable, str(opacity_bin), "--preset", op_preset, "--no-reload"])
                elif isinstance(op_level, (int, float)) and 10 <= int(op_level) <= 100:
                    run_cmd([sys.executable, str(opacity_bin), "--level", str(int(op_level)), "--no-reload"])
        reload_res = reload_running_apps(profile=profile, dry_run=dry_run, no_reload=no_reload)
        return {
            "status": "applied" if not dry_run else "dry-run",
            "name": clean_name,
            "preset": preset,
            "liveReload": reload_res,
        }

    if act == "delete":
        if dry_run:
            exists = noxforge_core.get_preset(clean_name) is not None
            return {"status": "dry-run", "action": "delete", "name": clean_name, "exists": exists}
        removed = noxforge_core.delete_preset(clean_name)
        return {"status": "deleted" if removed else "not-found", "name": clean_name, "deleted": removed}

    raise ValueError(f"Unknown preset action: {action!r}. Expected list, save, apply, or delete.")


def export_preset(file_path: str | None = None) -> dict[str, Any]:
    """Export current NoxForge configuration state as a portable JSON preset."""
    status = get_current_status()
    motion = manage_motion("status")
    flatpak = manage_flatpak("status")
    sched = manage_schedule("status")
    wp = manage_wallpaper("status")
    payload: dict[str, Any] = {
        "schemaVersion": 1,
        "version": VERSION,
        "profile": status.get("profile") if status.get("profile") in ("graphite", "obsidian") else "graphite",
        "accent": status.get("accent", "lime"),
        "accentHex": status.get("accentHex", ACCENT_COLORS["lime"]),
        "reducedMotion": bool(motion.get("reducedMotion", False)),
        "wallpaperVariant": wp.get("activeVariant", "standard"),
        "flatpakEnabled": bool(flatpak.get("enabled", False)),
        "schedule": {
            "enabled": bool(sched.get("scheduled", False)),
            "dayTime": sched.get("dayTime", "07:00"),
            "nightTime": sched.get("nightTime", "20:00"),
        },
    }
    if file_path:
        out = Path(file_path).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def import_preset(file_path: str, dry_run: bool = False) -> dict[str, Any]:
    """Import and apply a NoxForge JSON preset file."""
    src = Path(file_path).expanduser()
    if not src.is_file():
        raise FileNotFoundError(f"Preset file not found: {file_path}")
    data = json.loads(src.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Invalid preset JSON structure: expected object.")

    profile = str(data.get("profile", "graphite")).lower()
    if profile not in ("graphite", "obsidian"):
        raise ValueError(f"Invalid profile in preset: {profile!r}")

    accent_hex = str(data.get("accentHex") or ACCENT_COLORS["lime"]).strip()
    accent_key = str(data.get("accent") or "lime").strip().lower()
    if accent_key in ACCENT_COLORS:
        set_accent(accent_key, dry_run=dry_run, no_reload=True)
    elif accent_key in ("system", "default"):
        set_accent("system", dry_run=dry_run, no_reload=True)
    else:
        set_accent("custom", custom_hex=accent_hex, dry_run=dry_run, no_reload=True)

    switch_profile(profile, dry_run=dry_run, no_reload=True)

    reduced = bool(data.get("reducedMotion", False))
    manage_motion("reduced" if reduced else "standard", dry_run=dry_run)

    wp_var = str(data.get("wallpaperVariant") or ("obsidian" if profile == "obsidian" else "standard"))
    if wp_var in noxforge_core.WALLPAPER_VARIANTS:
        manage_wallpaper(wp_var, dry_run=dry_run)

    if "flatpakEnabled" in data:
        manage_flatpak("enable" if data["flatpakEnabled"] else "disable", dry_run=dry_run)

    sched = data.get("schedule")
    if isinstance(sched, dict) and not dry_run:
        if sched.get("enabled"):
            manage_schedule(
                "enable",
                day_time=str(sched.get("dayTime", "07:00")),
                night_time=str(sched.get("nightTime", "20:00")),
            )
        elif sched.get("disableExisting"):
            manage_schedule("disable")

    reload_running_apps(profile=profile, dry_run=dry_run, no_reload=False)

    return {
        "status": "imported" if not dry_run else "dry-run",
        "source": str(src),
        "profile": profile,
        "accentHex": accent_hex,
        "reducedMotion": reduced,
        "wallpaperVariant": wp_var,
    }


def _find_icon_theme_dir() -> Path | None:
    for candidate in (
        ROOT / "icons/NoxForge",
        get_xdg_data_home() / "icons/NoxForge",
        Path("/usr/share/icons/NoxForge"),
    ):
        if (candidate / "index.theme").is_file():
            return candidate
    return None


def _find_plasma_icons_dir(theme_id: str) -> Path | None:
    for candidate in (
        ROOT / "plasma/desktoptheme" / theme_id / "icons",
        get_xdg_data_home() / "plasma/desktoptheme" / theme_id / "icons",
        Path("/usr/share/plasma/desktoptheme") / theme_id / "icons",
    ):
        if candidate.is_dir():
            return candidate
    return None


def manage_icons(action: str = "status", dry_run: bool = False) -> dict[str, Any]:
    """Inspect, verify, or refresh Kinetic Iconography & Plasma DesktopTheme icon sheets."""
    theme_dir = _find_icon_theme_dir()
    plasma_std = _find_plasma_icons_dir(THEME_GRAPHITE_ID)
    plasma_obs = _find_plasma_icons_dir(THEME_OBSIDIAN_ID)

    sheet_names = ("audio", "battery", "kdeconnect", "media", "network", "notification", "osd", "system")
    std_sheets = sum(1 for name in sheet_names if plasma_std and (plasma_std / f"{name}.svg").is_file())
    obs_sheets = sum(1 for name in sheet_names if plasma_obs and (plasma_obs / f"{name}.svg").is_file())

    if not theme_dir:
        return {
            "action": action,
            "status": "missing",
            "verified": False,
            "themeDir": None,
            "scalableCount": 0,
            "opticalCount": 0,
            "animationsPresent": False,
            "batteryLevels": 0,
            "wifiLevels": 0,
            "plasmaIconSheets": {"standard": std_sheets, "obsidian": obs_sheets},
            "activeAccent": get_active_accent_hex(),
            "dryRun": dry_run,
        }

    scalable_dir = theme_dir / "scalable"
    scalable_count = len(list(scalable_dir.glob("*/*.svg"))) if scalable_dir.is_dir() else 0
    optical_count = sum(
        len(list((theme_dir / f"{sz}x{sz}").glob("*/*.svg")))
        for sz in (16, 22)
        if (theme_dir / f"{sz}x{sz}").is_dir()
    )

    battery_expected = [f"status/battery-{pct:03d}.svg" for pct in range(0, 101, 10)]
    wifi_expected = [f"status/network-wireless-{pct}.svg" for pct in (0, 20, 40, 60, 80, 100)] + [
        "status/network-wireless-acquiring.svg",
        "status/network-wireless-locked.svg",
    ]
    extra_expected = [
        "status/audio-volume-high-warning.svg",
        "status/audio-volume-high-danger.svg",
        "status/display-brightness-high.svg",
        "applets/brightness-high.svg",
        "animations/process-working.svg",
    ]

    battery_present = sum(1 for rel in battery_expected if (scalable_dir / rel).is_file())
    wifi_present = sum(1 for rel in wifi_expected if (scalable_dir / rel).is_file())
    anim_ok = (
        (scalable_dir / "animations/process-working.svg").is_file()
        and (theme_dir / "16x16/animations/process-working.svg").is_file()
        and (theme_dir / "22x22/animations/process-working.svg").is_file()
    )
    missing_items = [
        rel
        for rel in (battery_expected + wifi_expected + extra_expected)
        if not (scalable_dir / rel).is_file()
    ]

    cache_refreshed = False
    active_accent = get_active_accent_hex()
    if action == "sync-accent" and not dry_run:
        set_accent(active_accent, dry_run=False)
        local_icons = get_xdg_data_home() / "icons/NoxForge"
        if local_icons.is_dir() and shutil.which("gtk-update-icon-cache"):
            subprocess.run(["gtk-update-icon-cache", "-f", "-t", str(local_icons)], capture_output=True)
            cache_refreshed = True

    verified = not missing_items and anim_ok and std_sheets == 8 and obs_sheets == 8
    return {
        "action": action,
        "status": "ok" if verified else "incomplete",
        "verified": verified,
        "themeDir": str(theme_dir),
        "scalableCount": scalable_count,
        "opticalCount": optical_count,
        "animationsPresent": anim_ok,
        "batteryLevels": battery_present,
        "wifiLevels": wifi_present,
        "plasmaIconSheets": {"standard": std_sheets, "obsidian": obs_sheets},
        "missing": missing_items,
        "activeAccent": active_accent,
        "cacheRefreshed": cache_refreshed,
        "dryRun": dry_run,
    }


def find_kdecoration3_plugin() -> Path | None:
    """Locate the native C++ KDecoration3 plugin binary if installed."""
    rel = "org.kde.kdecoration3/io.github.loofiboss.noxforge.so"
    candidates: list[Path] = []
    for p in os.environ.get("QT_PLUGIN_PATH", "").split(":"):
        if p:
            candidates.append(Path(p) / rel)
    candidates.extend(
        [
            Path.home() / ".local/lib64/qt6/plugins" / rel,
            Path.home() / ".local/lib/qt6/plugins" / rel,
            Path("/usr/local/lib64/qt6/plugins") / rel,
            Path("/usr/local/lib/qt6/plugins") / rel,
            Path("/usr/lib64/qt6/plugins") / rel,
            Path("/usr/lib/qt6/plugins") / rel,
        ]
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def manage_decoration(
    mode: str = "status",
    *,
    border_size: str | None = None,
    opacity: int | None = None,
    forge_notch: bool | None = None,
    accent_rail: bool | None = None,
    shadow_strength: int | None = None,
    profile: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Inspect or configure NoxForge native KDecoration3 vs Aurorae v2 window decorations."""
    plugin_path = find_kdecoration3_plugin()
    cfg_dir = get_kde_config_dir()
    noxrc = cfg_dir / "noxforgerc"

    cur_lib = read_kconfig("kwinrc", "org.kde.kdecoration2", "library")
    cur_theme = read_kconfig("kwinrc", "org.kde.kdecoration2", "theme")
    cur_profile = profile if profile in ("graphite", "obsidian") else get_current_status().get("profile", "graphite")
    if cur_profile not in ("graphite", "obsidian"):
        cur_profile = "graphite"

    cur_border = read_kconfig("noxforgerc", "Decoration", "BorderSize") or "tiny"
    cur_opacity = read_kconfig("noxforgerc", "Decoration", "TitlebarOpacity") or "100"
    cur_notch = read_kconfig("noxforgerc", "Decoration", "ForgeNotchEnabled") or "true"
    cur_rail = read_kconfig("noxforgerc", "Decoration", "AccentRailEnabled") or "false"
    cur_shadow = read_kconfig("noxforgerc", "Decoration", "ShadowStrength") or "70"

    active_mode = (
        "kdecoration3"
        if cur_lib == "io.github.loofiboss.noxforge"
        else ("aurorae" if "aurorae" in cur_lib.lower() or cur_theme.startswith("__aurorae__") else "other")
    )

    if opacity is not None and not (45 <= int(opacity) <= 100):
        raise ValueError(f"Decoration opacity must be between 45 and 100, got {opacity}")
    if shadow_strength is not None and not (0 <= int(shadow_strength) <= 100):
        raise ValueError(f"Decoration shadow strength must be between 0 and 100, got {shadow_strength}")

    has_tuning = any(v is not None for v in (border_size, opacity, forge_notch, accent_rail, shadow_strength))
    if mode == "status" and not has_tuning:
        return {
            "status": "ok",
            "mode": active_mode,
            "kdecoration3Available": plugin_path is not None,
            "pluginPath": str(plugin_path) if plugin_path else None,
            "library": cur_lib or None,
            "theme": cur_theme or None,
            "borderSize": cur_border,
            "titlebarOpacity": int(cur_opacity) if cur_opacity.isdigit() else 100,
            "forgeNotchEnabled": cur_notch.lower() != "false",
            "accentRailEnabled": cur_rail.lower() == "true",
            "shadowStrength": int(cur_shadow) if cur_shadow.isdigit() else 70,
            "configPath": str(noxrc),
            "dryRun": dry_run,
        }

    chosen_mode = mode
    fallback_used = False
    preserve_external_engine = mode == "status" and active_mode == "other"
    if chosen_mode in ("kdecoration", "kdecoration3"):
        if plugin_path is None:
            chosen_mode = "aurorae"
            fallback_used = True
        else:
            chosen_mode = "kdecoration3"
    elif chosen_mode == "status":
        chosen_mode = active_mode

    if chosen_mode == "kdecoration3":
        target_lib = "io.github.loofiboss.noxforge"
        target_theme = "NoxForgeObsidian" if cur_profile == "obsidian" else "NoxForge"
    elif chosen_mode == "aurorae":
        target_lib = "org.kde.kwin.aurorae"
        target_theme = (
            f"__aurorae__svg__{THEME_OBSIDIAN_ID}"
            if cur_profile == "obsidian"
            else f"__aurorae__svg__{THEME_GRAPHITE_ID}"
        )
    else:
        target_lib = cur_lib
        target_theme = cur_theme

    eff_border = border_size if border_size in ("none", "tiny", "normal", "large") else cur_border
    eff_opacity = int(opacity) if opacity is not None else (int(cur_opacity) if cur_opacity.isdigit() else 100)
    eff_notch = forge_notch if forge_notch is not None else (cur_notch.lower() != "false")
    eff_rail = accent_rail if accent_rail is not None else (cur_rail.lower() == "true")
    eff_shadow = int(shadow_strength) if shadow_strength is not None else (int(cur_shadow) if cur_shadow.isdigit() else 70)

    if not dry_run:
        if not preserve_external_engine:
            write_kconfig("kwinrc", "org.kde.kdecoration2", "library", target_lib)
            write_kconfig("kwinrc", "org.kde.kdecoration2", "theme", target_theme)
        write_kconfig("noxforgerc", "Decoration", "BorderSize", eff_border)
        write_kconfig("noxforgerc", "Decoration", "TitlebarOpacity", str(eff_opacity))
        write_kconfig("noxforgerc", "Decoration", "ForgeNotchEnabled", "true" if eff_notch else "false")
        write_kconfig("noxforgerc", "Decoration", "AccentRailEnabled", "true" if eff_rail else "false")
        write_kconfig("noxforgerc", "Decoration", "ShadowStrength", str(eff_shadow))
        write_kconfig("noxforgerc", "Decoration", "Variant", cur_profile)
        notify_plasma_kwin()

    return {
        "status": "dry-run" if dry_run else ("fallback-aurorae" if fallback_used else "applied"),
        "mode": chosen_mode,
        "fallbackUsed": fallback_used,
        "kdecoration3Available": plugin_path is not None,
        "pluginPath": str(plugin_path) if plugin_path else None,
        "library": target_lib or None,
        "theme": target_theme or None,
        "borderSize": eff_border,
        "titlebarOpacity": eff_opacity,
        "forgeNotchEnabled": eff_notch,
        "accentRailEnabled": eff_rail,
        "shadowStrength": eff_shadow,
        "configPath": str(noxrc),
        "dryRun": dry_run,
    }


def manage_applet(action: str = "status") -> dict[str, Any]:
    """Inspect opt-in Plasma 6 Panel-Plasmoid installation without mutating panels."""
    applet_id = "io.github.loofiboss.noxforge.applet"
    data_home = get_xdg_data_home()
    installed_candidates = [
        data_home / "plasma/plasmoids" / applet_id,
        Path("/usr/local/share/plasma/plasmoids") / applet_id,
        Path("/usr/share/plasma/plasmoids") / applet_id,
    ]
    found_applet = next((p for p in installed_candidates if (p / "metadata.json").is_file()), None)
    repo_applet = ROOT / "plasma/plasmoids" / applet_id
    source_only = False
    if found_applet is None and (repo_applet / "metadata.json").is_file():
        found_applet = repo_applet
        source_only = True

    qml_rel = "io/github/loofiboss/noxforge/applet/libnoxforgeappletplugin.so"
    backend_candidates = [
        Path("/usr/lib64/qt6/qml") / qml_rel,
        Path("/usr/lib/qt6/qml") / qml_rel,
        Path("/usr/local/lib64/qt6/qml") / qml_rel,
        Path("/usr/local/lib/qt6/qml") / qml_rel,
        Path.home() / ".local/lib64/qt6/qml" / qml_rel,
        Path.home() / ".local/lib/qt6/qml" / qml_rel,
    ]
    for env_var in ("QML_IMPORT_PATH", "QML2_IMPORT_PATH"):
        raw = os.environ.get(env_var, "")
        for entry in raw.split(":"):
            if entry.strip():
                backend_candidates.append(Path(entry.strip()) / qml_rel)
    found_backend = next((p for p in backend_candidates if p.is_file()), None)

    return {
        "action": action,
        "id": applet_id,
        "installed": found_applet is not None and not source_only,
        "sourceAvailable": found_applet is not None,
        "appletPath": str(found_applet) if found_applet else None,
        "backendAvailable": found_backend is not None,
        "backendPath": str(found_backend) if found_backend else None,
        "optInOnly": True,
        "installHint": "Right-click a Plasma panel -> Enter Edit Mode -> Add Widgets -> search 'NoxForge Quick Control'.",
    }
