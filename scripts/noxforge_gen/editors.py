"""Editor and syntax-highlighting theme generators (Kate, VS Code, Neovim, Helix, Zed)."""

from __future__ import annotations

import json


def kate_syntax_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    syntax = tokens["syntax"][variant]
    colors = tokens["colors"]
    obsidian_colors = tokens["variants"]["obsidian"]
    version = str(tokens.get("version", "21.0.0"))
    bg = obsidian_colors["background"] if variant == "obsidian" else colors["background"]
    surface = obsidian_colors["surface"] if variant == "obsidian" else colors["surface"]
    surface_sunken = obsidian_colors["surfaceSunken"] if variant == "obsidian" else colors["surfaceSunken"]
    surface_raised = obsidian_colors["surfaceRaised"] if variant == "obsidian" else colors["surfaceRaised"]
    surface_selected = obsidian_colors["surfaceSelected"] if variant == "obsidian" else colors["surfaceSelected"]
    name = "NoxForgeObsidian" if variant == "obsidian" else "NoxForge"

    theme_data = {
        "metadata": {
            "name": name,
            "revision": 1,
            "version": version,
        },
        "editor-colors": {
            "BackgroundColor": bg,
            "CodeFolding": colors["border"],
            "CurrentLine": surface,
            "CurrentLineNumber": colors["accent"],
            "IconBorder": surface_sunken,
            "IndentationLine": colors["border"],
            "LineNumbers": colors["textDisabled"],
            "MarkBookmark": colors["detailCyan"],
            "MarkBreakpointActive": colors["negative"],
            "MarkBreakpointDisabled": colors["textDisabled"],
            "MarkBreakpointReached": colors["neutral"],
            "MarkError": colors["negative"],
            "MarkExecution": colors["detailCyan"],
            "MarkWarning": colors["neutral"],
            "ModifiedLines": colors["neutral"],
            "ReplaceHighlight": colors["accentSoft"],
            "SavedLines": colors["accent"],
            "SearchHighlight": surface_selected,
            "Separator": colors["border"],
            "SpellingMistakeLine": colors["negative"],
            "TabMarker": colors["outlineMuted"],
            "TemplateBackground": surface_raised,
            "TemplateFocusedEditablePlaceholder": colors["accentSoft"],
            "TemplateReadOnlyPlaceholder": surface_sunken,
            "TextSelection": surface_selected,
            "WordWrapMarker": colors["border"],
        },
        "text-styles": {
            "Alert": {"bold": True, "selected-text-color": syntax["error"], "text-color": syntax["error"]},
            "Annotation": {"selected-text-color": syntax["type"], "text-color": syntax["type"]},
            "Attribute": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "BaseN": {"selected-text-color": syntax["number"], "text-color": syntax["number"]},
            "BuiltIn": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "Char": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "Comment": {"italic": True, "selected-text-color": syntax["comment"], "text-color": syntax["comment"]},
            "CommentVar": {"selected-text-color": colors["textSecondary"], "text-color": colors["textSecondary"]},
            "Constant": {"bold": True, "selected-text-color": syntax["number"], "text-color": syntax["number"]},
            "ControlFlow": {"bold": True, "selected-text-color": syntax["keyword"], "text-color": syntax["keyword"]},
            "DataType": {"selected-text-color": syntax["type"], "text-color": syntax["type"]},
            "DecVal": {"selected-text-color": syntax["number"], "text-color": syntax["number"]},
            "Documentation": {"selected-text-color": colors["textSecondary"], "text-color": colors["textSecondary"]},
            "Error": {"selected-text-color": syntax["error"], "text-color": syntax["error"], "underline": True},
            "Extension": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "Float": {"selected-text-color": syntax["number"], "text-color": syntax["number"]},
            "Function": {"selected-text-color": syntax["function"], "text-color": syntax["function"]},
            "Import": {"selected-text-color": syntax["keyword"], "text-color": syntax["keyword"]},
            "Information": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "Keyword": {"bold": True, "selected-text-color": syntax["keyword"], "text-color": syntax["keyword"]},
            "Normal": {"selected-text-color": syntax["function"], "text-color": syntax["function"]},
            "Operator": {"selected-text-color": syntax["operator"], "text-color": syntax["operator"]},
            "Others": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "Preprocessor": {"selected-text-color": syntax["type"], "text-color": syntax["type"]},
            "RegionMarker": {"selected-text-color": colors["textSecondary"], "text-color": colors["textSecondary"]},
            "SpecialChar": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "SpecialString": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "String": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "Variable": {"selected-text-color": syntax["variable"], "text-color": syntax["variable"]},
            "VerbatimString": {"selected-text-color": syntax["string"], "text-color": syntax["string"]},
            "Warning": {"selected-text-color": syntax["number"], "text-color": syntax["number"]},
        },
    }
    return json.dumps(theme_data, indent=2) + "\n"


def vscode_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    syntax = tokens["syntax"][variant]
    colors = tokens["colors"]
    obsidian_colors = tokens.get("colorsObsidian", tokens["variants"]["obsidian"])
    is_obsidian = variant == "obsidian"
    bg = obsidian_colors["background"] if is_obsidian else colors["background"]
    surface = obsidian_colors["surface"] if is_obsidian else colors["surface"]
    surface_sunken = obsidian_colors["surfaceSunken"] if is_obsidian else colors["surfaceSunken"]
    surface_raised = obsidian_colors["surfaceRaised"] if is_obsidian else colors["surfaceRaised"]
    surface_overlay = obsidian_colors["surfaceOverlay"] if is_obsidian else colors["surfaceOverlay"]
    surface_hover = obsidian_colors["surfaceHover"] if is_obsidian else colors["surfaceHover"]
    surface_selected = obsidian_colors["surfaceSelected"] if is_obsidian else colors["surfaceSelected"]
    accent_ink = obsidian_colors["accentInk"] if is_obsidian else colors["accentInk"]
    name = "NoxForge Obsidian" if is_obsidian else "NoxForge Dark"
    version = str(tokens.get("version", "21.0.0"))

    theme_data = {
        "name": name,
        "type": "dark",
        "version": version,
        "semanticHighlighting": True,
        "colors": {
            "focusBorder": colors["accent"],
            "foreground": colors["textPrimary"],
            "disabledForeground": colors["textDisabled"],
            "widget.border": colors["borderStrong"],
            "selection.background": surface_selected,
            "descriptionForeground": colors["textSecondary"],
            "errorForeground": colors["negative"],
            "icon.foreground": colors["textSecondary"],
            "editor.background": bg,
            "editor.foreground": colors["textPrimary"],
            "editor.lineHighlightBackground": surface,
            "editor.selectionBackground": surface_selected,
            "editor.inactiveSelectionBackground": surface_raised,
            "editor.findMatchBackground": colors["accentSoft"],
            "editor.findMatchBorder": colors["accent"],
            "editor.findMatchHighlightBackground": surface_selected,
            "editor.wordHighlightBackground": surface_raised,
            "editorCursor.foreground": colors["accent"],
            "editorWhitespace.foreground": colors["outlineMuted"],
            "editorIndentGuide.background1": colors["border"],
            "editorIndentGuide.activeBackground1": colors["borderStrong"],
            "editorLineNumber.foreground": colors["textDisabled"],
            "editorLineNumber.activeForeground": colors["accent"],
            "editorBracketMatch.background": colors["accentSoft"],
            "editorBracketMatch.border": colors["accent"],
            "editorError.foreground": colors["negative"],
            "editorWarning.foreground": colors["neutral"],
            "editorInfo.foreground": colors["detailCyan"],
            "editorGutter.addedBackground": colors["accent"],
            "editorGutter.modifiedBackground": colors["detailCyan"],
            "editorGutter.deletedBackground": colors["negative"],
            "editorWidget.background": surface_overlay,
            "editorWidget.border": colors["edgeHighlight"],
            "editorSuggestWidget.background": surface_overlay,
            "editorSuggestWidget.border": colors["borderStrong"],
            "editorSuggestWidget.selectedBackground": surface_selected,
            "editorSuggestWidget.highlightForeground": colors["accent"],
            "editorHoverWidget.background": surface_overlay,
            "editorHoverWidget.border": colors["edgeHighlight"],
            "peekView.border": colors["accent"],
            "peekViewEditor.background": surface_sunken,
            "peekViewResult.background": surface,
            "peekViewResult.selectionBackground": surface_selected,
            "peekViewTitle.background": surface_raised,
            "diffEditor.insertedTextBackground": "#192D1E80",
            "diffEditor.removedTextBackground": "#3A151B80",
            "sideBar.background": surface_sunken,
            "sideBar.foreground": colors["textSecondary"],
            "sideBar.border": colors["border"],
            "sideBarTitle.foreground": colors["textPrimary"],
            "sideBarSectionHeader.background": surface,
            "sideBarSectionHeader.foreground": colors["textPrimary"],
            "activityBar.background": bg,
            "activityBar.foreground": colors["accent"],
            "activityBar.inactiveForeground": colors["textDisabled"],
            "activityBar.border": colors["border"],
            "activityBarBadge.background": colors["accent"],
            "activityBarBadge.foreground": accent_ink,
            "badge.background": colors["accent"],
            "badge.foreground": accent_ink,
            "list.activeSelectionBackground": surface_selected,
            "list.activeSelectionForeground": colors["textPrimary"],
            "list.inactiveSelectionBackground": surface_raised,
            "list.hoverBackground": surface_hover,
            "list.focusOutline": colors["accent"],
            "list.highlightForeground": colors["accent"],
            "panel.background": surface_sunken,
            "panel.border": colors["border"],
            "panelTitle.activeBorder": colors["accent"],
            "panelTitle.activeForeground": colors["textPrimary"],
            "panelTitle.inactiveForeground": colors["textSecondary"],
            "breadcrumb.background": bg,
            "breadcrumb.foreground": colors["textSecondary"],
            "breadcrumb.focusForeground": colors["textPrimary"],
            "breadcrumb.activeSelectionForeground": colors["accent"],
            "notifications.background": surface_overlay,
            "notifications.border": colors["edgeHighlight"],
            "notificationCenterHeader.background": surface_raised,
            "progressBar.background": colors["accent"],
            "scrollbarSlider.background": "#2F414B88",
            "scrollbarSlider.hoverBackground": "#455A64BB",
            "scrollbarSlider.activeBackground": colors["accent"],
            "gitDecoration.addedResourceForeground": colors["accent"],
            "gitDecoration.modifiedResourceForeground": colors["detailCyan"],
            "gitDecoration.deletedResourceForeground": colors["negative"],
            "gitDecoration.untrackedResourceForeground": colors["detailViolet"],
            "gitDecoration.conflictingResourceForeground": colors["neutral"],
            "statusBar.background": surface_sunken,
            "statusBar.foreground": colors["textSecondary"],
            "statusBar.border": colors["border"],
            "statusBar.debuggingBackground": colors["detailViolet"],
            "statusBar.debuggingForeground": accent_ink,
            "statusBarItem.prominentBackground": colors["accent"],
            "statusBarItem.prominentForeground": accent_ink,
            "titleBar.activeBackground": surface_sunken,
            "titleBar.activeForeground": colors["textPrimary"],
            "titleBar.inactiveBackground": bg,
            "titleBar.inactiveForeground": colors["textDisabled"],
            "titleBar.border": colors["border"],
            "tab.activeBackground": surface,
            "tab.activeForeground": colors["textPrimary"],
            "tab.activeBorderTop": colors["accent"],
            "tab.inactiveBackground": surface_sunken,
            "tab.inactiveForeground": colors["textSecondary"],
            "tab.border": colors["border"],
            "input.background": surface_sunken,
            "input.foreground": colors["textPrimary"],
            "input.border": colors["border"],
            "inputOption.activeBorder": colors["accent"],
            "dropdown.background": surface_raised,
            "dropdown.foreground": colors["textPrimary"],
            "dropdown.border": colors["border"],
            "button.background": colors["accent"],
            "button.foreground": accent_ink,
            "button.hoverBackground": colors["accentPressed"],
            "button.secondaryBackground": surface_raised,
            "button.secondaryForeground": colors["textPrimary"],
            "button.secondaryHoverBackground": surface_hover,
            "terminal.background": bg,
            "terminal.foreground": colors["textPrimary"],
            "terminalCursor.foreground": colors["accent"],
            "terminal.ansiBlack": tokens["terminal"]["ansi"]["black"]["normal"],
            "terminal.ansiRed": tokens["terminal"]["ansi"]["red"]["normal"],
            "terminal.ansiGreen": tokens["terminal"]["ansi"]["green"]["normal"],
            "terminal.ansiYellow": tokens["terminal"]["ansi"]["yellow"]["normal"],
            "terminal.ansiBlue": tokens["terminal"]["ansi"]["blue"]["normal"],
            "terminal.ansiMagenta": tokens["terminal"]["ansi"]["magenta"]["normal"],
            "terminal.ansiCyan": tokens["terminal"]["ansi"]["cyan"]["normal"],
            "terminal.ansiWhite": tokens["terminal"]["ansi"]["white"]["normal"],
            "terminal.ansiBrightBlack": tokens["terminal"]["ansi"]["black"]["faint"],
            "terminal.ansiBrightRed": tokens["terminal"]["ansi"]["red"]["faint"],
            "terminal.ansiBrightGreen": tokens["terminal"]["ansi"]["green"]["faint"],
            "terminal.ansiBrightYellow": tokens["terminal"]["ansi"]["yellow"]["faint"],
            "terminal.ansiBrightBlue": tokens["terminal"]["ansi"]["blue"]["faint"],
            "terminal.ansiBrightMagenta": tokens["terminal"]["ansi"]["magenta"]["faint"],
            "terminal.ansiBrightCyan": tokens["terminal"]["ansi"]["cyan"]["faint"],
            "terminal.ansiBrightWhite": tokens["terminal"]["ansi"]["white"]["intense"],
        },
        "semanticTokenColors": {
            "namespace": colors["detailViolet"],
            "type": syntax["type"],
            "class": syntax["type"],
            "enum": syntax["type"],
            "interface": colors["detailCyan"],
            "struct": syntax["type"],
            "typeParameter": colors["detailViolet"],
            "parameter": syntax["variable"],
            "variable": syntax["variable"],
            "variable.readonly": syntax["number"],
            "property": colors["textPrimary"],
            "enumMember": syntax["number"],
            "function": syntax["function"],
            "method": syntax["function"],
            "macro": colors["accent"],
            "decorator": colors["detailViolet"],
            "keyword": {"foreground": syntax["keyword"], "bold": True},
            "comment": {"foreground": syntax["comment"], "italic": True},
            "string": syntax["string"],
            "number": syntax["number"],
            "operator": syntax["operator"],
        },
        "tokenColors": [
            {
                "scope": ["comment", "punctuation.definition.comment"],
                "settings": {
                    "foreground": syntax["comment"],
                    "fontStyle": "italic",
                },
            },
            {
                "scope": ["keyword", "storage.type", "storage.modifier", "keyword.control"],
                "settings": {
                    "foreground": syntax["keyword"],
                    "fontStyle": "bold",
                },
            },
            {
                "scope": ["string", "punctuation.definition.string"],
                "settings": {
                    "foreground": syntax["string"],
                },
            },
            {
                "scope": ["entity.name.function", "support.function", "meta.function-call"],
                "settings": {
                    "foreground": syntax["function"],
                },
            },
            {
                "scope": ["entity.name.type", "entity.name.class", "support.type", "support.class"],
                "settings": {
                    "foreground": syntax["type"],
                },
            },
            {
                "scope": ["constant.numeric", "constant.language"],
                "settings": {
                    "foreground": syntax["number"],
                },
            },
            {
                "scope": ["keyword.operator", "punctuation.separator"],
                "settings": {
                    "foreground": syntax["operator"],
                },
            },
            {
                "scope": ["variable", "entity.name.variable"],
                "settings": {
                    "foreground": syntax["variable"],
                },
            },
            {
                "scope": ["entity.name.tag", "support.type.property-name"],
                "settings": {
                    "foreground": colors["detailCyan"],
                },
            },
            {
                "scope": ["entity.other.attribute-name"],
                "settings": {
                    "foreground": colors["detailViolet"],
                },
            },
            {
                "scope": ["markup.heading"],
                "settings": {
                    "foreground": colors["accent"],
                    "fontStyle": "bold",
                },
            },
            {
                "scope": ["invalid", "invalid.illegal"],
                "settings": {
                    "foreground": syntax["error"],
                },
            },
        ],
    }
    return json.dumps(theme_data, indent=2) + "\n"


def vscode_package_json(tokens: dict[str, object]) -> str:
    version = tokens["version"]
    assert isinstance(version, str)
    manifest = {
        "name": "noxforge-theme",
        "displayName": "NoxForge Theme",
        "description": "NoxForge Graphite, Electric Lime and Obsidian True-Black theme for VS Code and Cursor.",
        "version": version,
        "publisher": "loofiboss",
        "engines": {
            "vscode": "^1.74.0",
        },
        "categories": [
            "Themes",
        ],
        "contributes": {
            "themes": [
                {
                    "label": "NoxForge Dark",
                    "uiTheme": "vs-dark",
                    "path": "./themes/noxforge-dark-color-theme.json",
                },
                {
                    "label": "NoxForge Obsidian",
                    "uiTheme": "vs-dark",
                    "path": "./themes/noxforge-obsidian-color-theme.json",
                },
            ],
        },
    }
    return json.dumps(manifest, indent=2) + "\n"


def neovim_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    colors = (
        tokens["colorsObsidian"]
        if variant == "obsidian" and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    version = str(tokens.get("version", "21.0.0"))
    bg = tokens["terminal"]["backgrounds"][variant]["background"]
    fg = colors["textPrimary"]
    fg_sec = colors["textSecondary"]
    fg_dis = colors["textDisabled"]
    accent = colors["accent"]
    accent_pressed = colors["accentPressed"]
    accent_soft = colors["accentSoft"]
    surface = colors["surface"]
    sunken = colors["surfaceSunken"]
    raised = colors["surfaceRaised"]
    overlay = colors["surfaceOverlay"]
    hover = colors["surfaceHover"]
    selected = colors["surfaceSelected"]
    border = colors["border"]
    border_strong = colors["borderStrong"]
    cyan = colors["detailCyan"]
    violet = colors["detailViolet"]
    negative = colors["negative"]
    warning = colors["neutral"]
    syntax = tokens["syntax"][variant]
    colors_name = "noxforge_obsidian" if variant == "obsidian" else "noxforge"

    return f"""-- SPDX-License-Identifier: MIT
-- @noxforge-version: {version}
-- Generated by scripts/generate_design_system.py for NoxForge {variant.capitalize()} Neovim.
vim.cmd("highlight clear")
if vim.fn.exists("syntax_on") == 1 then
  vim.cmd("syntax reset")
end

vim.g.colors_name = "{colors_name}"

local colors = {{
  bg = "{bg}",
  sunken = "{sunken}",
  surface = "{surface}",
  raised = "{raised}",
  overlay = "{overlay}",
  hover = "{hover}",
  selected = "{selected}",
  border = "{border}",
  border_strong = "{border_strong}",
  fg = "{fg}",
  fg_sec = "{fg_sec}",
  fg_dis = "{fg_dis}",
  accent = "{accent}",
  accent_pressed = "{accent_pressed}",
  accent_soft = "{accent_soft}",
  cyan = "{cyan}",
  violet = "{violet}",
  negative = "{negative}",
  warning = "{warning}",
  keyword = "{syntax['keyword']}",
  func = "{syntax['function']}",
  str = "{syntax['string']}",
  type = "{syntax['type']}",
  num = "{syntax['number']}",
  comment = "{syntax['comment']}",
  op = "{syntax['operator']}",
  var = "{syntax['variable']}",
}}

local highlights = {{
  -- Core UI & Chrome
  Normal = {{ fg = colors.fg, bg = colors.bg }},
  NormalNC = {{ fg = colors.fg_sec, bg = colors.bg }},
  NormalFloat = {{ fg = colors.fg, bg = colors.overlay }},
  FloatBorder = {{ fg = colors.border_strong, bg = colors.overlay }},
  FloatTitle = {{ fg = colors.accent, bg = colors.overlay, bold = true }},
  ColorColumn = {{ bg = colors.sunken }},
  Conceal = {{ fg = colors.fg_dis }},
  Cursor = {{ fg = colors.bg, bg = colors.accent }},
  lCursor = {{ fg = colors.bg, bg = colors.accent }},
  CursorIM = {{ fg = colors.bg, bg = colors.accent }},
  CursorLine = {{ bg = colors.sunken }},
  CursorColumn = {{ bg = colors.sunken }},
  Directory = {{ fg = colors.cyan, bold = true }},
  EndOfBuffer = {{ fg = colors.border }},
  Folded = {{ fg = colors.fg_sec, bg = colors.surface }},
  FoldColumn = {{ fg = colors.fg_dis, bg = colors.bg }},
  SignColumn = {{ fg = colors.fg_dis, bg = colors.bg }},
  LineNr = {{ fg = colors.fg_dis }},
  LineNrAbove = {{ fg = colors.fg_dis }},
  LineNrBelow = {{ fg = colors.fg_dis }},
  CursorLineNr = {{ fg = colors.accent, bold = true }},
  VertSplit = {{ fg = colors.border, bg = colors.bg }},
  WinSeparator = {{ fg = colors.border, bg = colors.bg }},
  WinBar = {{ fg = colors.fg, bg = colors.sunken, bold = true }},
  WinBarNC = {{ fg = colors.fg_sec, bg = colors.sunken }},
  StatusLine = {{ fg = colors.fg, bg = colors.surface }},
  StatusLineNC = {{ fg = colors.fg_sec, bg = colors.sunken }},
  TabLine = {{ fg = colors.fg_sec, bg = colors.sunken }},
  TabLineFill = {{ bg = colors.bg }},
  TabLineSel = {{ fg = colors.fg, bg = colors.raised, bold = true }},
  Pmenu = {{ fg = colors.fg, bg = colors.overlay }},
  PmenuSel = {{ fg = colors.fg, bg = colors.selected, bold = true }},
  PmenuKind = {{ fg = colors.cyan, bg = colors.overlay }},
  PmenuExtra = {{ fg = colors.fg_sec, bg = colors.overlay }},
  PmenuSbar = {{ bg = colors.sunken }},
  PmenuThumb = {{ bg = colors.border_strong }},
  Visual = {{ bg = colors.selected }},
  VisualNOS = {{ bg = colors.accent_soft }},
  Search = {{ fg = colors.bg, bg = colors.accent }},
  IncSearch = {{ fg = colors.bg, bg = colors.accent_pressed, bold = true }},
  CurSearch = {{ fg = colors.bg, bg = colors.accent, bold = true }},
  Substitute = {{ fg = colors.bg, bg = colors.warning }},
  MatchParen = {{ fg = colors.accent, bg = colors.accent_soft, underline = true, bold = true }},
  NonText = {{ fg = colors.border }},
  Whitespace = {{ fg = colors.border }},
  SpecialKey = {{ fg = colors.border_strong }},
  Title = {{ fg = colors.accent, bold = true }},
  Question = {{ fg = colors.cyan }},
  MoreMsg = {{ fg = colors.accent }},
  ModeMsg = {{ fg = colors.fg, bold = true }},
  ErrorMsg = {{ fg = colors.negative, bold = true }},
  WarningMsg = {{ fg = colors.warning, bold = true }},
  QuickFixLine = {{ bg = colors.selected, bold = true }},
  DiffAdd = {{ bg = colors.accent_soft }},
  DiffChange = {{ bg = colors.raised }},
  DiffDelete = {{ fg = colors.negative, bg = colors.sunken }},
  DiffText = {{ fg = colors.cyan, bg = colors.selected, bold = true }},

  -- Classic Vim Syntax
  Comment = {{ fg = colors.comment, italic = true }},
  Constant = {{ fg = colors.num }},
  String = {{ fg = colors.str }},
  Character = {{ fg = colors.str }},
  Number = {{ fg = colors.num }},
  Boolean = {{ fg = colors.accent, bold = true }},
  Float = {{ fg = colors.num }},
  Identifier = {{ fg = colors.var }},
  Function = {{ fg = colors.func }},
  Statement = {{ fg = colors.keyword, bold = true }},
  Conditional = {{ fg = colors.keyword, bold = true }},
  Repeat = {{ fg = colors.keyword, bold = true }},
  Label = {{ fg = colors.keyword }},
  Operator = {{ fg = colors.op }},
  Keyword = {{ fg = colors.keyword, bold = true }},
  Exception = {{ fg = colors.negative, bold = true }},
  PreProc = {{ fg = colors.violet }},
  Include = {{ fg = colors.violet }},
  Define = {{ fg = colors.violet }},
  Macro = {{ fg = colors.accent }},
  PreCondit = {{ fg = colors.violet }},
  Type = {{ fg = colors.type }},
  StorageClass = {{ fg = colors.keyword }},
  Structure = {{ fg = colors.type }},
  Typedef = {{ fg = colors.type }},
  Special = {{ fg = colors.cyan }},
  SpecialChar = {{ fg = colors.cyan }},
  Tag = {{ fg = colors.cyan }},
  Delimiter = {{ fg = colors.fg_sec }},
  SpecialComment = {{ fg = colors.fg_sec, italic = true }},
  Debug = {{ fg = colors.warning }},
  Underlined = {{ underline = true }},
  Ignore = {{ fg = colors.fg_dis }},
  Error = {{ fg = colors.negative, bold = true }},
  Todo = {{ fg = colors.bg, bg = colors.accent, bold = true }},

  -- Treesitter Highlights
  ["@comment"] = {{ fg = colors.comment, italic = true }},
  ["@comment.documentation"] = {{ fg = colors.fg_sec, italic = true }},
  ["@comment.error"] = {{ fg = colors.negative, bold = true }},
  ["@comment.warning"] = {{ fg = colors.warning, bold = true }},
  ["@comment.todo"] = {{ fg = colors.bg, bg = colors.accent, bold = true }},
  ["@constant"] = {{ fg = colors.num }},
  ["@constant.builtin"] = {{ fg = colors.accent, bold = true }},
  ["@constant.macro"] = {{ fg = colors.violet }},
  ["@string"] = {{ fg = colors.str }},
  ["@string.escape"] = {{ fg = colors.cyan }},
  ["@string.regexp"] = {{ fg = colors.warning }},
  ["@string.special"] = {{ fg = colors.cyan }},
  ["@character"] = {{ fg = colors.str }},
  ["@number"] = {{ fg = colors.num }},
  ["@number.float"] = {{ fg = colors.num }},
  ["@boolean"] = {{ fg = colors.accent, bold = true }},
  ["@variable"] = {{ fg = colors.var }},
  ["@variable.builtin"] = {{ fg = colors.accent }},
  ["@variable.parameter"] = {{ fg = colors.fg }},
  ["@variable.member"] = {{ fg = colors.fg }},
  ["@property"] = {{ fg = colors.fg }},
  ["@function"] = {{ fg = colors.func }},
  ["@function.builtin"] = {{ fg = colors.cyan }},
  ["@function.call"] = {{ fg = colors.func }},
  ["@function.macro"] = {{ fg = colors.accent }},
  ["@function.method"] = {{ fg = colors.func }},
  ["@function.method.call"] = {{ fg = colors.func }},
  ["@constructor"] = {{ fg = colors.type }},
  ["@keyword"] = {{ fg = colors.keyword, bold = true }},
  ["@keyword.function"] = {{ fg = colors.keyword, bold = true }},
  ["@keyword.operator"] = {{ fg = colors.op }},
  ["@keyword.return"] = {{ fg = colors.keyword, bold = true }},
  ["@keyword.import"] = {{ fg = colors.violet }},
  ["@keyword.conditional"] = {{ fg = colors.keyword, bold = true }},
  ["@keyword.repeat"] = {{ fg = colors.keyword, bold = true }},
  ["@keyword.exception"] = {{ fg = colors.negative, bold = true }},
  ["@operator"] = {{ fg = colors.op }},
  ["@punctuation.bracket"] = {{ fg = colors.fg_sec }},
  ["@punctuation.delimiter"] = {{ fg = colors.fg_sec }},
  ["@punctuation.special"] = {{ fg = colors.cyan }},
  ["@type"] = {{ fg = colors.type }},
  ["@type.builtin"] = {{ fg = colors.type }},
  ["@type.definition"] = {{ fg = colors.type, bold = true }},
  ["@attribute"] = {{ fg = colors.violet }},
  ["@module"] = {{ fg = colors.violet }},
  ["@label"] = {{ fg = colors.cyan }},
  ["@tag"] = {{ fg = colors.cyan }},
  ["@tag.attribute"] = {{ fg = colors.violet }},
  ["@tag.delimiter"] = {{ fg = colors.fg_sec }},
  ["@markup.heading"] = {{ fg = colors.accent, bold = true }},
  ["@markup.strong"] = {{ bold = true }},
  ["@markup.italic"] = {{ italic = true }},
  ["@markup.raw"] = {{ fg = colors.str }},
  ["@markup.link"] = {{ fg = colors.cyan, underline = true }},
  ["@markup.list"] = {{ fg = colors.accent }},
  ["@diff.plus"] = {{ fg = colors.accent }},
  ["@diff.minus"] = {{ fg = colors.negative }},
  ["@diff.delta"] = {{ fg = colors.cyan }},

  -- LSP & Diagnostics
  DiagnosticError = {{ fg = colors.negative }},
  DiagnosticWarn = {{ fg = colors.warning }},
  DiagnosticInfo = {{ fg = colors.cyan }},
  DiagnosticHint = {{ fg = colors.accent }},
  DiagnosticOk = {{ fg = colors.accent }},
  DiagnosticUnderlineError = {{ sp = colors.negative, undercurl = true }},
  DiagnosticUnderlineWarn = {{ sp = colors.warning, undercurl = true }},
  DiagnosticUnderlineInfo = {{ sp = colors.cyan, undercurl = true }},
  DiagnosticUnderlineHint = {{ sp = colors.accent, undercurl = true }},
  DiagnosticVirtualTextError = {{ fg = colors.negative, bg = colors.sunken }},
  DiagnosticVirtualTextWarn = {{ fg = colors.warning, bg = colors.sunken }},
  DiagnosticVirtualTextInfo = {{ fg = colors.cyan, bg = colors.sunken }},
  DiagnosticVirtualTextHint = {{ fg = colors.accent, bg = colors.sunken }},
  LspReferenceText = {{ bg = colors.raised }},
  LspReferenceRead = {{ bg = colors.raised }},
  LspReferenceWrite = {{ bg = colors.selected }},
  LspInlayHint = {{ fg = colors.fg_dis, bg = colors.sunken, italic = true }},
  LspSignatureActiveParameter = {{ fg = colors.accent, bold = true }},
  ["@lsp.type.class"] = {{ link = "@type" }},
  ["@lsp.type.decorator"] = {{ link = "@attribute" }},
  ["@lsp.type.enum"] = {{ link = "@type" }},
  ["@lsp.type.enumMember"] = {{ link = "@constant" }},
  ["@lsp.type.function"] = {{ link = "@function" }},
  ["@lsp.type.interface"] = {{ fg = colors.cyan }},
  ["@lsp.type.macro"] = {{ link = "@function.macro" }},
  ["@lsp.type.method"] = {{ link = "@function.method" }},
  ["@lsp.type.namespace"] = {{ link = "@module" }},
  ["@lsp.type.parameter"] = {{ link = "@variable.parameter" }},
  ["@lsp.type.property"] = {{ link = "@property" }},
  ["@lsp.type.struct"] = {{ link = "@type" }},
  ["@lsp.type.type"] = {{ link = "@type" }},
  ["@lsp.type.variable"] = {{ link = "@variable" }},

  -- Telescope
  TelescopeNormal = {{ fg = colors.fg, bg = colors.surface }},
  TelescopeBorder = {{ fg = colors.border_strong, bg = colors.surface }},
  TelescopePromptNormal = {{ fg = colors.fg, bg = colors.sunken }},
  TelescopePromptBorder = {{ fg = colors.accent, bg = colors.sunken }},
  TelescopePromptTitle = {{ fg = colors.bg, bg = colors.accent, bold = true }},
  TelescopePreviewTitle = {{ fg = colors.bg, bg = colors.cyan, bold = true }},
  TelescopeResultsTitle = {{ fg = colors.fg, bg = colors.raised, bold = true }},
  TelescopeSelection = {{ fg = colors.fg, bg = colors.selected, bold = true }},
  TelescopeSelectionCaret = {{ fg = colors.accent, bg = colors.selected }},
  TelescopeMatching = {{ fg = colors.accent, bold = true }},

  -- GitSigns
  GitSignsAdd = {{ fg = colors.accent }},
  GitSignsChange = {{ fg = colors.cyan }},
  GitSignsDelete = {{ fg = colors.negative }},
  GitSignsCurrentLineBlame = {{ fg = colors.fg_dis, italic = true }},

  -- Neo-tree
  NeoTreeNormal = {{ fg = colors.fg, bg = colors.sunken }},
  NeoTreeNormalNC = {{ fg = colors.fg_sec, bg = colors.sunken }},
  NeoTreeBorder = {{ fg = colors.border, bg = colors.sunken }},
  NeoTreeDirectoryName = {{ fg = colors.fg }},
  NeoTreeDirectoryIcon = {{ fg = colors.accent }},
  NeoTreeRootName = {{ fg = colors.accent, bold = true }},
  NeoTreeFileNameOpened = {{ fg = colors.cyan }},
  NeoTreeGitAdded = {{ fg = colors.accent }},
  NeoTreeGitModified = {{ fg = colors.cyan }},
  NeoTreeGitDeleted = {{ fg = colors.negative }},
  NeoTreeGitUntracked = {{ fg = colors.violet }},

  -- nvim-cmp
  CmpItemAbbr = {{ fg = colors.fg }},
  CmpItemAbbrDeprecated = {{ fg = colors.fg_dis, strikethrough = true }},
  CmpItemAbbrMatch = {{ fg = colors.accent, bold = true }},
  CmpItemAbbrMatchFuzzy = {{ fg = colors.accent, bold = true }},
  CmpItemMenu = {{ fg = colors.fg_sec }},
  CmpItemKindFunction = {{ fg = colors.func }},
  CmpItemKindMethod = {{ fg = colors.func }},
  CmpItemKindVariable = {{ fg = colors.var }},
  CmpItemKindKeyword = {{ fg = colors.keyword }},
  CmpItemKindClass = {{ fg = colors.type }},
  CmpItemKindInterface = {{ fg = colors.cyan }},
  CmpItemKindModule = {{ fg = colors.violet }},
  CmpItemKindProperty = {{ fg = colors.fg }},
  CmpItemKindSnippet = {{ fg = colors.accent }},

  -- WhichKey & IndentBlankline
  WhichKey = {{ fg = colors.accent, bold = true }},
  WhichKeyGroup = {{ fg = colors.cyan }},
  WhichKeyDesc = {{ fg = colors.fg }},
  WhichKeySeparator = {{ fg = colors.fg_dis }},
  WhichKeyFloat = {{ bg = colors.overlay }},
  IblIndent = {{ fg = colors.border }},
  IblScope = {{ fg = colors.accent }},
}}

for group, opts in pairs(highlights) do
  vim.api.nvim_set_hl(0, group, opts)
end

-- Lualine theme table export
vim.g.noxforge_lualine = {{
  normal = {{
    a = {{ fg = colors.bg, bg = colors.accent, gui = "bold" }},
    b = {{ fg = colors.fg, bg = colors.raised }},
    c = {{ fg = colors.fg_sec, bg = colors.surface }},
  }},
  insert = {{ a = {{ fg = colors.bg, bg = colors.cyan, gui = "bold" }} }},
  visual = {{ a = {{ fg = colors.bg, bg = colors.violet, gui = "bold" }} }},
  replace = {{ a = {{ fg = colors.bg, bg = colors.negative, gui = "bold" }} }},
  command = {{ a = {{ fg = colors.bg, bg = colors.warning, gui = "bold" }} }},
  inactive = {{
    a = {{ fg = colors.fg_dis, bg = colors.sunken }},
    b = {{ fg = colors.fg_dis, bg = colors.sunken }},
    c = {{ fg = colors.fg_dis, bg = colors.sunken }},
  }},
}}
"""


def helix_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    colors = (
        tokens["colorsObsidian"]
        if variant == "obsidian" and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    version = str(tokens.get("version", "21.0.0"))
    bg = tokens["terminal"]["backgrounds"][variant]["background"]
    fg = colors["textPrimary"]
    fg_sec = colors["textSecondary"]
    fg_dis = colors["textDisabled"]
    accent = colors["accent"]
    accent_soft = colors["accentSoft"]
    surface = colors["surface"]
    sunken = colors["surfaceSunken"]
    border = colors["border"]
    cyan = colors["detailCyan"]
    violet = colors["detailViolet"]
    negative = colors["negative"]
    warning = colors["neutral"]
    syntax = tokens["syntax"][variant]

    return f"""# SPDX-License-Identifier: MIT
# @noxforge-version: {version}
# Generated by scripts/generate_design_system.py for NoxForge {variant.capitalize()} Helix.

"attribute" = "{syntax['type']}"
"keyword" = {{ fg = "{syntax['keyword']}", modifiers = ["bold"] }}
"keyword.directive" = "{syntax['type']}"
"namespace" = "{syntax['type']}"
"punctuation" = "{syntax['operator']}"
"punctuation.delimiter" = "{syntax['operator']}"
"operator" = "{syntax['operator']}"
"special" = "{syntax['string']}"
"variable" = "{syntax['variable']}"
"variable.builtin" = "{accent}"
"variable.parameter" = "{syntax['variable']}"
"variable.other.member" = "{syntax['variable']}"
"type" = "{syntax['type']}"
"type.builtin" = "{syntax['type']}"
"constructor" = "{syntax['function']}"
"function" = "{syntax['function']}"
"function.builtin" = "{syntax['function']}"
"function.macro" = "{syntax['function']}"
"tag" = "{syntax['keyword']}"
"comment" = {{ fg = "{syntax['comment']}", modifiers = ["italic"] }}
"string" = "{syntax['string']}"
"constant" = "{syntax['number']}"
"constant.numeric" = "{syntax['number']}"
"constant.builtin" = "{syntax['number']}"
"constant.character.escape" = "{syntax['string']}"

"ui.background" = {{ bg = "{bg}" }}
"ui.cursor" = {{ fg = "{bg}", bg = "{accent}" }}
"ui.cursor.match" = {{ fg = "{accent}", underline = {{ style = "line" }} }}
"ui.cursor.primary" = {{ fg = "{bg}", bg = "{accent}" }}
"ui.gutter" = {{ bg = "{bg}" }}
"ui.linenr" = {{ fg = "{fg_dis}" }}
"ui.linenr.selected" = {{ fg = "{accent}", modifiers = ["bold"] }}
"ui.statusline" = {{ fg = "{fg}", bg = "{surface}" }}
"ui.statusline.inactive" = {{ fg = "{fg_sec}", bg = "{sunken}" }}
"ui.popup" = {{ fg = "{fg}", bg = "{surface}" }}
"ui.window" = {{ fg = "{border}" }}
"ui.help" = {{ fg = "{fg}", bg = "{surface}" }}
"ui.text" = "{fg}"
"ui.text.focus" = "{fg}"
"ui.selection" = {{ bg = "{accent_soft}" }}
"ui.selection.primary" = {{ bg = "{accent_soft}" }}
"ui.menu" = {{ fg = "{fg}", bg = "{surface}" }}
"ui.menu.selected" = {{ fg = "{fg}", bg = "{accent_soft}", modifiers = ["bold"] }}

"diagnostic.error" = {{ fg = "{negative}" }}
"diagnostic.warning" = {{ fg = "{warning}" }}
"diagnostic.info" = {{ fg = "{cyan}" }}
"diagnostic.hint" = {{ fg = "{accent}" }}

"warning" = "{warning}"
"error" = "{negative}"
"info" = "{cyan}"
"hint" = "{accent}"
"""


def zed_theme(tokens: dict[str, object], variant: str = "standard") -> str:
    obsidian = variant == "obsidian"
    colors = (
        tokens["colorsObsidian"]
        if obsidian and "colorsObsidian" in tokens
        else tokens["colors"]
    )
    syntax = tokens["syntax"][variant]
    theme_name = "NoxForge Obsidian" if obsidian else "NoxForge"
    version = str(tokens.get("version", "21.0.0"))
    theme_data = {
        "$schema": "https://zed.dev/schema/themes/v0.1.0.json",
        "name": theme_name,
        "author": "NoxForge Team",
        "version": version,
        "themes": [
            {
                "name": theme_name,
                "appearance": "dark",
                "style": {
                    "border": colors["border"],
                    "border.variant": colors["borderStrong"],
                    "border.focused": colors["accent"],
                    "background": colors["background"],
                    "title_bar.background": colors["background"],
                    "status_bar.background": colors["surface"],
                    "panel.background": colors["surfaceSunken"],
                    "editor.background": colors["background"],
                    "editor.foreground": colors["textPrimary"],
                    "editor.gutter.background": colors["background"],
                    "editor.active_line.background": colors["surface"],
                    "editor.line_number": colors["textDisabled"],
                    "editor.active_line_number": colors["accent"],
                    "tab_bar.background": colors["surfaceSunken"],
                    "tab.active_background": colors["surface"],
                    "tab.inactive_background": colors["surfaceSunken"],
                    "text": colors["textPrimary"],
                    "text.muted": colors["textSecondary"],
                    "text.accent": colors["accent"],
                    "element.active": colors["surfaceSelected"],
                    "element.hover": colors["surfaceHover"],
                    "element.selected": colors["surfaceSelected"],
                    "drop_target_background": colors["accentSoft"],
                    "syntax": {
                        "comment": {"color": syntax["comment"]},
                        "keyword": {"color": syntax["keyword"]},
                        "function": {"color": syntax["function"]},
                        "string": {"color": syntax["string"]},
                        "type": {"color": syntax["type"]},
                        "number": {"color": syntax["number"]},
                        "operator": {"color": syntax["operator"]},
                        "variable": {"color": syntax["variable"]},
                    },
                },
            }
        ],
    }
    return json.dumps(theme_data, indent=2) + "\n"
