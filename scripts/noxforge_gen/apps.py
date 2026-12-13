"""Desktop and TUI application theme generators."""

from __future__ import annotations

import json
from .core_tokens import _variant_colors, rgb


def discord_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    version = tokens["version"]
    name = "NoxForge Obsidian" if obsidian else "NoxForge"
    desc = (
        "Official NoxForge Obsidian OLED theme for Discord (Vencord / Vesktop / Equibop / BetterDiscord). Pure black OLED surfaces and Forge accents."
        if obsidian
        else "Official NoxForge desktop theme for Discord (Vencord / Vesktop / Equibop / BetterDiscord). Quiet graphite surfaces and Forge accents."
    )
    return f"""/**
 * @name {name}
 * @author NoxForge Team
 * @version {version}
 * @noxforge-version: {version}
 * @description {desc}
 * @source https://github.com/loofiboss-bit/NoxForge
 */

:root {{
  --background-primary: {colors['background']};
  --background-secondary: {colors['surfaceSunken']};
  --background-secondary-alt: {colors['surface']};
  --background-tertiary: {colors['shadowAmbient']};
  --background-floating: {colors['surfaceOverlay']};
  --background-accent: {colors['surfaceRaised']};
  --background-modifier-hover: {colors['surfaceHover']};
  --background-modifier-active: {colors['surfaceSelected']};
  --background-modifier-selected: {colors['surfaceSelected']};
  --background-modifier-accent: {colors['border']};
  --bg-base-primary: {colors['background']};
  --bg-base-secondary: {colors['surfaceSunken']};
  --bg-base-tertiary: {colors['surface']};
  --bg-surface-overlay: {colors['surfaceOverlay']};
  --channeltextarea-background: {colors['surface']};

  --text-normal: {colors['textPrimary']};
  --text-muted: {colors['textSecondary']};
  --text-link: {colors['detailCyan']};
  --header-primary: {colors['textPrimary']};
  --header-secondary: {colors['textSecondary']};
  --interactive-normal: {colors['textSecondary']};
  --interactive-hover: {colors['textPrimary']};
  --interactive-active: {colors['accent']};
  --interactive-muted: {colors['textDisabled']};

  --brand-experiment: {colors['accent']};
  --brand-experiment-560: {colors['accentPressed']};
  --brand-500: {colors['accent']};
  --brand-560: {colors['accentPressed']};
  --accent-color: {colors['accent']};
  --focus-primary: {colors['accent']};
  --button-filled-brand-background: {colors['accent']};
  --button-filled-brand-background-hover: {colors['accentPressed']};
  --button-filled-brand-text: {colors['background']};
  --button-positive-background: {colors['accent']};
  --button-positive-text: {colors['background']};
  --status-positive: {colors['accent']};
  --status-warning: {colors['neutral']};
  --status-danger: {colors['negative']};
  --scrollbar-auto-thumb: {colors['borderStrong']};
  --scrollbar-auto-track: {colors['surfaceSunken']};
  --scrollbar-thin-thumb: {colors['border']};
}}

.theme-dark [class*="lookFilled"][class*="colorBrand"],
.theme-dark [class*="lookFilled"][class*="colorBrand"]:hover {{
  color: {colors['background']} !important;
}}
"""


def firefox_userchrome(tokens: dict[str, object], variant: str = "standard") -> str:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    geometry = tokens["geometry"]
    version = str(tokens.get("version", "21.0.0"))
    title_suffix = "Obsidian OLED" if obsidian else "Precision"
    return f"""/* SPDX-License-Identifier: MIT */
/* @noxforge-version: {version} */
/* NoxForge {title_suffix} userChrome.css for Firefox, Zen Browser & LibreWolf */

:root {{
  --noxforge-bg: {colors['background']};
  --noxforge-surface: {colors['surface']};
  --noxforge-surface-raised: {colors['surfaceRaised']};
  --noxforge-border: {colors['border']};
  --noxforge-accent: {colors['accent']};
  --noxforge-text-primary: {colors['textPrimary']};
  --noxforge-text-secondary: {colors['textSecondary']};
  --noxforge-radius: {geometry['cornerRadius']}px;
  --noxforge-notch: {geometry['forgeNotch']}px;
}}

/* Base Browser Window & Toolbars */
#navigator-toolbox,
#TabsToolbar,
#nav-bar,
#PersonalToolbar {{
  background-color: var(--noxforge-bg) !important;
  color: var(--noxforge-text-primary) !important;
  border-color: var(--noxforge-border) !important;
}}

/* URL Bar */
#urlbar,
#searchbar {{
  --toolbar-field-color: var(--noxforge-text-primary) !important;
  --toolbar-field-focus-color: var(--noxforge-text-primary) !important;
  color: var(--noxforge-text-primary) !important;
}}

#urlbar-background,
#searchbar {{
  background-color: var(--noxforge-surface) !important;
  border: 1px solid var(--noxforge-border) !important;
  border-radius: var(--noxforge-radius) !important;
  color: var(--noxforge-text-primary) !important;
}}

#urlbar-input {{
  color: var(--noxforge-text-primary) !important;
}}

#urlbar[focused="true"] > #urlbar-background {{
  border-color: var(--noxforge-accent) !important;
  box-shadow: 0 0 0 1px var(--noxforge-accent) !important;
}}

/* Tabs */
.tab-background {{
  border-radius: var(--noxforge-radius) var(--noxforge-radius) 0 0 !important;
  margin-block: 2px !important;
}}

/* Inactive Tab */
.tabbrowser-tab:not([selected="true"]) .tab-background {{
  background-color: transparent !important;
}}

.tabbrowser-tab:not([selected="true"]):hover .tab-background {{
  background-color: var(--noxforge-surface) !important;
}}

/* Active Tab with Forge Notch signature */
.tabbrowser-tab[selected="true"] .tab-background {{
  background-color: var(--noxforge-surface-raised) !important;
  border-top: 1px solid var(--noxforge-border) !important;
  border-left: 1px solid var(--noxforge-border) !important;
  border-right: 1px solid var(--noxforge-border) !important;
  position: relative !important;
}}

.tabbrowser-tab[selected="true"] .tab-background::before {{
  content: "" !important;
  position: absolute !important;
  top: 0 !important;
  left: 0 !important;
  width: var(--noxforge-notch) !important;
  height: var(--noxforge-notch) !important;
  background-color: var(--noxforge-accent) !important;
}}

/* Tab Text & Icons */
.tab-label {{
  color: var(--noxforge-text-primary) !important;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans", sans-serif !important;
  font-size: 12px !important;
}}

.tabbrowser-tab:not([selected="true"]) .tab-label {{
  color: var(--noxforge-text-secondary) !important;
}}

/* Context Menus & Popups */
menupopup, panel {{
  --panel-background: var(--noxforge-surface) !important;
  --panel-border-color: var(--noxforge-border) !important;
  --panel-color: var(--noxforge-text-primary) !important;
  border-radius: var(--noxforge-radius) !important;
}}
"""


def firefox_usercontent(tokens: dict[str, object], variant: str = "standard") -> str:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    version = str(tokens.get("version", "21.0.0"))
    title_suffix = "Obsidian OLED" if obsidian else "Graphite"
    return f"""/* SPDX-License-Identifier: MIT */
/* @noxforge-version: {version} */
/* NoxForge {title_suffix} userContent.css for Firefox, Zen Browser & LibreWolf internal pages */

@-moz-document url("about:newtab"), url("about:home"), url("about:privatebrowsing"),
               url-prefix("about:preferences"), url-prefix("about:addons"), url-prefix("about:config") {{
  :root {{
    --in-content-page-background: {colors['background']} !important;
    --in-content-box-background: {colors['surface']} !important;
    --in-content-box-background-hover: {colors['surfaceHover']} !important;
    --in-content-box-border-color: {colors['border']} !important;
    --in-content-page-color: {colors['textPrimary']} !important;
    --in-content-deemphasized-text: {colors['textSecondary']} !important;
    --in-content-primary-button-background: {colors['accent']} !important;
    --in-content-primary-button-background-hover: {colors['accentPressed']} !important;
    --in-content-primary-button-text-color: {colors['background']} !important;
    --in-content-accent-color: {colors['accent']} !important;
    --in-content-link-color: {colors['detailCyan']} !important;
    --newtab-background-color: {colors['background']} !important;
    --newtab-background-color-secondary: {colors['surface']} !important;
    --newtab-text-primary-color: {colors['textPrimary']} !important;
    --newtab-primary-action-background: {colors['accent']} !important;
    --newtab-primary-action-foreground: {colors['background']} !important;
    --newtab-primary-action-text-color: {colors['background']} !important;
    scrollbar-color: {colors['borderStrong']} {colors['surfaceSunken']} !important;
  }}

  body {{
    background-color: {colors['background']} !important;
    color: {colors['textPrimary']} !important;
  }}

  ::selection {{
    background-color: {colors['accentPressed']} !important;
    color: {colors['background']} !important;
  }}
}}
"""


def wofi_css(tokens: dict[str, object], variant: str = "standard") -> str:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    geometry = tokens["geometry"]
    version = str(tokens.get("version", "21.0.0"))
    return f"""/* SPDX-License-Identifier: MIT */
/* @noxforge-version: {version} */
/* Generated by scripts/generate_design_system.py for NoxForge {variant.capitalize()} Wofi. */

window {{
  margin: 0px;
  border: 1px solid {colors['edgeHighlight']};
  border-radius: {geometry['overlayRadius']}px;
  background-color: {colors['background']};
  color: {colors['textPrimary']};
  font-family: "Inter", "Noto Sans", sans-serif;
  font-size: 13px;
}}

#input {{
  margin: 10px 10px 6px 10px;
  padding: 8px 12px;
  border: 1px solid {colors['border']};
  border-radius: {geometry['cornerRadius']}px;
  background-color: {colors['surfaceSunken']};
  color: {colors['textPrimary']};
}}

#input:focus {{
  border-color: {colors['accent']};
  box-shadow: none;
}}

#inner-box,
#outer-box,
#scroll {{
  margin: 0px;
  padding: 4px;
  border: none;
  background-color: {colors['background']};
}}

#entry {{
  padding: 8px 12px;
  margin: 2px 6px;
  border-radius: {geometry['cornerRadius']}px;
  border-left: 3px solid transparent;
  background-color: transparent;
  color: {colors['textPrimary']};
}}

#entry:selected {{
  background-color: {colors['surfaceSelected']};
  border-left: 3px solid {colors['accent']};
  color: {colors['textPrimary']};
}}

#text:selected {{
  color: {colors['accent']};
  font-weight: 600;
}}
"""


def obsidian_css(tokens: dict[str, object], variant: str = "standard") -> str:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    geometry = tokens["geometry"]
    version = str(tokens.get("version", "19.0.0"))
    variant_label = "Obsidian OLED" if obsidian else "Graphite"
    bg_pri = colors["background"]
    bg_alt = colors["surfaceSunken"]
    bg_sec = colors["surface"]
    bg_raised = colors["surfaceRaised"]
    border = colors["border"]
    text_pri = colors["textPrimary"]
    text_sec = colors["textSecondary"]
    text_faint = colors["textDisabled"]
    accent = colors["accent"]
    accent_pressed = colors["accentPressed"]
    cr = geometry["cornerRadius"]
    notch = geometry["forgeNotch"]

    return f"""/*
 * SPDX-License-Identifier: MIT
 * @noxforge-version: {version}
 * Generated by scripts/generate_design_system.py for Obsidian.md ({variant_label}).
 */

.theme-dark {{
    --background-primary: {bg_pri};
    --background-primary-alt: {bg_alt};
    --background-secondary: {bg_sec};
    --background-secondary-alt: {bg_raised};
    --background-modifier-border: {border};
    --background-modifier-form-field: {bg_alt};
    --text-normal: {text_pri};
    --text-muted: {text_sec};
    --text-faint: {text_faint};
    --text-accent: {accent};
    --text-accent-hover: {accent_pressed};
    --text-on-accent: {colors["accentInk"]};
    --text-on-accent-inverted: {text_pri};
    --interactive-accent: {accent};
    --interactive-accent-hover: {accent_pressed};
    --scrollbar-bg: transparent;
    --scrollbar-thumb-bg: {border};
    --radius-s: {cr}px;
    --radius-m: {notch}px;
    --radius-l: 6px;
}}
"""


def rofi_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    geometry = tokens["geometry"]
    version = str(tokens.get("version", "19.0.0"))
    variant_label = "Obsidian OLED" if obsidian else "Graphite"
    bg = colors["background"]
    surf = colors["surface"]
    surf_sel = colors["surfaceSelected"]
    border = colors["border"]
    text_pri = colors["textPrimary"]
    text_sec = colors["textSecondary"]
    text_dis = colors["textDisabled"]
    accent = colors["accent"]
    accent_ink = colors["accentInk"]
    cr = geometry["cornerRadius"]
    notch = geometry["forgeNotch"]

    return f"""/**
 * SPDX-License-Identifier: MIT
 * @noxforge-version: {version}
 * Generated by scripts/generate_design_system.py for Rofi / Wofi ({variant_label}).
 */

* {{
    bg-col: {bg};
    bg-col-light: {surf};
    border-col: {border};
    selected-col: {surf_sel};
    blue: {accent};
    fg-col: {text_pri};
    fg-col2: {text_sec};
    grey: {text_dis};

    width: 620;
    font: "Noto Sans 11";
}}

element-text, element-icon , mode-switcher {{
    background-color: inherit;
    text-color:       inherit;
}}

window {{
    height: 380px;
    border: 1px;
    border-radius: {notch}px;
    border-color: @border-col;
    background-color: @bg-col;
}}

mainbox {{
    background-color: @bg-col;
}}

inputbar {{
    children: [prompt,entry];
    background-color: @bg-col;
    border-radius: {cr}px;
    padding: 4px;
}}

prompt {{
    background-color: @blue;
    padding: 6px;
    text-color: {accent_ink};
    border-radius: {cr}px;
    margin: 20px 0px 0px 20px;
}}

textbox-prompt-colon {{
    expand: false;
    str: ":";
}}

entry {{
    padding: 6px;
    margin: 20px 0px 0px 10px;
    text-color: @fg-col;
    background-color: @bg-col;
}}

listview {{
    border: 0px 0px 0px;
    padding: 6px 0px 0px;
    margin: 10px 0px 0px 20px;
    columns: 2;
    lines: 5;
    background-color: @bg-col;
}}

element {{
    padding: 5px;
    background-color: @bg-col;
    text-color: @fg-col;
    border-radius: {cr}px;
}}

element selected {{
    background-color:  @selected-col;
    text-color: @blue;
    border: 1px;
    border-color: @blue;
}}
"""


def systemmonitor_page(tokens: dict[str, object]) -> str:
    colors = tokens["colors"]
    version = str(tokens.get("version", "19.0.0"))
    c_accent = rgb(colors["accent"])
    c_cyan = rgb(colors["detailCyan"])
    c_violet = rgb(colors["detailViolet"])
    c_amber = rgb(colors["neutral"])
    return f"""# SPDX-License-Identifier: MIT
# @noxforge-version: {version}
# Generated by scripts/generate_design_system.py for KDE Plasma 6.8 System Monitor.

[Face-noxforge-cpu][Appearance]
chartFace=org.kde.ksysguard.linechart
Title=CPU & Core Affinity Telemetry

[Face-noxforge-cpu][Sensors]
highPrioritySensorIds=["cpu/all/usage"]

[Face-noxforge-cpu][SensorColors]
cpu/all/usage={c_accent}

[Face-noxforge-gpu-vram][Appearance]
chartFace=org.kde.ksysguard.piechart
Title=GPU & VRAM % (Plasma 6.8)

[Face-noxforge-gpu-vram][Sensors]
highPrioritySensorIds=["gpu/all/usage","gpu/all/usedVram"]

[Face-noxforge-gpu-vram][SensorColors]
gpu/all/usage={c_cyan}
gpu/all/usedVram={c_violet}

[Face-noxforge-memory][Appearance]
chartFace=org.kde.ksysguard.horizontalbars
Title=Memory & Swap Allocation

[Face-noxforge-memory][Sensors]
highPrioritySensorIds=["memory/physical/used","memory/swap/used"]

[Face-noxforge-memory][SensorColors]
memory/physical/used={c_accent}
memory/swap/used={c_amber}

[Face-noxforge-network][Appearance]
chartFace=org.kde.ksysguard.linechart
Title=Network Throughput

[Face-noxforge-network][Sensors]
highPrioritySensorIds=["network/all/download","network/all/upload"]

[Face-noxforge-network][SensorColors]
network/all/download={c_cyan}
network/all/upload={c_violet}

[Face-noxforge-processes][Appearance]
chartFace=org.kde.ksysguard.processtable
Title=Active Processes & CPU Affinity

[page]
actionsFace=
icon=speedometer
loadType=ondemand
margin=2
version=1
Title=NoxForge Kinetic Telemetry

[page][row-0]
Title=Hardware & VRAM Telemetry
heightMode=balanced
isTitle=false
name=row-0

[page][row-0][column-0]
name=column-0
noMargins=false
showBackground=true

[page][row-0][column-0][section-0]
face=Face-noxforge-cpu
isSeparator=false
name=section-0

[page][row-0][column-1]
name=column-1
noMargins=false
showBackground=true

[page][row-0][column-1][section-0]
face=Face-noxforge-gpu-vram
isSeparator=false
name=section-0

[page][row-0][column-2]
name=column-2
noMargins=false
showBackground=true

[page][row-0][column-2][section-0]
face=Face-noxforge-memory
isSeparator=false
name=section-0

[page][row-1]
Title=Network & Processes
heightMode=balanced
isTitle=false
name=row-1

[page][row-1][column-0]
name=column-0
noMargins=false
showBackground=true

[page][row-1][column-0][section-0]
face=Face-noxforge-network
isSeparator=false
name=section-0

[page][row-1][column-0][section-1]
face=Face-noxforge-processes
isSeparator=false
name=section-1
"""


def yazi_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    colors, label = _variant_colors(tokens, variant)
    version = str(tokens.get("version", "20.0.0"))
    return f'''# SPDX-License-Identifier: MIT
# @noxforge-version: {version}
# Generated by scripts/generate_design_system.py for Yazi ({label}).

[mgr]
cwd = {{ fg = "{colors["accent"]}", bold = true }}
hovered = {{ fg = "{colors["accentInk"]}", bg = "{colors["accent"]}", bold = true }}
preview_hovered = {{ underline = true }}
find_keyword = {{ fg = "{colors["neutral"]}", bold = true, italic = true }}
find_position = {{ fg = "{colors["detailViolet"]}", bg = "reset", bold = true }}
marker_copied = {{ fg = "{colors["accent"]}", bg = "{colors["accent"]}" }}
marker_cut = {{ fg = "{colors["negative"]}", bg = "{colors["negative"]}" }}
marker_marked = {{ fg = "{colors["detailCyan"]}", bg = "{colors["detailCyan"]}" }}
marker_selected = {{ fg = "{colors["neutral"]}", bg = "{colors["neutral"]}" }}
tab_active = {{ fg = "{colors["accentInk"]}", bg = "{colors["accent"]}", bold = true }}
tab_inactive = {{ fg = "{colors["textSecondary"]}", bg = "{colors["surfaceRaised"]}" }}
border_symbol = "│"
border_style = {{ fg = "{colors["border"]}" }}

[mode]
normal_main = {{ fg = "{colors["accentInk"]}", bg = "{colors["accent"]}", bold = true }}
normal_alt = {{ fg = "{colors["textPrimary"]}", bg = "{colors["surfaceRaised"]}" }}
select_main = {{ fg = "{colors["accentInk"]}", bg = "{colors["detailCyan"]}", bold = true }}
select_alt = {{ fg = "{colors["textPrimary"]}", bg = "{colors["surfaceRaised"]}" }}
unset_main = {{ fg = "{colors["accentInk"]}", bg = "{colors["neutral"]}", bold = true }}
unset_alt = {{ fg = "{colors["textPrimary"]}", bg = "{colors["surfaceRaised"]}" }}

[status]
separator_open = ""
separator_close = ""
progress_label = {{ fg = "{colors["textPrimary"]}", bold = true }}
progress_normal = {{ fg = "{colors["accent"]}", bg = "{colors["surface"]}" }}
progress_error = {{ fg = "{colors["negative"]}", bg = "{colors["surface"]}" }}
perm_type = {{ fg = "{colors["detailCyan"]}" }}
perm_read = {{ fg = "{colors["neutral"]}" }}
perm_write = {{ fg = "{colors["negative"]}" }}
perm_exec = {{ fg = "{colors["accent"]}" }}
perm_sep = {{ fg = "{colors["textDisabled"]}" }}

[input]
border = {{ fg = "{colors["accent"]}" }}
title = {{ fg = "{colors["textPrimary"]}" }}
value = {{ fg = "{colors["textPrimary"]}" }}
selected = {{ reversed = true }}

[select]
border = {{ fg = "{colors["borderStrong"]}" }}
active = {{ fg = "{colors["accent"]}", bold = true }}
inactive = {{ fg = "{colors["textSecondary"]}" }}

[completion]
border = {{ fg = "{colors["accent"]}" }}
active = {{ fg = "{colors["accentInk"]}", bg = "{colors["accent"]}" }}
inactive = {{ fg = "{colors["textPrimary"]}" }}

[filetype]
rules = [
  {{ mime = "image/*", fg = "{colors["detailCyan"]}" }},
  {{ mime = "video/*", fg = "{colors["detailViolet"]}" }},
  {{ mime = "audio/*", fg = "{colors["neutral"]}" }},
  {{ name = "*/", fg = "{colors["accent"]}", bold = true }}
]
'''


def lazygit_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    colors, label = _variant_colors(tokens, variant)
    version = str(tokens.get("version", "20.0.0"))
    return f'''# SPDX-License-Identifier: MIT
# @noxforge-version: {version}
# Generated by scripts/generate_design_system.py for Lazygit ({label}).

gui:
  border: rounded
  theme:
    activeBorderColor:
      - "{colors["accent"]}"
      - bold
    inactiveBorderColor:
      - "{colors["border"]}"
    searchingActiveBorderColor:
      - "{colors["detailCyan"]}"
      - bold
    optionsTextColor:
      - "{colors["detailCyan"]}"
    selectedLineBgColor:
      - "{colors["surfaceSelected"]}"
    cherryPickedCommitBgColor:
      - "{colors["surfaceRaised"]}"
    cherryPickedCommitFgColor:
      - "{colors["detailViolet"]}"
    markedBaseCommitBgColor:
      - "{colors["accentSoft"]}"
    markedBaseCommitFgColor:
      - "{colors["neutral"]}"
    unstagedChangesColor:
      - "{colors["negative"]}"
    defaultFgColor:
      - "{colors["textPrimary"]}"
'''
