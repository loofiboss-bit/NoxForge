#!/usr/bin/env python3
"""Generate NoxForge design-system consumers from the canonical token file."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from noxforge_gen import (  # noqa: E402,F401
    LOCKUP_TARGETS,
    MARK_TARGETS,
    MONO_MARK_TARGET,
    MOTION_POLICY_TARGETS,
    QML_TARGETS,
    QML_VARIANTS_CONFIG,
    ROOT,
    THEME_ID,
    THEME_OBSIDIAN_ID,
    TOKENS_PATH,
    _variant_colors,
    alacritty_theme,
    bat_tmtheme,
    brand_lockup,
    brand_mark,
    btop_theme,
    canonical_tokens,
    color_scheme,
    color_scheme_for_palette,
    cpp_header,
    delta_gitconfig,
    discord_theme,
    eza_theme,
    fastfetch_logo,
    fastfetch_theme,
    firefox_userchrome,
    firefox_usercontent,
    foot_theme,
    fzf_theme,
    ghostty_theme,
    gtk_index_theme,
    gtk_theme_css,
    helix_theme,
    kate_syntax_theme,
    kitty_theme,
    konsole_scheme,
    lazygit_theme,
    load_tokens,
    monochrome_brand_mark,
    neovim_theme,
    obsidian_color_scheme,
    obsidian_css,
    qml_motion_policy,
    qml_tokens,
    qml_variant_outputs,
    rgb,
    rofi_theme,
    starship_theme,
    systemmonitor_page,
    tmux_theme,
    union_image_assets,
    union_metadata_json,
    union_modular_css,
    union_rtl_metadata_json,
    union_rtl_overrides_css,
    union_rtl_style_css,
    union_style_css,
    union_variables_css,
    vscode_package_json,
    vscode_theme,
    wofi_css,
    yazi_theme,
    zed_theme,
    zellij_theme,
)


def outputs(tokens: dict[str, object]) -> dict[Path, str]:
    colors_text = color_scheme(tokens)
    obsidian_colors_text = obsidian_color_scheme(tokens)
    generated = {
        ROOT / "src/style/noxforgepalette.h": cpp_header(tokens),
        ROOT / "color-schemes/NoxForgeDark.colors": colors_text,
        ROOT / f"plasma/desktoptheme/{THEME_ID}/colors": colors_text,
        ROOT / f"plasma/desktoptheme/{THEME_OBSIDIAN_ID}/colors": obsidian_colors_text,
        ROOT / "color-schemes/NoxForgeObsidian.colors": obsidian_colors_text,
        ROOT / "konsole/NoxForge.colorscheme": konsole_scheme(tokens, "standard"),
        ROOT / "konsole/NoxForgeObsidian.colorscheme": konsole_scheme(tokens, "obsidian"),
        ROOT / "themes/NoxForge/gtk-3.0/gtk.css": gtk_theme_css(tokens, "standard", "3.0"),
        ROOT / "themes/NoxForge/gtk-4.0/gtk.css": gtk_theme_css(tokens, "standard", "4.0"),
        ROOT / "themes/NoxForge/index.theme": gtk_index_theme("standard", str(tokens.get("version", "22.0.0"))),
        ROOT / "themes/NoxForgeObsidian/gtk-3.0/gtk.css": gtk_theme_css(tokens, "obsidian", "3.0"),
        ROOT / "themes/NoxForgeObsidian/gtk-4.0/gtk.css": gtk_theme_css(tokens, "obsidian", "4.0"),
        ROOT / "themes/NoxForgeObsidian/index.theme": gtk_index_theme("obsidian", str(tokens.get("version", "22.0.0"))),
        ROOT / "syntax/kate/NoxForge.theme": kate_syntax_theme(tokens, "standard"),
        ROOT / "syntax/kate/NoxForgeObsidian.theme": kate_syntax_theme(tokens, "obsidian"),
        ROOT / "editors/vscode/package.json": vscode_package_json(tokens),
        ROOT / "editors/vscode/themes/noxforge-dark-color-theme.json": vscode_theme(tokens, "standard"),
        ROOT / "editors/vscode/themes/noxforge-obsidian-color-theme.json": vscode_theme(tokens, "obsidian"),
        ROOT / "editors/neovim/colors/noxforge.lua": neovim_theme(tokens, "standard"),
        ROOT / "editors/neovim/colors/noxforge_obsidian.lua": neovim_theme(tokens, "obsidian"),
        ROOT / "editors/helix/themes/noxforge.toml": helix_theme(tokens, "standard"),
        ROOT / "editors/helix/themes/noxforge_obsidian.toml": helix_theme(tokens, "obsidian"),
        ROOT / "terminals/ghostty/noxforge": ghostty_theme(tokens, "standard"),
        ROOT / "terminals/ghostty/noxforge-obsidian": ghostty_theme(tokens, "obsidian"),
        ROOT / "terminals/alacritty/noxforge.toml": alacritty_theme(tokens, "standard"),
        ROOT / "terminals/alacritty/noxforge-obsidian.toml": alacritty_theme(tokens, "obsidian"),
        ROOT / "terminals/kitty/noxforge.conf": kitty_theme(tokens, "standard"),
        ROOT / "terminals/kitty/noxforge-obsidian.conf": kitty_theme(tokens, "obsidian"),
        ROOT / "terminals/foot/noxforge.ini": foot_theme(tokens, "standard"),
        ROOT / "terminals/foot/noxforge-obsidian.ini": foot_theme(tokens, "obsidian"),
        ROOT / "editors/zed/themes/noxforge.json": zed_theme(tokens, "standard"),
        ROOT / "editors/zed/themes/noxforge_obsidian.json": zed_theme(tokens, "obsidian"),
        ROOT / "terminals/btop/themes/noxforge.theme": btop_theme(tokens, "standard"),
        ROOT / "terminals/btop/themes/noxforge_obsidian.theme": btop_theme(tokens, "obsidian"),
        ROOT / "apps/discord/noxforge.theme.css": discord_theme(tokens, "standard"),
        ROOT / "apps/discord/noxforge_obsidian.theme.css": discord_theme(tokens, "obsidian"),
        ROOT / "browsers/firefox/userChrome.css": firefox_userchrome(tokens, "standard"),
        ROOT / "browsers/firefox/userChrome_obsidian.css": firefox_userchrome(tokens, "obsidian"),
        ROOT / "browsers/firefox/userContent.css": firefox_usercontent(tokens, "standard"),
        ROOT / "browsers/firefox/userContent_obsidian.css": firefox_usercontent(tokens, "obsidian"),
        ROOT / "terminals/starship/starship.toml": starship_theme(tokens, "standard"),
        ROOT / "terminals/starship/starship-obsidian.toml": starship_theme(tokens, "obsidian"),
        ROOT / "tools/fastfetch/noxforge.jsonc": fastfetch_theme(tokens, "main"),
        ROOT / "tools/fastfetch/noxforge-cyber.jsonc": fastfetch_theme(tokens, "cyber"),
        ROOT / "tools/fastfetch/noxforge-minimal.jsonc": fastfetch_theme(tokens, "minimal"),
        ROOT / "tools/fastfetch/logo.txt": fastfetch_logo("main"),
        ROOT / "tools/fastfetch/logo_cyber.txt": fastfetch_logo("cyber"),
        ROOT / "tools/fastfetch/logo_minimal.txt": fastfetch_logo("minimal"),
        ROOT / "union/styles/noxforge/metadata.json": union_metadata_json(tokens, "standard"),
        ROOT / "union/styles/noxforge/contents/css/variables.css": union_variables_css(tokens, "standard"),
        ROOT / "union/styles/noxforge/contents/css/style.css": union_style_css(tokens, "standard"),
        **{
            ROOT / f"union/styles/noxforge/contents/css/{fname}": content
            for fname, content in union_modular_css(tokens, "standard").items()
        },
        **{
            ROOT / f"union/styles/noxforge/contents/images/{fname}": content
            for fname, content in union_image_assets(tokens, "standard").items()
        },
        ROOT / "union/styles/noxforge-rtl/metadata.json": union_rtl_metadata_json(tokens, "standard"),
        ROOT / "union/styles/noxforge-rtl/contents/css/style.css": union_rtl_style_css(tokens, "standard"),
        ROOT / "union/styles/noxforge-rtl/contents/css/overrides.css": union_rtl_overrides_css(tokens, "standard"),
        ROOT / "union/styles/noxforge-obsidian/metadata.json": union_metadata_json(tokens, "obsidian"),
        ROOT / "union/styles/noxforge-obsidian/contents/css/variables.css": union_variables_css(tokens, "obsidian"),
        ROOT / "union/styles/noxforge-obsidian/contents/css/style.css": union_style_css(tokens, "obsidian"),
        **{
            ROOT / f"union/styles/noxforge-obsidian/contents/css/{fname}": content
            for fname, content in union_modular_css(tokens, "obsidian").items()
        },
        **{
            ROOT / f"union/styles/noxforge-obsidian/contents/images/{fname}": content
            for fname, content in union_image_assets(tokens, "obsidian").items()
        },
        ROOT / "union/styles/noxforge-obsidian-rtl/metadata.json": union_rtl_metadata_json(tokens, "obsidian"),
        ROOT / "union/styles/noxforge-obsidian-rtl/contents/css/style.css": union_rtl_style_css(tokens, "obsidian"),
        ROOT / "union/styles/noxforge-obsidian-rtl/contents/css/overrides.css": union_rtl_overrides_css(tokens, "obsidian"),
        ROOT / "apps/systemmonitor/noxforge-telemetry.page": systemmonitor_page(tokens),
        ROOT / "apps/obsidian/noxforge.css": obsidian_css(tokens, "standard"),
        ROOT / "apps/obsidian/noxforge_obsidian.css": obsidian_css(tokens, "obsidian"),
        ROOT / "apps/rofi/noxforge.rasi": rofi_theme(tokens, "standard"),
        ROOT / "apps/rofi/noxforge_obsidian.rasi": rofi_theme(tokens, "obsidian"),
        ROOT / "apps/yazi/theme.toml": yazi_theme(tokens, "standard"),
        ROOT / "apps/yazi/theme_obsidian.toml": yazi_theme(tokens, "obsidian"),
        ROOT / "apps/lazygit/config.yml": lazygit_theme(tokens, "standard"),
        ROOT / "apps/lazygit/config_obsidian.yml": lazygit_theme(tokens, "obsidian"),
        ROOT / "terminals/zellij/noxforge.kdl": zellij_theme(tokens, "standard"),
        ROOT / "terminals/zellij/noxforge_obsidian.kdl": zellij_theme(tokens, "obsidian"),
        ROOT / "terminals/tmux/noxforge.conf": tmux_theme(tokens, "standard"),
        ROOT / "terminals/tmux/noxforge_obsidian.conf": tmux_theme(tokens, "obsidian"),
        ROOT / "terminals/bat/NoxForge.tmTheme": bat_tmtheme(tokens, "standard"),
        ROOT / "terminals/bat/NoxForgeObsidian.tmTheme": bat_tmtheme(tokens, "obsidian"),
        ROOT / "terminals/delta/noxforge.gitconfig": delta_gitconfig(tokens, "standard"),
        ROOT / "terminals/delta/noxforge_obsidian.gitconfig": delta_gitconfig(tokens, "obsidian"),
        ROOT / "terminals/fzf/noxforge.sh": fzf_theme(tokens, "standard", "sh"),
        ROOT / "terminals/fzf/noxforge_obsidian.sh": fzf_theme(tokens, "obsidian", "sh"),
        ROOT / "terminals/fzf/noxforge.fish": fzf_theme(tokens, "standard", "fish"),
        ROOT / "terminals/fzf/noxforge_obsidian.fish": fzf_theme(tokens, "obsidian", "fish"),
        ROOT / "terminals/eza/theme.yml": eza_theme(tokens, "standard"),
        ROOT / "terminals/eza/theme_obsidian.yml": eza_theme(tokens, "obsidian"),
        ROOT / "apps/wofi/style.css": wofi_css(tokens, "standard"),
        ROOT / "apps/wofi/style_obsidian.css": wofi_css(tokens, "obsidian"),
    }
    generated.update({path: qml_tokens(tokens, variant) for path, variant in QML_TARGETS})
    motion_policy = qml_motion_policy()
    generated.update({path: motion_policy for path in MOTION_POLICY_TARGETS})
    mark = brand_mark(tokens)
    generated.update({path: mark for path in MARK_TARGETS})
    generated[MONO_MARK_TARGET] = monochrome_brand_mark(tokens)
    lockup = brand_lockup(tokens)
    generated.update({path: lockup for path in LOCKUP_TARGETS})
    generated.update(qml_variant_outputs())
    return generated


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail when generated files drift")
    args = parser.parse_args()
    generated = outputs(load_tokens())
    drift: list[str] = []
    for path, content in generated.items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                drift.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    if drift:
        print("generated design consumers are stale: " + ", ".join(drift), file=sys.stderr)
        return 1
    if not args.check:
        print(f"Generated {len(generated)} design-system consumers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
