"""GTK 3.0 and GTK 4.0 / Libadwaita theme generators."""

from __future__ import annotations


def gtk_theme_css(tokens: dict[str, object], variant: str = "standard", gtk_version: str = "3.0") -> str:
    colors = tokens["colors"]
    obsidian_colors = tokens.get("colorsObsidian", tokens["variants"]["obsidian"])
    is_obsidian = variant == "obsidian"
    is_gtk4 = gtk_version == "4.0"
    version = str(tokens.get("version", "21.0.0"))
    bg = obsidian_colors["background"] if is_obsidian else colors["background"]
    surface = obsidian_colors["surface"] if is_obsidian else colors["surface"]
    surface_sunken = obsidian_colors["surfaceSunken"] if is_obsidian else colors["surfaceSunken"]
    surface_raised = obsidian_colors["surfaceRaised"] if is_obsidian else colors["surfaceRaised"]
    surface_overlay = obsidian_colors["surfaceOverlay"] if is_obsidian else colors["surfaceOverlay"]
    surface_hover = obsidian_colors["surfaceHover"] if is_obsidian else colors["surfaceHover"]
    surface_selected = obsidian_colors["surfaceSelected"] if is_obsidian else colors["surfaceSelected"]
    fg = colors["textPrimary"]
    fg_secondary = colors["textSecondary"]
    fg_disabled = colors["textDisabled"]
    accent = colors["accent"]
    accent_pressed = colors["accentPressed"]
    accent_ink = obsidian_colors["accentInk"] if is_obsidian else colors["accentInk"]
    border = obsidian_colors["border"] if is_obsidian else colors["border"]
    border_strong = obsidian_colors["borderStrong"] if is_obsidian else colors["borderStrong"]
    edge_highlight = obsidian_colors["edgeHighlight"] if is_obsidian else colors["edgeHighlight"]
    outline_muted = obsidian_colors["outlineMuted"] if is_obsidian else colors["outlineMuted"]
    red = colors["negative"]
    amber = colors["neutral"]

    version_specific = (
        """
/* GTK 4.0 & Libadwaita Precision Extensions */
window:backdrop, dialog:backdrop {
    color: @theme_fg_secondary;
}

headerbar:backdrop {
    background-color: @window_bg_color;
    color: @theme_fg_secondary;
    border-bottom-color: @theme_outline_muted;
}

windowcontrols > button {
    min-width: 24px;
    min-height: 24px;
    padding: 0;
    margin: 0 2px;
    border-radius: 50%;
    background-color: @card_bg_color;
    border: 1px solid @theme_border_color;
    color: @theme_fg_secondary;
    transition: background-color 120ms ease-out, color 120ms ease-out, border-color 120ms ease-out;
}

windowcontrols > button:hover {
    background-color: @theme_view_hover;
    border-color: @theme_edge_highlight;
    color: @window_fg_color;
}

windowcontrols > button.close:hover {
    background-color: @destructive_bg_color;
    border-color: @destructive_color;
    color: @destructive_fg_color;
}

switch {
    min-width: 44px;
    min-height: 24px;
    padding: 2px;
    border-radius: 12px;
    background-color: @headerbar_bg_color;
    border: 1px solid @theme_border_strong;
    transition: background-color 120ms ease-out, border-color 120ms ease-out;
}

switch > slider {
    min-width: 18px;
    min-height: 18px;
    border-radius: 50%;
    background-color: @theme_fg_secondary;
    transition: background-color 120ms ease-out;
}

switch:checked {
    background-color: @accent_bg_color;
    border-color: @accent_color;
}

switch:checked > slider {
    background-color: @accent_fg_color;
}

scale > trough {
    min-height: 4px;
    min-width: 4px;
    border-radius: 3px;
    background-color: @theme_border_strong;
}

scale > trough > highlight {
    border-radius: 3px;
    background-color: @accent_bg_color;
}

scale > trough > slider {
    min-width: 16px;
    min-height: 16px;
    margin: -6px;
    border-radius: 50%;
    background-color: @window_fg_color;
    border: 2px solid @accent_color;
}

scale > trough > slider:hover {
    background-color: @accent_color;
}

progressbar > trough {
    min-height: 6px;
    border-radius: 4px;
    background-color: @headerbar_bg_color;
    border: 1px solid @theme_border_color;
}

progressbar > trough > progress {
    border-radius: 4px;
    background-color: @accent_bg_color;
}

viewswitcher > button {
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 4px 4px 0 0;
    color: @theme_fg_secondary;
    padding: 6px 12px;
}

viewswitcher > button:hover {
    background-color: @theme_view_hover;
    color: @window_fg_color;
}

viewswitcher > button:checked {
    background-color: @card_bg_color;
    color: @window_fg_color;
    border-bottom: 2px solid @accent_color;
}

viewswitcherbar > actionbar > revealer > box {
    background-color: @headerbar_bg_color;
    border-top: 1px solid @theme_border_color;
}

statuspage {
    background-color: @window_bg_color;
    color: @window_fg_color;
}

statuspage .icon {
    color: @accent_color;
}

statuspage .title {
    color: @window_fg_color;
    font-weight: 700;
}

statuspage .description {
    color: @theme_fg_secondary;
}

entry:focus-within {
    border-color: @accent_color;
    outline: 2px solid @accent_color;
    outline-offset: -1px;
}

dialog.alert, messagedialog {
    background-color: @dialog_bg_color;
    border: 1px solid @theme_edge_highlight;
    border-radius: 8px;
}

@media (prefers-reduced-motion: reduce) {
    * {
        transition-duration: 0ms;
        animation-duration: 0ms;
    }
}
"""
        if is_gtk4
        else """
/* GTK 3.0 Compatibility Extensions */
window:backdrop, dialog:backdrop {
    color: @theme_fg_secondary;
}

headerbar:backdrop {
    background-color: @window_bg_color;
    color: @theme_fg_secondary;
    border-bottom-color: @theme_outline_muted;
}

menubar, toolbar {
    background-color: @headerbar_bg_color;
    border-bottom: 1px solid @theme_border_color;
    color: @window_fg_color;
}

popover, popover.background {
    background-color: @popover_bg_color;
    border: 1px solid @theme_edge_highlight;
    border-radius: 8px;
    color: @popover_fg_color;
    padding: 4px;
}

combobox > box > button.combo {
    background-color: @card_bg_color;
    border: 1px solid @theme_border_color;
    border-radius: 6px;
    color: @card_fg_color;
}

treeview.view:selected, treeview:selected {
    background-color: @theme_view_active;
    color: @view_fg_color;
}

check:checked {
    -gtk-icon-source: -gtk-icontheme("object-select-symbolic");
}

radio:checked {
    -gtk-icon-source: -gtk-icontheme("radio-checked-symbolic");
}

progressbar trough {
    background-color: @headerbar_bg_color;
    border: 1px solid @theme_border_color;
    border-radius: 4px;
    min-height: 6px;
}

switch {
    min-width: 44px;
    min-height: 24px;
    padding: 2px;
    background-color: @headerbar_bg_color;
    border: 1px solid @theme_border_strong;
    border-radius: 12px;
}

switch slider {
    background-color: @theme_fg_secondary;
    border-radius: 50%;
    min-width: 18px;
    min-height: 18px;
}

switch:checked slider {
    background-color: @accent_fg_color;
}

scale trough {
    background-color: @theme_border_strong;
    border-radius: 3px;
    min-height: 4px;
}

scale slider {
    background-color: @window_fg_color;
    border: 2px solid @accent_color;
    border-radius: 50%;
    min-width: 16px;
    min-height: 16px;
}
"""
    )

    return f"""/* SPDX-License-Identifier: MIT */
/* @noxforge-version: {version} */
/* Generated by scripts/generate_design_system.py for NoxForge {variant.capitalize()} GTK {gtk_version}. Do not edit directly. */

@define-color theme_bg_color {bg};
@define-color theme_fg_color {fg};
@define-color theme_fg_secondary {fg_secondary};
@define-color theme_fg_disabled {fg_disabled};
@define-color theme_base_color {surface};
@define-color theme_text_color {fg};
@define-color theme_selected_bg_color {accent};
@define-color theme_selected_fg_color {accent_ink};
@define-color theme_view_hover {surface_hover};
@define-color theme_view_active {surface_selected};
@define-color theme_border_color {border};
@define-color theme_border_strong {border_strong};
@define-color theme_edge_highlight {edge_highlight};
@define-color theme_outline_muted {outline_muted};
@define-color accent_color {accent};
@define-color accent_bg_color {accent};
@define-color accent_fg_color {accent_ink};
@define-color accent_pressed_color {accent_pressed};
@define-color window_bg_color {bg};
@define-color window_fg_color {fg};
@define-color view_bg_color {surface};
@define-color view_fg_color {fg};
@define-color headerbar_bg_color {surface_sunken};
@define-color headerbar_fg_color {fg};
@define-color headerbar_border_color {border};
@define-color card_bg_color {surface_raised};
@define-color card_fg_color {fg};
@define-color card_border_color {border};
@define-color popover_bg_color {surface_overlay};
@define-color popover_fg_color {fg};
@define-color dialog_bg_color {surface_overlay};
@define-color dialog_fg_color {fg};
@define-color destructive_color {red};
@define-color destructive_bg_color {red};
@define-color destructive_fg_color {accent_ink};
@define-color warning_color {amber};
@define-color warning_bg_color {amber};
@define-color warning_fg_color {accent_ink};
@define-color success_color {accent};
@define-color success_bg_color {accent};
@define-color success_fg_color {accent_ink};

/* Global application surfaces */
window, dialog {{
    background-color: @window_bg_color;
    color: @window_fg_color;
}}

headerbar {{
    background-color: @headerbar_bg_color;
    border-bottom: 1px solid @headerbar_border_color;
    color: @headerbar_fg_color;
    padding: 4px 6px;
}}

/* Standard controls & buttons */
button {{
    background-color: @card_bg_color;
    border: 1px solid @theme_outline_muted;
    border-radius: 6px;
    color: @card_fg_color;
    padding: 4px 12px;
    transition: background-color 90ms ease-out, border-color 90ms ease-out;
}}

button:hover {{
    background-color: @theme_view_hover;
    border-color: @theme_edge_highlight;
}}

button:active {{
    background-color: @headerbar_bg_color;
    border-color: @accent_color;
}}

button:checked {{
    background-color: @theme_view_active;
    border-color: @accent_color;
    color: @window_fg_color;
}}

button:checked:hover {{
    background-color: @theme_view_hover;
    border-color: @accent_color;
}}

button.flat {{
    background-color: transparent;
    border-color: transparent;
}}

button.flat:hover {{
    background-color: @theme_view_hover;
    border-color: @theme_border_color;
}}

button.flat:checked {{
    background-color: @theme_view_active;
    border-color: @accent_color;
}}

button:focus {{
    outline: 2px solid @accent_color;
    outline-offset: 1px;
}}

button.suggested-action {{
    background-color: @accent_bg_color;
    border-color: @accent_color;
    color: @accent_fg_color;
    font-weight: 600;
}}

button.suggested-action:hover, button.suggested-action:active {{
    background-color: @accent_pressed_color;
    border-color: @accent_pressed_color;
    color: @accent_fg_color;
}}

button.destructive-action {{
    background-color: @destructive_bg_color;
    border-color: @destructive_color;
    color: @destructive_fg_color;
    font-weight: 600;
}}

button:disabled, button.suggested-action:disabled, button.destructive-action:disabled {{
    background-color: @view_bg_color;
    border-color: @theme_border_color;
    color: @theme_fg_disabled;
    opacity: 0.72;
}}

/* Text entry fields */
entry {{
    background-color: @headerbar_bg_color;
    border: 1px solid @theme_border_color;
    border-radius: 4px;
    color: @view_fg_color;
    padding: 4px 8px;
}}

entry:focus {{
    border-color: @accent_color;
    outline: 1px solid @accent_color;
}}

entry:disabled {{
    opacity: 0.55;
    color: @theme_fg_disabled;
}}

/* List views and item trees */
treeview, listview, row {{
    background-color: @view_bg_color;
    color: @view_fg_color;
}}

row {{
    border-left: 3px solid transparent;
}}

row:dir(rtl) {{
    border-left: none;
    border-right: 3px solid transparent;
}}

row:hover {{
    background-color: @theme_view_hover;
}}

row:selected {{
    background-color: @theme_view_active;
    color: @view_fg_color;
    border-left: 3px solid @accent_color;
}}

row:selected:dir(rtl) {{
    border-left: none;
    border-right: 3px solid @accent_color;
}}

row:disabled {{
    color: @theme_fg_disabled;
    opacity: 0.65;
}}

/* Tabs / Notebook */
notebook > header.top > tab {{
    background-color: @headerbar_bg_color;
    border: 1px solid @theme_border_color;
    border-bottom: none;
    border-radius: 4px 4px 0 0;
    color: @theme_fg_secondary;
    padding: 4px 12px;
}}

notebook > header.top > tab:checked, notebook > header.top > tab:active {{
    background-color: @view_bg_color;
    color: @view_fg_color;
    border-top: 2px solid @accent_color;
}}

/* Scrollbars */
scrollbar slider {{
    background-color: @theme_border_color;
    border-radius: 4px;
    min-width: 6px;
    min-height: 6px;
}}

scrollbar slider:hover {{
    background-color: @theme_border_strong;
}}

/* Checkboxes, switches, and progress indicators */
check, radio {{
    background-color: @headerbar_bg_color;
    border: 1px solid @theme_border_strong;
    border-radius: 4px;
    min-width: 16px;
    min-height: 16px;
}}

radio {{
    border-radius: 50%;
}}

check:checked, radio:checked, switch:checked {{
    background-color: @accent_bg_color;
    border-color: @accent_color;
    color: @accent_fg_color;
}}

check:disabled, radio:disabled, switch:disabled {{
    opacity: 0.55;
}}

progressbar progress, scale highlight {{
    background-color: @accent_bg_color;
    border-color: @accent_color;
}}

/* Text and view selections */
selection, entry selection, textview text selection, label selection {{
    background-color: @accent_bg_color;
    color: @accent_fg_color;
}}

/* Libadwaita & GTK 4 Navigation Sidebars, Boxed Lists & Cards */
.navigation-sidebar {{
    background-color: @headerbar_bg_color;
    color: @window_fg_color;
}}

.navigation-sidebar > row {{
    background-color: transparent;
    border-left: 3px solid transparent;
    border-radius: 6px;
    margin: 2px 6px;
    padding: 6px 10px;
}}

.navigation-sidebar > row:dir(rtl) {{
    border-left: none;
    border-right: 3px solid transparent;
}}

.navigation-sidebar > row:hover {{
    background-color: @theme_view_hover;
}}

.navigation-sidebar > row:selected {{
    background-color: @theme_view_active;
    color: @window_fg_color;
    border-left: 3px solid @accent_color;
}}

.navigation-sidebar > row:selected:dir(rtl) {{
    border-left: none;
    border-right: 3px solid @accent_color;
}}

list.boxed-list, card, .card {{
    background-color: @card_bg_color;
    border: 1px solid @card_border_color;
    border-radius: 6px;
    color: @card_fg_color;
}}

list.boxed-list > row {{
    background-color: @card_bg_color;
    border-left: 3px solid transparent;
    border-bottom: 1px solid @card_border_color;
    padding: 8px 12px;
}}

list.boxed-list > row:dir(rtl) {{
    border-left: none;
    border-right: 3px solid transparent;
}}

list.boxed-list > row:last-child {{
    border-bottom: none;
}}

list.boxed-list > row:hover {{
    background-color: @theme_view_hover;
}}

list.boxed-list > row:selected {{
    background-color: @theme_view_active;
    color: @card_fg_color;
    border-left: 3px solid @accent_color;
}}

list.boxed-list > row:selected:dir(rtl) {{
    border-left: none;
    border-right: 3px solid @accent_color;
}}

/* Libadwaita TabBar, Popovers, Menus, Toasts & Banners */
tabbar tab {{
    background-color: @headerbar_bg_color;
    color: @theme_fg_secondary;
    border: 1px solid @theme_border_color;
    border-bottom: none;
    padding: 6px 12px;
}}

tabbar tab:checked, tabbar tab:selected {{
    background-color: @view_bg_color;
    color: @view_fg_color;
    border-top: 2px solid @accent_color;
}}

popover > contents, popover.menu > contents, menu {{
    background-color: @popover_bg_color;
    border: 1px solid @theme_edge_highlight;
    border-radius: 8px;
    color: @popover_fg_color;
    padding: 4px;
}}

modelbutton, menuitem {{
    border-left: 2px solid transparent;
}}

modelbutton:dir(rtl), menuitem:dir(rtl) {{
    border-left: none;
    border-right: 2px solid transparent;
}}

modelbutton:hover, menuitem:hover {{
    background-color: @theme_view_active;
    color: @popover_fg_color;
    border-left: 2px solid @accent_color;
}}

modelbutton:hover:dir(rtl), menuitem:hover:dir(rtl) {{
    border-left: none;
    border-right: 2px solid @accent_color;
}}

modelbutton:disabled, menuitem:disabled {{
    color: @theme_fg_disabled;
    opacity: 0.65;
}}

toast {{
    background-color: @popover_bg_color;
    border: 1px solid @accent_color;
    border-radius: 6px;
    color: @popover_fg_color;
    padding: 8px 14px;
}}

banner > revealer > widget {{
    background-color: @theme_view_active;
    border-bottom: 1px solid @accent_color;
    color: @window_fg_color;
    padding: 6px 12px;
}}

actionbar > revealer > box, searchbar > revealer > box {{
    background-color: @headerbar_bg_color;
    border-color: @theme_border_color;
    color: @window_fg_color;
}}

spinbutton, dropdown > button {{
    background-color: @card_bg_color;
    border: 1px solid @theme_border_color;
    border-radius: 6px;
    color: @card_fg_color;
}}

spinbutton:focus-within, dropdown > button:focus {{
    border-color: @accent_color;
    outline: 1px solid @accent_color;
}}

spinbutton:disabled, dropdown > button:disabled {{
    opacity: 0.55;
    color: @theme_fg_disabled;
}}

/* Tooltips */
tooltip {{
    background-color: @popover_bg_color;
    border: 1px solid @theme_border_strong;
    border-radius: 4px;
    color: @popover_fg_color;
    padding: 4px 8px;
}}
{version_specific}"""


def gtk_index_theme(variant: str = "standard", version: str = "21.0.0") -> str:
    name = "NoxForgeObsidian" if variant == "obsidian" else "NoxForge"
    comment = (
        "NoxForge Obsidian OLED True-Black theme"
        if variant == "obsidian"
        else "NoxForge Graphite and Electric Lime theme"
    )
    return f"""# @noxforge-version: {version}
[Desktop Entry]
Type=X-GNOME-Metatheme
Name={name}
Comment={comment}
Encoding=UTF-8

[X-GNOME-Metatheme]
GtkTheme={name}
MetacityTheme={name}
IconTheme=NoxForge
CursorTheme=NoxForge-Cursors
ButtonLayout=close,minimize,maximize:
"""
