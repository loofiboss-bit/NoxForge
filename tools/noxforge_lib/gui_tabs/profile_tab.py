"""Profile, 6-Accent Matrix, Presets, and Live Surface Preview tab."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any

from PySide6 import QtCore, QtGui, QtSvg, QtWidgets

from .runtime import APP_VERSION, ROOT, noxforge_core, noxforge_ctl
from .workers import OperationRunner, OperationTab


class ProfileAccentTab(OperationTab):
    themeChanged = QtCore.Signal(str, str)

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        operations: OperationRunner | None = None,
        defer_refresh: bool = False,
    ) -> None:
        super().__init__(parent, operations)
        self._svg_cache: dict[tuple[str, int, str, int | None, int], QtGui.QPixmap] = {}
        self._wp_thumb_cache: dict[tuple[str, int, int, int], QtGui.QPixmap] = {}
        self._deco_border_timer = QtCore.QTimer(self)
        self._deco_border_timer.setSingleShot(True)
        self._deco_border_timer.setInterval(350)
        self._deco_border_timer.timeout.connect(self._commit_decoration_border)
        self._sched_debounce_timer = QtCore.QTimer(self)
        self._sched_debounce_timer.setSingleShot(True)
        self._sched_debounce_timer.setInterval(400)
        self._sched_debounce_timer.timeout.connect(self._commit_schedule_time_change)
        root_layout = QtWidgets.QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll = QtWidgets.QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        container = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Profile Switcher Section
        profile_group = QtWidgets.QGroupBox("Desktop Profile (KDE, GTK, Libadwaita && Terminals)")
        p_layout = QtWidgets.QVBoxLayout(profile_group)

        desc = QtWidgets.QLabel("Switch between standard Graphite gray surfaces and true pitch-black Obsidian OLED with one click:")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #A6B4B9; margin-bottom: 8px;")
        p_layout.addWidget(desc)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_graphite = QtWidgets.QPushButton("●  NoxForge Graphite (Standard)")
        self.btn_graphite.setMinimumHeight(44)
        self.btn_graphite.setAccessibleName("NoxForge Graphite (Standard)")
        self.btn_graphite.clicked.connect(lambda: self.apply_profile("graphite"))

        self.btn_obsidian = QtWidgets.QPushButton("○  NoxForge Obsidian (OLED)")
        self.btn_obsidian.setMinimumHeight(44)
        self.btn_obsidian.setAccessibleName("NoxForge Obsidian (OLED)")
        self.btn_obsidian.clicked.connect(lambda: self.apply_profile("obsidian"))

        btn_row.addWidget(self.btn_graphite)
        btn_row.addWidget(self.btn_obsidian)
        p_layout.addLayout(btn_row)

        # 1-Click Full Setup Action
        setup_row = QtWidgets.QHBoxLayout()
        self.setup_full_btn = QtWidgets.QPushButton("◆  Apply Complete Setup (Global Theme, Icons, Cursors && Wallpaper)")
        self.setup_full_btn.setMinimumHeight(34)
        self.setup_full_btn.setAccessibleName("Apply Complete Setup")
        self.setup_full_btn.clicked.connect(self.apply_full_active_setup)
        setup_row.addWidget(self.setup_full_btn)
        p_layout.addLayout(setup_row)

        layout.addWidget(profile_group)

        # Accent Color Section
        accent_group = QtWidgets.QGroupBox("Forge Accent Matrix")
        a_layout = QtWidgets.QVBoxLayout(accent_group)

        a_desc = QtWidgets.QLabel("Select signature accent color for controls, focus rings, GTK/Libadwaita, and notch indicators:")
        a_desc.setWordWrap(True)
        a_desc.setStyleSheet("color: #A6B4B9; margin-bottom: 8px;")
        a_layout.addWidget(a_desc)

        accent_grid = QtWidgets.QGridLayout()
        self.accent_buttons: dict[str, QtWidgets.QPushButton] = {}
        self.accent_meta: dict[str, tuple[str, str]] = {}
        accents = [
            ("lime", "Electric Lime (#A3FF47)", "#A3FF47"),
            ("cyan", "Forge Cyan (#22D3EE)", "#22D3EE"),
            ("violet", "Cyber Violet (#A78BFA)", "#A78BFA"),
            ("amber", "Molten Amber (#FBBF24)", "#FBBF24"),
            ("crimson", "Forge Crimson (#FF8FA3)", "#FF8FA3"),
            ("ice", "Titanium Ice (#93C5FD)", "#93C5FD"),
            ("system", "System Accent (Plasma Dynamic)", "#FFFFFF"),
        ]

        for idx, (key, label, color) in enumerate(accents):
            btn = QtWidgets.QPushButton(f"  ●  {label}")
            btn.setMinimumHeight(36)
            btn.setAccessibleName(f"Accent {label}")
            btn.setStyleSheet(f"text-align: left; padding: 6px 12px; border-radius: 6px; font-weight: bold; color: {color};")
            btn.clicked.connect(lambda _, k=key: self.apply_accent(k))
            self.accent_buttons[key] = btn
            self.accent_meta[key] = (label, color)
            if key == "system":
                accent_grid.addWidget(btn, 3, 0, 1, 2)
            else:
                accent_grid.addWidget(btn, idx // 2, idx % 2)

        a_layout.addLayout(accent_grid)

        # Quick Custom Hex Accent shortcut (synced with Accessibility tab WCAG analyzer)
        custom_row = QtWidgets.QHBoxLayout()
        custom_lbl = QtWidgets.QLabel("Custom Hex:")
        custom_lbl.setStyleSheet("color: #A6B4B9;")
        self.quick_custom_hex = QtWidgets.QLineEdit("#A3FF47")
        self.quick_custom_hex.setPlaceholderText("#RRGGBB (WCAG AA >= 4.5:1)")
        self.quick_custom_hex.setMaxLength(7)
        self.quick_custom_hex.setFixedWidth(120)
        self.quick_custom_hex.setAccessibleName("Quick Custom Accent Hex Input")
        self.btn_quick_custom_apply = QtWidgets.QPushButton("Apply Hex")
        self.btn_quick_custom_apply.setAccessibleName("Apply Quick Custom Accent")
        self.btn_quick_custom_apply.clicked.connect(self.apply_quick_custom_accent)
        custom_row.addWidget(custom_lbl)
        custom_row.addWidget(self.quick_custom_hex)
        custom_row.addWidget(self.btn_quick_custom_apply)
        custom_row.addStretch()
        a_layout.addLayout(custom_row)

        # Wallpaper Accent Extractor & Sync Row
        extract_row = QtWidgets.QHBoxLayout()
        self.btn_extract_wallpaper = QtWidgets.QPushButton("Extract Accent from Wallpaper…")
        self.btn_extract_wallpaper.setAccessibleName("Extract Accent from Wallpaper")
        self.btn_extract_wallpaper.clicked.connect(self.extract_accent_from_wallpaper_dialog)
        self.chk_sync_wallpaper = QtWidgets.QCheckBox("Sync active accent to NoxForge wallpaper")
        self.chk_sync_wallpaper.setAccessibleName("Sync Accent to Wallpaper")
        extract_row.addWidget(self.btn_extract_wallpaper)
        extract_row.addWidget(self.chk_sync_wallpaper)
        extract_row.addStretch()
        a_layout.addLayout(extract_row)

        # Live Palette Swatch & Contrast Bar
        self.palette_swatch_card = QtWidgets.QWidget()
        swatch_layout = QtWidgets.QHBoxLayout(self.palette_swatch_card)
        swatch_layout.setContentsMargins(10, 8, 10, 8)
        swatch_layout.setSpacing(8)

        self.swatch_bg = QtWidgets.QLabel("BG #0D1419")
        self.swatch_surf = QtWidgets.QLabel("SURF #141E25")
        self.swatch_border = QtWidgets.QLabel("BORDER #2F414B")
        self.swatch_text = QtWidgets.QLabel("TEXT #E8F0F2")
        self.swatch_accent = QtWidgets.QLabel("ACCENT #A3FF47")
        self.contrast_badge = QtWidgets.QLabel("● 13.65:1 (WCAG AAA)")

        for sw in (self.swatch_bg, self.swatch_surf, self.swatch_border, self.swatch_text, self.swatch_accent):
            sw.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            sw.setFixedHeight(26)
            sw.setStyleSheet("border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")
            swatch_layout.addWidget(sw, stretch=1)

        self.contrast_badge.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.contrast_badge.setFixedHeight(26)
        self.contrast_badge.setStyleSheet(
            "background-color: #192D1E; border: 1px solid #A3FF47; border-radius: 4px; "
            "color: #A3FF47; font-size: 10px; font-weight: 800; padding: 2px 8px;"
        )
        swatch_layout.addWidget(self.contrast_badge, stretch=1)
        a_layout.addWidget(self.palette_swatch_card)

        layout.addWidget(accent_group)

        # Wallpaper Suite Selector Section
        wp_group = QtWidgets.QGroupBox("Wallpaper Suite (Standard, Obsidian, Quiet && Ultrawide)")
        wp_layout = QtWidgets.QVBoxLayout(wp_group)
        wp_top = QtWidgets.QHBoxLayout()
        wp_lbl = QtWidgets.QLabel("Wallpaper Variant:")
        wp_lbl.setStyleSheet("color: #A6B4B9;")
        self.wallpaper_combo = QtWidgets.QComboBox()
        self.wallpaper_combo.setAccessibleName("Wallpaper Variant Selector")
        for var_key, var_info in noxforge_core.WALLPAPER_VARIANTS.items():
            self.wallpaper_combo.addItem(f"{var_info['label']} ({var_info['id']})", var_key)
        self.wallpaper_combo.currentIndexChanged.connect(self.update_wallpaper_preview)
        self.btn_apply_wallpaper = QtWidgets.QPushButton("Apply Wallpaper")
        self.btn_apply_wallpaper.setAccessibleName("Apply Wallpaper")
        self.btn_apply_wallpaper.clicked.connect(self.apply_selected_wallpaper)
        wp_top.addWidget(wp_lbl)
        wp_top.addWidget(self.wallpaper_combo, stretch=1)
        wp_top.addWidget(self.btn_apply_wallpaper)
        wp_layout.addLayout(wp_top)

        # Wallpaper Live Thumbnail & Details Card
        wp_card = QtWidgets.QHBoxLayout()
        wp_card.setSpacing(14)
        self.wp_preview_lbl = QtWidgets.QLabel()
        self.wp_preview_lbl.setFixedSize(220, 124)
        self.wp_preview_lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.wp_preview_lbl.setStyleSheet(
            "background-color: #0D1419; border: 1px solid #2F414B; border-radius: 6px; color: #748289;"
        )
        wp_card.addWidget(self.wp_preview_lbl)

        wp_meta_layout = QtWidgets.QVBoxLayout()
        self.wp_title_lbl = QtWidgets.QLabel("NoxForge Standard")
        self.wp_title_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #E8F0F2;")
        self.wp_desc_lbl = QtWidgets.QLabel("Precision dark graphite wallpaper with Forge Notch geometric cues.")
        self.wp_desc_lbl.setWordWrap(True)
        self.wp_desc_lbl.setStyleSheet("color: #A6B4B9; font-size: 11px;")
        self.wp_res_lbl = QtWidgets.QLabel("● Native UHD 3840×2160, 2560×1440, 1920×1080 (16:9)")
        self.wp_res_lbl.setStyleSheet("color: #22D3EE; font-size: 11px; font-weight: 600;")
        wp_meta_layout.addWidget(self.wp_title_lbl)
        wp_meta_layout.addWidget(self.wp_desc_lbl)
        wp_meta_layout.addWidget(self.wp_res_lbl)
        wp_meta_layout.addStretch()
        wp_card.addLayout(wp_meta_layout, stretch=1)
        wp_layout.addLayout(wp_card)
        layout.addWidget(wp_group)

        # Plasma 6.8 Union Style Engine & KWin 6.8 CSD Harmonizer Section
        self.union_group = QtWidgets.QGroupBox("Plasma 6.8 Union Style Engine && KWin 6.8 CSD Harmonizer")
        u_layout = QtWidgets.QVBoxLayout(self.union_group)
        u_top = QtWidgets.QHBoxLayout()
        self.union_status_lbl = QtWidgets.QLabel("Union Mode: HYBRID (NoxForge C++ + Union CSS)")
        self.union_status_lbl.setStyleSheet("color: #22D3EE; font-weight: 600;")
        self.btn_union_enable = QtWidgets.QPushButton("Enable Full Union Mode")
        self.btn_union_enable.setAccessibleName("Enable Full Union Mode")
        self.btn_union_enable.clicked.connect(lambda: self.toggle_union("enable"))
        self.btn_union_disable = QtWidgets.QPushButton("Hybrid C++ Mode (Default)")
        self.btn_union_disable.setAccessibleName("Hybrid C++ Mode")
        self.btn_union_disable.clicked.connect(lambda: self.toggle_union("disable"))
        u_top.addWidget(self.union_status_lbl, stretch=1)
        u_top.addWidget(self.btn_union_enable)
        u_top.addWidget(self.btn_union_disable)
        u_layout.addLayout(u_top)

        u_bot = QtWidgets.QHBoxLayout()
        self.chk_kwin_csd = QtWidgets.QCheckBox("Harmonize KWin 6.8 Client-Side Decorations (CSD Window Rule)")
        self.chk_kwin_csd.setAccessibleName("Harmonize KWin 6.8 CSD")
        self.chk_kwin_csd.toggled.connect(self.toggle_kwin_csd)
        u_bot.addWidget(self.chk_kwin_csd)
        u_bot.addStretch()
        u_layout.addLayout(u_bot)
        layout.addWidget(self.union_group)

        # Native C++ KDecoration3 & Panel-Plasmoid Section (V22)
        self.deco_group = QtWidgets.QGroupBox("Native KDecoration3 Window Engine && Plasma 6 Panel-Plasmoid (v22)")
        d_layout = QtWidgets.QVBoxLayout(self.deco_group)
        d_top = QtWidgets.QHBoxLayout()
        self.deco_status_lbl = QtWidgets.QLabel("Decoration Engine: Checking…")
        self.deco_status_lbl.setStyleSheet("color: #22D3EE; font-weight: 600;")
        self.btn_deco_kdec3 = QtWidgets.QPushButton("Native KDecoration3")
        self.btn_deco_kdec3.setAccessibleName("Use Native KDecoration3 Window Decoration")
        self.btn_deco_kdec3.clicked.connect(lambda: self.apply_decoration_mode("kdecoration"))
        self.btn_deco_aurorae = QtWidgets.QPushButton("Aurorae v2 Fallback")
        self.btn_deco_aurorae.setAccessibleName("Use Aurorae v2 Window Decoration")
        self.btn_deco_aurorae.clicked.connect(lambda: self.apply_decoration_mode("aurorae"))
        self.deco_border_combo = QtWidgets.QComboBox()
        self.deco_border_combo.setAccessibleName("KDecoration3 Border Size")
        for label, key in (("Tiny (1 px)", "tiny"), ("None (0 px)", "none"), ("Normal (2 px)", "normal"), ("Large (4 px)", "large")):
            self.deco_border_combo.addItem(label, key)
        self.deco_border_combo.currentIndexChanged.connect(self.apply_decoration_border)
        d_top.addWidget(self.deco_status_lbl, stretch=1)
        d_top.addWidget(self.deco_border_combo)
        d_top.addWidget(self.btn_deco_kdec3)
        d_top.addWidget(self.btn_deco_aurorae)
        d_layout.addLayout(d_top)

        self.applet_status_lbl = QtWidgets.QLabel("Panel-Plasmoid (Opt-in): Checking…")
        self.applet_status_lbl.setWordWrap(True)
        self.applet_status_lbl.setStyleSheet("color: #A6B4B9; font-size: 11px;")
        d_layout.addWidget(self.applet_status_lbl)
        layout.addWidget(self.deco_group)

        # Live Icon & Kinetic Motion Preview Section
        # Kinetic Icon & Level Studio + Motion Preview
        preview_group = QtWidgets.QGroupBox(f"Kinetic Icon && Level Studio (v{APP_VERSION} Adaptive Vector Suite)")
        self.kinetic_studio_group = preview_group
        prev_layout = QtWidgets.QVBoxLayout(preview_group)

        prev_desc = QtWidgets.QLabel(
            "Interactive simulation across Battery, Wi-Fi, Audio, Brightness, and 16-frame Loader sprites "
            "with live accent re-tinting and Reduced Motion awareness:"
        )
        prev_desc.setWordWrap(True)
        prev_desc.setStyleSheet("color: #A6B4B9; margin-bottom: 6px;")
        prev_layout.addWidget(prev_desc)

        # Studio Control Row: 0-120% level slider & Live Animation toggle
        studio_ctrl_row = QtWidgets.QHBoxLayout()
        studio_ctrl_row.setSpacing(10)
        level_lbl = QtWidgets.QLabel("Level:")
        level_lbl.setStyleSheet("color: #E8F0F2; font-weight: 600;")
        self.level_slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.level_slider.setRange(0, 120)
        self.level_slider.setValue(85)
        self.level_slider.setAccessibleName("Kinetic Icon Level Slider")
        self.level_slider.valueChanged.connect(self.update_kinetic_studio)

        self.level_value_lbl = QtWidgets.QLabel("85% · NOMINAL")
        self.level_value_lbl.setMinimumWidth(145)
        self.level_value_lbl.setAccessibleName("Kinetic Icon Level Readout")
        self.level_value_lbl.setStyleSheet("color: #A3FF47; font-weight: 700; font-size: 11px;")

        self.anim_toggle = QtWidgets.QCheckBox("Animate Kinetic Loop")
        self.anim_toggle.setAccessibleName("Kinetic Icon Animation Toggle")
        self.anim_toggle.setChecked(True)
        self.anim_toggle.toggled.connect(self.on_anim_toggled)

        self.studio_motion_badge = QtWidgets.QLabel("● LOOP ACTIVE")
        self.studio_motion_badge.setAccessibleName("Kinetic Motion Status Badge")

        studio_ctrl_row.addWidget(level_lbl)
        studio_ctrl_row.addWidget(self.level_slider, stretch=1)
        studio_ctrl_row.addWidget(self.level_value_lbl)
        studio_ctrl_row.addWidget(self.anim_toggle)
        studio_ctrl_row.addWidget(self.studio_motion_badge)
        prev_layout.addLayout(studio_ctrl_row)

        # Interactive Multi-Category Studio Cards
        studio_cards_row = QtWidgets.QHBoxLayout()
        studio_cards_row.setSpacing(10)
        self.studio_cards: dict[str, tuple[QtWidgets.QLabel, QtWidgets.QLabel, QtWidgets.QLabel]] = {}
        self.studio_card_frames: list[QtWidgets.QFrame] = []
        for cat_key, cat_title in (
            ("battery", "Battery"),
            ("wifi", "Wi-Fi"),
            ("audio", "Audio"),
            ("brightness", "Brightness"),
            ("spinner", "Spinner"),
        ):
            card_box = QtWidgets.QFrame()
            card_box.setObjectName("studioCard")
            self.studio_card_frames.append(card_box)
            card_l = QtWidgets.QVBoxLayout(card_box)
            card_l.setContentsMargins(6, 6, 6, 6)
            card_l.setSpacing(3)
            card_l.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

            s_img = QtWidgets.QLabel()
            s_img.setFixedSize(40, 40)
            s_img.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            s_img.setAccessibleName(f"Studio {cat_title} Icon Preview")

            s_title = QtWidgets.QLabel(cat_title)
            s_title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            s_title.setStyleSheet("color: #E8F0F2; font-size: 11px; font-weight: 700;")

            s_state = QtWidgets.QLabel("Nominal")
            s_state.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            s_state.setStyleSheet("color: #A6B4B9; font-size: 10px; font-weight: 600;")

            card_l.addWidget(s_img)
            card_l.addWidget(s_title)
            card_l.addWidget(s_state)
            studio_cards_row.addWidget(card_box, stretch=1)
            self.studio_cards[cat_key] = (s_img, s_title, s_state)
        prev_layout.addLayout(studio_cards_row)

        self._studio_frame = 0
        self.reduced_motion_active = False
        self._studio_accent_hex = "#A3FF47"
        self.kinetic_timer = QtCore.QTimer(self)
        self.kinetic_timer.setInterval(120)
        self.kinetic_timer.timeout.connect(self._advance_kinetic_frame)

        icons_row = QtWidgets.QHBoxLayout()
        icons_row.setSpacing(10)
        self.preview_badges: list[tuple[QtWidgets.QLabel, QtWidgets.QLabel, Path]] = []

        icon_samples = [
            ("Wi-Fi 100%", self._studio_icon_path("scalable/status/network-wireless.svg")),
            ("Wi-Fi 75%", self._studio_icon_path("scalable/status/network-wireless-connected-75.svg")),
            ("Wi-Fi 50%", self._studio_icon_path("scalable/status/network-wireless-connected-50.svg")),
            ("Wi-Fi 25%", self._studio_icon_path("scalable/status/network-wireless-connected-25.svg")),
            ("Wi-Fi 0%", self._studio_icon_path("scalable/status/network-wireless-connected-00.svg")),
            ("Disconnected", self._studio_icon_path("scalable/status/network-wireless-disconnected.svg")),
            ("Battery", self._studio_icon_path("scalable/status/battery-100.svg")),
            ("Audio", self._studio_icon_path("scalable/status/audio-volume-high.svg")),
        ]

        for title, svg_path in icon_samples:
            col = QtWidgets.QVBoxLayout()
            col.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            col.setSpacing(4)
            img_lbl = QtWidgets.QLabel()
            img_lbl.setFixedSize(36, 36)
            img_lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            img_lbl.setStyleSheet("border: 1px solid #2F414B; border-radius: 6px; padding: 4px; background-color: #10191F;")
            if svg_path.is_file():
                img_lbl.setPixmap(QtGui.QIcon(str(svg_path)).pixmap(24, 24))

            txt_lbl = QtWidgets.QLabel(title)
            txt_lbl.setStyleSheet("color: #748289; font-size: 10px; font-weight: 600;")
            txt_lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            col.addWidget(img_lbl)
            col.addWidget(txt_lbl)
            icons_row.addLayout(col)
            self.preview_badges.append((img_lbl, txt_lbl, svg_path))

        prev_layout.addLayout(icons_row)

        # Kinetic Motion Test Row
        motion_row = QtWidgets.QHBoxLayout()
        motion_row.setContentsMargins(0, 10, 0, 0)
        self.test_box = QtWidgets.QLineEdit(f"NoxForge Kinetic Motion v{APP_VERSION}")
        self.test_box.setPlaceholderText("Interactive input field (test kinetic spring physics)")
        self.test_box.setAccessibleName("Kinetic Motion Test Input")
        self.btn_test_shake = QtWidgets.QPushButton("Test Kinetic Spring Motion (220ms)")
        self.btn_test_shake.setAccessibleName("Test Kinetic Spring Motion")
        self.btn_test_shake.setMinimumHeight(32)
        self.btn_test_shake.clicked.connect(self.play_test_shake)

        motion_row.addWidget(self.test_box, stretch=1)
        motion_row.addWidget(self.btn_test_shake)
        prev_layout.addLayout(motion_row)

        layout.addWidget(preview_group)

        # Live Surface & Control Preview Card (v21)
        self.live_preview_group = QtWidgets.QGroupBox("Live Surface && Control Preview")
        lp_layout = QtWidgets.QHBoxLayout(self.live_preview_group)
        lp_layout.setSpacing(10)
        self.preview_primary_btn = QtWidgets.QPushButton("Primary Action")
        self.preview_primary_btn.setObjectName("applyButton")
        self.preview_primary_btn.setAccessibleName("Preview Primary Action Button")
        self.preview_secondary_btn = QtWidgets.QPushButton("Secondary")
        self.preview_secondary_btn.setAccessibleName("Preview Secondary Button")
        self.preview_check = QtWidgets.QCheckBox("Focus Ring")
        self.preview_check.setChecked(True)
        self.preview_check.setAccessibleName("Preview Focus Ring Toggle")
        self.preview_progress = QtWidgets.QProgressBar()
        self.preview_progress.setRange(0, 100)
        self.preview_progress.setValue(72)
        self.preview_progress.setTextVisible(False)
        self.preview_progress.setFixedHeight(10)
        self.preview_progress.setAccessibleName("Preview Progress Indicator")
        lp_layout.addWidget(self.preview_primary_btn)
        lp_layout.addWidget(self.preview_secondary_btn)
        lp_layout.addWidget(self.preview_check)
        lp_layout.addWidget(self.preview_progress, stretch=1)
        layout.addWidget(self.live_preview_group)

        # Named Presets Manager Section (v21)
        self.presets_group = QtWidgets.QGroupBox("Named Presets Manager")
        pr_layout = QtWidgets.QHBoxLayout(self.presets_group)
        self.preset_combo = QtWidgets.QComboBox()
        self.preset_combo.setAccessibleName("Saved Presets Selector")
        self.preset_name_input = QtWidgets.QLineEdit()
        self.preset_name_input.setPlaceholderText("New preset name (e.g. coding-night)")
        self.preset_name_input.setAccessibleName("New Preset Name Input")
        self.btn_preset_save = QtWidgets.QPushButton("Save Current")
        self.btn_preset_save.setAccessibleName("Save Named Preset")
        self.btn_preset_save.clicked.connect(self.save_named_preset)
        self.btn_preset_apply = QtWidgets.QPushButton("Apply Preset")
        self.btn_preset_apply.setAccessibleName("Apply Named Preset")
        self.btn_preset_apply.clicked.connect(self.apply_named_preset)
        self.btn_preset_delete = QtWidgets.QPushButton("Delete")
        self.btn_preset_delete.setAccessibleName("Delete Named Preset")
        self.btn_preset_delete.clicked.connect(self.delete_named_preset)
        pr_layout.addWidget(self.preset_combo, stretch=1)
        pr_layout.addWidget(self.preset_name_input, stretch=1)
        pr_layout.addWidget(self.btn_preset_save)
        pr_layout.addWidget(self.btn_preset_apply)
        pr_layout.addWidget(self.btn_preset_delete)
        layout.addWidget(self.presets_group)

        # Day/Night Automation Section
        sched_group = QtWidgets.QGroupBox("Day / Night Automation")
        s_layout = QtWidgets.QHBoxLayout(sched_group)
        self.sched_check = QtWidgets.QCheckBox("Enable automatic profile switching:")
        self.sched_check.setAccessibleName("Enable automatic profile switching")
        self.sched_check.setStyleSheet("color: #E8F0F2; font-weight: 500;")
        self.sched_check.toggled.connect(self.toggle_schedule)
        s_layout.addWidget(self.sched_check)

        day_lbl = QtWidgets.QLabel("Day (Graphite):")
        day_lbl.setStyleSheet("color: #A6B4B9;")
        self.day_time = QtWidgets.QTimeEdit()
        self.day_time.setAccessibleName("Day time")
        self.day_time.setDisplayFormat("HH:mm")
        self.day_time.setTime(QtCore.QTime(7, 0))
        self.day_time.setKeyboardTracking(False)
        self.day_time.timeChanged.connect(self.on_time_changed)

        night_lbl = QtWidgets.QLabel("Night (Obsidian):")
        night_lbl.setStyleSheet("color: #A6B4B9;")
        self.night_time = QtWidgets.QTimeEdit()
        self.night_time.setAccessibleName("Night time")
        self.night_time.setDisplayFormat("HH:mm")
        self.night_time.setTime(QtCore.QTime(20, 0))
        self.night_time.setKeyboardTracking(False)
        self.night_time.timeChanged.connect(self.on_time_changed)

        self.btn_apply_schedule = QtWidgets.QPushButton("Apply Times")
        self.btn_apply_schedule.setAccessibleName("Apply Day Night Schedule Times")
        self.btn_apply_schedule.clicked.connect(self._commit_schedule_time_change)

        self.timer_status_badge = QtWidgets.QLabel("○ TIMER INACTIVE")
        self.timer_status_badge.setAccessibleName("Systemd Timer Status")

        s_layout.addWidget(day_lbl)
        s_layout.addWidget(self.day_time)
        s_layout.addWidget(night_lbl)
        s_layout.addWidget(self.night_time)
        s_layout.addWidget(self.btn_apply_schedule)
        s_layout.addWidget(self.timer_status_badge)
        s_layout.addStretch()
        layout.addWidget(sched_group)

        layout.addStretch()
        scroll.setWidget(container)
        root_layout.addWidget(scroll)
        if not defer_refresh:
            self.refresh_state()

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        super().showEvent(event)
        self._sync_anim_timer()

    def hideEvent(self, event: QtGui.QHideEvent) -> None:
        if hasattr(self, "kinetic_timer") and self.kinetic_timer.isActive():
            self.kinetic_timer.stop()
        super().hideEvent(event)

    def play_test_shake(self) -> None:
        status = noxforge_ctl.get_current_status()
        profile = status.get("profile", "graphite")
        pal = noxforge_core.resolve_accent_palette(status.get("accentHex", "#A3FF47"), is_obsidian=(profile == "obsidian"))
        acc = pal["accent"]
        surf_sel = pal["surfaceSelected"]

        prev_anim = getattr(self, "_shake_anim", None)
        if prev_anim is not None and prev_anim.state() == QtCore.QAbstractAnimation.State.Running:
            prev_anim.stop()
            parent = self.test_box.parentWidget()
            if parent is not None and parent.layout() is not None:
                parent.layout().activate()

        self.test_box.setStyleSheet(
            f"background-color: {surf_sel}; border: 2px solid {acc}; border-radius: 5px; "
            f"color: {acc}; padding: 6px 12px; font-size: 12px; font-weight: bold;"
        )

        if self.reduced_motion_active:
            if not hasattr(self, "_edge_flash_timer"):
                self._edge_flash_timer = QtCore.QTimer(self)
                self._edge_flash_timer.setSingleShot(True)
                self._edge_flash_timer.timeout.connect(lambda: self.test_box.setStyleSheet(""))
            self._edge_flash_timer.start(220)
            self.statusChanged.emit("Reduced Motion active: static edge-flash indicator (220ms, 0px translation).")
            return

        orig_rect = self.test_box.geometry()
        anim = QtCore.QSequentialAnimationGroup(self)
        prev_rect = orig_rect
        for dx, dur in [(-8, 40), (8, 40), (-4, 40), (4, 40), (0, 60)]:
            step = QtCore.QPropertyAnimation(self.test_box, b"geometry")
            step.setDuration(dur)
            step.setStartValue(prev_rect)
            target_rect = QtCore.QRect(orig_rect.x() + dx, orig_rect.y(), orig_rect.width(), orig_rect.height())
            step.setEndValue(target_rect)
            prev_rect = target_rect
            anim.addAnimation(step)

        def restore() -> None:
            self.test_box.setStyleSheet("")
            parent = self.test_box.parentWidget()
            if parent is not None and parent.layout() is not None:
                parent.layout().activate()

        anim.finished.connect(restore)
        self._shake_anim = anim
        anim.start()

    def _studio_icon_path(self, rel_path: str) -> Path:
        root_dir = ROOT / "icons/NoxForge"
        if (root_dir / rel_path).is_file():
            return root_dir / rel_path
        if hasattr(noxforge_ctl, "_find_icon_theme_dir"):
            theme_dir = noxforge_ctl._find_icon_theme_dir()
            if theme_dir and (theme_dir / rel_path).is_file():
                return theme_dir / rel_path
        return root_dir / rel_path

    def _render_tinted_svg(
        self,
        svg_path: Path,
        size: int,
        accent_hex: str,
        sprite_frame: int | None = None,
    ) -> QtGui.QPixmap:
        dpr = max(1.0, float(self.devicePixelRatioF()))
        dpr_bucket = int(round(dpr * 100))
        phys_size = max(1, int(round(size * dpr)))
        cache_key = (str(svg_path), size, accent_hex.upper(), sprite_frame, dpr_bucket)
        cached = self._svg_cache.get(cache_key)
        if cached is not None:
            return cached
        pix = QtGui.QPixmap(phys_size, phys_size)
        pix.setDevicePixelRatio(dpr)
        pix.fill(QtCore.Qt.GlobalColor.transparent)
        if not svg_path.is_file():
            return pix
        svg_text = svg_path.read_text(encoding="utf-8")
        svg_text = svg_text.replace("#A3FF47", accent_hex).replace("#a3ff47", accent_hex)
        renderer = QtSvg.QSvgRenderer(QtCore.QByteArray(svg_text.encode("utf-8")))
        if not renderer.isValid():
            return pix
        if sprite_frame is not None:
            default_sz = renderer.defaultSize()
            frame_count = max(1, round(default_sz.height() / max(1, default_sz.width())))
            sheet = QtGui.QPixmap(phys_size, phys_size * frame_count)
            sheet.fill(QtCore.Qt.GlobalColor.transparent)
            painter = QtGui.QPainter(sheet)
            renderer.render(painter)
            painter.end()
            if len(self._svg_cache) > 256:
                self._svg_cache.clear()
            for idx in range(frame_count):
                frame_pix = sheet.copy(0, idx * phys_size, phys_size, phys_size)
                frame_pix.setDevicePixelRatio(dpr)
                self._svg_cache[(str(svg_path), size, accent_hex.upper(), idx, dpr_bucket)] = frame_pix
            return self._svg_cache[(str(svg_path), size, accent_hex.upper(), sprite_frame % frame_count, dpr_bucket)]
        painter = QtGui.QPainter(pix)
        renderer.render(painter)
        painter.end()
        if len(self._svg_cache) > 256:
            self._svg_cache.clear()
        self._svg_cache[cache_key] = pix
        return pix

    def _sync_anim_timer(self) -> None:
        if not hasattr(self, "kinetic_timer"):
            return
        is_obs = getattr(self, "_active_profile", "graphite") == "obsidian"
        badge_bg = "#05080A" if is_obs else "#10191F"
        cyan_bg = "#08141A" if is_obs else "#16242C"
        anim_on = bool(self.anim_toggle.isChecked())
        if anim_on and not self.reduced_motion_active:
            if self.isVisible():
                if not self.kinetic_timer.isActive():
                    self.kinetic_timer.start()
            elif self.kinetic_timer.isActive():
                self.kinetic_timer.stop()
            self.studio_motion_badge.setText("● LOOP ACTIVE")
            self.studio_motion_badge.setStyleSheet(
                f"background-color: {cyan_bg}; color: #22D3EE; border: 1px solid #22D3EE; "
                "border-radius: 4px; padding: 2px 8px; font-size: 10px; font-weight: 700;"
            )
        else:
            if self.kinetic_timer.isActive():
                self.kinetic_timer.stop()
            self._studio_frame = 0
            if self.reduced_motion_active:
                self.studio_motion_badge.setText("● PAUSED (REDUCED MOTION)")
                self.studio_motion_badge.setStyleSheet(
                    "background-color: #192D1E; color: #A3FF47; border: 1px solid #A3FF47; "
                    "border-radius: 4px; padding: 2px 8px; font-size: 10px; font-weight: 700;"
                )
            else:
                self.studio_motion_badge.setText("○ STATIC")
                self.studio_motion_badge.setStyleSheet(
                    f"background-color: {badge_bg}; color: #748289; border: 1px solid #2F414B; "
                    "border-radius: 4px; padding: 2px 8px; font-size: 10px; font-weight: 700;"
                )

    def on_anim_toggled(self, _checked: bool) -> None:
        self._sync_anim_timer()
        self.update_kinetic_studio()

    def set_reduced_motion(self, enabled: bool) -> None:
        self.reduced_motion_active = bool(enabled)
        self._sync_anim_timer()
        self.update_kinetic_studio()

    def _advance_kinetic_frame(self) -> None:
        if not self.isVisible():
            self.kinetic_timer.stop()
            return
        self._studio_frame = (self._studio_frame + 1) % 16
        self.update_kinetic_studio()

    def resolve_studio_icons(self, level: int, anim_phase: int, reduced_motion: bool) -> dict[str, tuple[str, str, str, int | None]]:
        clamped = max(0, min(100, level))
        bat_bucket = min(100, max(0, round(clamped / 10) * 10))
        charging_pulse = (not reduced_motion) and self.anim_toggle.isChecked() and ((anim_phase % 8) >= 4)
        bat_icon = (
            f"scalable/status/battery-{bat_bucket:03d}-charging.svg"
            if charging_pulse and bat_bucket in range(0, 101, 10)
            else f"scalable/status/battery-{bat_bucket:03d}.svg"
        )
        bat_color = "#FF6B7A" if clamped <= 10 else ("#FBBF24" if clamped <= 20 else self._studio_accent_hex)
        bat_state = f"{clamped}% ⚡" if charging_pulse else ("Critical" if clamped <= 10 else ("Low" if clamped <= 20 else f"{clamped}%"))

        if level == 0:
            wifi_icon, wifi_state, wifi_color = "scalable/status/network-wireless-disconnected.svg", "Offline", "#FF6B7A"
        elif (not reduced_motion) and self.anim_toggle.isChecked() and (anim_phase % 16 in (14, 15)):
            wifi_icon, wifi_state, wifi_color = "scalable/status/network-wireless-acquiring.svg", "Acquiring", self._studio_accent_hex
        elif clamped <= 15:
            wifi_icon, wifi_state, wifi_color = "scalable/status/network-wireless-connected-00.svg", f"{clamped}% Weak", "#FBBF24"
        elif clamped <= 37:
            wifi_icon, wifi_state, wifi_color = "scalable/status/network-wireless-connected-25.svg", f"{clamped}% Fair", self._studio_accent_hex
        elif clamped <= 62:
            wifi_icon, wifi_state, wifi_color = "scalable/status/network-wireless-connected-50.svg", f"{clamped}% Good", self._studio_accent_hex
        elif clamped <= 87:
            wifi_icon, wifi_state, wifi_color = "scalable/status/network-wireless-connected-75.svg", f"{clamped}% Strong", self._studio_accent_hex
        else:
            wifi_icon, wifi_state, wifi_color = "scalable/status/network-wireless.svg", f"{clamped}% Full", self._studio_accent_hex

        if level == 0:
            aud_icon, aud_state, aud_color = "scalable/status/audio-volume-muted.svg", "Muted", "#FF6B7A"
        elif level <= 33:
            aud_icon, aud_state, aud_color = "scalable/status/audio-volume-low.svg", f"{level}%", self._studio_accent_hex
        elif level <= 66:
            aud_icon, aud_state, aud_color = "scalable/status/audio-volume-medium.svg", f"{level}%", self._studio_accent_hex
        elif level <= 100:
            aud_icon, aud_state, aud_color = "scalable/status/audio-volume-high.svg", f"{level}%", self._studio_accent_hex
        elif level <= 115:
            aud_icon, aud_state, aud_color = "scalable/status/audio-volume-high-warning.svg", f"{level}% Warn", "#FBBF24"
        else:
            aud_icon, aud_state, aud_color = "scalable/status/audio-volume-high-danger.svg", f"{level}% Danger", "#FF6B7A"

        if clamped <= 33:
            bri_icon, bri_state = "scalable/status/display-brightness-low.svg", f"{clamped}% Dim"
        elif clamped <= 66:
            bri_icon, bri_state = "scalable/status/display-brightness-medium.svg", f"{clamped}% Mid"
        else:
            bri_icon, bri_state = "scalable/status/display-brightness-high.svg", f"{clamped}% Peak"

        frame = 0 if (reduced_motion or not self.anim_toggle.isChecked()) else (anim_phase % 16)
        spin_state = "Static (0ms)" if reduced_motion else f"Frame {frame + 1}/16"
        return {
            "battery": (bat_icon, bat_state, bat_color, None),
            "wifi": (wifi_icon, wifi_state, wifi_color, None),
            "audio": (aud_icon, aud_state, aud_color, None),
            "brightness": (bri_icon, bri_state, self._studio_accent_hex, None),
            "spinner": ("22x22/animations/process-working.svg", spin_state, self._studio_accent_hex, frame),
        }

    def update_kinetic_studio(self) -> None:
        if not hasattr(self, "studio_cards") or not hasattr(self, "level_slider"):
            return
        level = self.level_slider.value()
        if level > 115:
            band, band_color = "DANGER", "#FF6B7A"
        elif level > 100:
            band, band_color = "OVERDRIVE", "#FBBF24"
        elif level == 0:
            band, band_color = "MUTED / 0%", "#FF6B7A"
        elif level <= 20:
            band, band_color = "LOW", "#FBBF24"
        else:
            band, band_color = "NOMINAL", self._studio_accent_hex
        self.level_value_lbl.setText(f"{level}% · {band}")
        self.level_value_lbl.setStyleSheet(f"color: {band_color}; font-weight: 700; font-size: 11px;")

        mapping = self.resolve_studio_icons(level, self._studio_frame, self.reduced_motion_active)
        for cat_key, (s_img, _s_title, s_state) in self.studio_cards.items():
            rel_svg, state_txt, state_color, frame = mapping[cat_key]
            pix = self._render_tinted_svg(self._studio_icon_path(rel_svg), 28, self._studio_accent_hex, sprite_frame=frame)
            s_img.setPixmap(pix)
            s_state.setText(state_txt)
            s_state.setStyleSheet(f"color: {state_color}; font-size: 10px; font-weight: 600;")

    def refresh_state(self) -> None:
        status = noxforge_ctl.get_current_status()
        profile = status.get("profile", "graphite")
        accent_name = status.get("accent", "lime")
        accent_hex = status.get("accentHex", "#A3FF47")
        pal = noxforge_core.resolve_accent_palette(accent_hex, is_obsidian=(profile == "obsidian"))
        acc = pal["accent"]
        self._studio_accent_hex = acc
        if hasattr(noxforge_ctl, "manage_motion"):
            mot = noxforge_ctl.manage_motion("status")
            self.reduced_motion_active = bool(mot.get("reducedMotion", False))
        surf_sel = pal["surfaceSelected"]
        is_obs = profile == "obsidian"
        sunken_bg = "#000000" if is_obs else "#10191F"
        card_bg = "#05080A" if is_obs else "#10191F"
        bg_raised = "#121B21" if is_obs else "#1B2831"
        self._active_profile = profile

        if hasattr(self, "palette_swatch_card"):
            self.palette_swatch_card.setStyleSheet(
                f"background-color: {card_bg}; border: 1px solid #2F414B; border-radius: 6px;"
            )
        for frame in getattr(self, "studio_card_frames", []):
            frame.setStyleSheet(
                f"background-color: {card_bg}; border: 1px solid #2F414B; border-radius: 6px; padding: 6px;"
            )
        if hasattr(self, "wp_preview_lbl"):
            self.wp_preview_lbl.setStyleSheet(
                f"background-color: {sunken_bg}; border: 1px solid #2F414B; border-radius: 6px; color: #748289;"
            )
        if hasattr(self, "preview_badges"):
            for img_lbl, _, _svg in self.preview_badges:
                img_lbl.setStyleSheet(
                    f"border: 1px solid #2F414B; border-radius: 6px; padding: 4px; background-color: {card_bg};"
                )
        if hasattr(self, "preview_progress"):
            self.preview_progress.setStyleSheet(
                f"QProgressBar {{ background-color: {sunken_bg}; border: 1px solid #2F414B; border-radius: 4px; }} "
                f"QProgressBar::chunk {{ background-color: {acc}; border-radius: 3px; }}"
            )

        active_btn_style = (
            f"background-color: {surf_sel}; border: 2px solid {acc}; "
            f"border-radius: 6px; color: #FFFFFF; font-weight: bold; padding: 7px 14px;"
        )
        inactive_btn_style = (
            f"background-color: {bg_raised}; border: 1px solid #2F414B; "
            f"border-radius: 6px; color: #E8F0F2; font-weight: 500; padding: 7px 14px;"
        )
        if profile == "obsidian":
            self.btn_obsidian.setText("●  NoxForge Obsidian (OLED)")
            self.btn_graphite.setText("○  NoxForge Graphite (Standard)")
            self.btn_obsidian.setStyleSheet(active_btn_style)
            self.btn_graphite.setStyleSheet(inactive_btn_style)
        else:
            self.btn_graphite.setText("●  NoxForge Graphite (Standard)")
            self.btn_obsidian.setText("○  NoxForge Obsidian (OLED)")
            self.btn_graphite.setStyleSheet(active_btn_style)
            self.btn_obsidian.setStyleSheet(inactive_btn_style)

        for key, btn in self.accent_buttons.items():
            _, color = self.accent_meta[key]
            is_selected = (key == accent_name) or (key == "system" and accent_name == "default")
            if is_selected:
                btn.setStyleSheet(
                    f"text-align: left; padding: 6px 12px; border-radius: 6px; font-weight: bold; color: {color}; "
                    f"background-color: {surf_sel}; border: 2px solid {color};"
                )
            else:
                btn.setStyleSheet(
                    f"text-align: left; padding: 6px 12px; border-radius: 6px; font-weight: bold; color: {color}; "
                    f"background-color: {bg_raised}; border: 1px solid #2F414B;"
                )

        self.setup_full_btn.setStyleSheet(
            f"background-color: {surf_sel}; border: 1px solid {acc}; border-radius: 6px; "
            f"color: {acc}; font-weight: bold; font-size: 11px; padding: 6px 14px;"
        )

        if hasattr(noxforge_ctl, "manage_wallpaper") and hasattr(self, "wallpaper_combo"):
            wp_info = noxforge_ctl.manage_wallpaper("status")
            active_wp = wp_info.get("activeVariant", "obsidian" if profile == "obsidian" else "standard")
            idx = self.wallpaper_combo.findData(active_wp)
            if idx >= 0:
                self.wallpaper_combo.blockSignals(True)
                self.wallpaper_combo.setCurrentIndex(idx)
                self.wallpaper_combo.blockSignals(False)

        if hasattr(noxforge_ctl, "manage_union") and hasattr(self, "union_status_lbl"):
            u_info = noxforge_ctl.manage_union("status", profile=profile)
            is_full = bool(u_info.get("enabled", False))
            u_style = u_info.get("unionStyle", "noxforge")
            self.union_status_lbl.setText(
                f"Union 6.8: {'● FULL UNION MODE' if is_full else '● HYBRID (C++ + Union CSS)'} ({u_style})"
            )
            self.union_status_lbl.setStyleSheet(
                f"color: {'#A3FF47' if is_full else '#22D3EE'}; font-weight: 600;"
            )

        if hasattr(noxforge_ctl, "manage_kwin_csd") and hasattr(self, "chk_kwin_csd"):
            csd_info = noxforge_ctl.manage_kwin_csd("status", profile=profile)
            self.chk_kwin_csd.blockSignals(True)
            self.chk_kwin_csd.setChecked(bool(csd_info.get("enabled", False)))
            self.chk_kwin_csd.blockSignals(False)

        if hasattr(noxforge_ctl, "manage_decoration") and hasattr(self, "deco_status_lbl"):
            deco_info = noxforge_ctl.manage_decoration("status")
            d_mode = str(deco_info.get("mode", "aurorae")).upper()
            kdec_avail = bool(deco_info.get("kdecoration3Available", False))
            self.deco_status_lbl.setText(
                f"Decoration: ● {d_mode} ({'KDecoration3 plugin ready' if kdec_avail else 'Aurorae v2 portable mode'})"
            )
            self.deco_status_lbl.setStyleSheet(
                f"color: {acc if d_mode == 'KDECORATION3' else '#22D3EE'}; font-weight: 600;"
            )
            self.btn_deco_kdec3.setEnabled(kdec_avail)
            self.btn_deco_kdec3.setToolTip(
                "Activate the native C++20 KDecoration3 engine"
                if kdec_avail
                else "Native KDecoration3 plugin is not installed; install the system package to enable."
            )
            b_idx = self.deco_border_combo.findData(deco_info.get("borderSize", "tiny"))
            if b_idx >= 0:
                self.deco_border_combo.blockSignals(True)
                self.deco_border_combo.setCurrentIndex(b_idx)
                self.deco_border_combo.blockSignals(False)

        if hasattr(noxforge_ctl, "manage_applet") and hasattr(self, "applet_status_lbl"):
            ap = noxforge_ctl.manage_applet("status")
            installed = bool(ap.get("installed"))
            backend = bool(ap.get("backendAvailable"))
            self.applet_status_lbl.setText(
                f"Panel-Plasmoid (Opt-in): {'● Installed' if installed else '○ Not installed'} | "
                f"Qt 6 Backend: {'● Ready' if backend else '○ Pending system install'} — {ap.get('installHint', '')}"
            )

        if hasattr(self, "preview_badges"):
            for img_lbl, _, svg_path in self.preview_badges:
                if svg_path.is_file():
                    img_lbl.setPixmap(self._render_tinted_svg(svg_path, 24, acc))

        self._sync_anim_timer()
        self.update_kinetic_studio()

        sched = noxforge_ctl.manage_schedule("status")
        is_sched = sched.get("scheduled", False)
        is_timer_active = bool(sched.get("active", False))
        self.sched_check.blockSignals(True)
        self.sched_check.setChecked(is_sched)
        self.sched_check.blockSignals(False)
        if hasattr(self, "timer_status_badge"):
            if is_timer_active:
                self.timer_status_badge.setText("● TIMER ACTIVE")
                self.timer_status_badge.setStyleSheet(
                    f"background-color: {surf_sel}; color: {acc}; border: 1px solid {acc}; "
                    "border-radius: 4px; padding: 2px 8px; font-size: 10px; font-weight: 700;"
                )
            elif is_sched:
                self.timer_status_badge.setText("◐ CONFIGURED")
                self.timer_status_badge.setStyleSheet(
                    f"background-color: {card_bg}; color: #22D3EE; border: 1px solid #22D3EE; "
                    "border-radius: 4px; padding: 2px 8px; font-size: 10px; font-weight: 700;"
                )
            else:
                self.timer_status_badge.setText("○ TIMER INACTIVE")
                self.timer_status_badge.setStyleSheet(
                    f"background-color: {card_bg}; color: #748289; border: 1px solid #2F414B; "
                    "border-radius: 4px; padding: 2px 8px; font-size: 10px; font-weight: 700;"
                )
        self.refresh_presets()
        sched_desc = sched.get("schedule", "")
        if " / " in sched_desc:
            parts = sched_desc.split(" / ")
            try:
                d_str = parts[0].split()[0]
                n_str = parts[1].split()[0]
                self.day_time.blockSignals(True)
                self.night_time.blockSignals(True)
                self.day_time.setTime(QtCore.QTime.fromString(d_str, "HH:mm"))
                self.night_time.setTime(QtCore.QTime.fromString(n_str, "HH:mm"))
                self.day_time.blockSignals(False)
                self.night_time.blockSignals(False)
            except Exception:
                pass

        self.update_palette_swatches(profile, accent_hex)
        self.update_wallpaper_preview()

    def update_palette_swatches(self, profile: str, accent_hex: str) -> None:
        if not hasattr(self, "palette_swatch_card"):
            return
        is_obs = profile == "obsidian"
        bg_hex = "#000000" if is_obs else "#0D1419"
        surf_hex = "#0A0F13" if is_obs else "#141E25"
        border_hex = "#2F414B"
        text_hex = "#E8F0F2"
        pal = noxforge_core.resolve_accent_palette(accent_hex or "#A3FF47", is_obsidian=is_obs)
        acc = pal["accent"]
        surf_sel = pal["surfaceSelected"]

        swatch_card_bg = "#0A0F13" if is_obs else "#1A2832"
        self.swatch_bg.setText(f"BG {bg_hex}")
        self.swatch_bg.setStyleSheet(f"background-color: {bg_hex}; color: #A6B4B9; border: 1px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_surf.setText(f"SURF {surf_hex}")
        self.swatch_surf.setStyleSheet(f"background-color: {surf_hex}; color: #E8F0F2; border: 1px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_border.setText(f"BORDER {border_hex}")
        self.swatch_border.setStyleSheet(f"background-color: {swatch_card_bg}; color: #E8F0F2; border: 2px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_text.setText(f"TEXT {text_hex}")
        self.swatch_text.setStyleSheet(f"background-color: {swatch_card_bg}; color: {text_hex}; border: 1px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_accent.setText(f"ACCENT {acc}")
        self.swatch_accent.setStyleSheet(f"background-color: {acc}; color: {pal['accentInk']}; border: 1px solid {acc}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")
        if hasattr(self, "quick_custom_hex") and not self.quick_custom_hex.hasFocus():
            self.quick_custom_hex.setText(acc)

        try:
            cg, co = noxforge_ctl.validate_custom_accent_contrast(acc)
            ratio = co if is_obs else cg
            wcag_tier = "WCAG AAA" if ratio >= 7.0 else ("WCAG AA" if ratio >= 4.5 else "LOW")
            self.contrast_badge.setText(f"● {ratio:.2f}:1 ({wcag_tier})")
            badge_color = acc if ratio >= 4.5 else "#FF5555"
            bg_badge = surf_sel if ratio >= 4.5 else "#2D1919"
            self.contrast_badge.setStyleSheet(
                f"background-color: {bg_badge}; border: 1px solid {badge_color}; border-radius: 4px; "
                f"color: {badge_color}; font-size: 10px; font-weight: 800; padding: 2px 8px;"
            )
        except Exception:
            self.contrast_badge.setText(f"● {acc}")

    def update_wallpaper_preview(self) -> None:
        if not hasattr(self, "wallpaper_combo") or not hasattr(self, "wp_preview_lbl"):
            return
        var_key = self.wallpaper_combo.currentData()
        if not var_key:
            return
        var_info = noxforge_core.WALLPAPER_VARIANTS.get(var_key, {})
        wp_id = var_info.get("id", "NoxForge")
        label = var_info.get("label", wp_id)
        is_uw = "Ultrawide" in wp_id
        is_obs = "Obsidian" in wp_id

        self.wp_title_lbl.setText(label)
        if is_obs:
            self.wp_desc_lbl.setText("True pitch-black OLED background with precision Forge Notch accent geometry.")
        elif "Quiet" in wp_id:
            self.wp_desc_lbl.setText("Minimalist dark canvas without central insignia for distraction-free focus.")
        else:
            self.wp_desc_lbl.setText("Signature dark graphite wallpaper with Forge Notch geometric cues.")

        if is_uw:
            self.wp_res_lbl.setText("● Native Ultrawide 3440×1440, 2560×1080 (21:9 / 32:9)")
        else:
            self.wp_res_lbl.setText("● Native UHD 3840×2160, 2560×1440, 1920×1080 (16:9)")

        img_path = ROOT / f"wallpapers/{wp_id}/contents/images/1920x1080.png"
        if not img_path.is_file():
            for p in [
                Path.home() / f".local/share/wallpapers/{wp_id}/contents/images/1920x1080.png",
                Path(f"/usr/share/wallpapers/{wp_id}/contents/images/1920x1080.png"),
            ]:
                if p.is_file():
                    img_path = p
                    break
        if img_path.is_file():
            dpr = max(1.0, float(self.devicePixelRatioF()))
            target_w = max(1, int(round(self.wp_preview_lbl.width() * dpr)))
            target_h = max(1, int(round(self.wp_preview_lbl.height() * dpr)))
            cache_key = (str(img_path), target_w, target_h, int(round(dpr * 100)))
            scaled = self._wp_thumb_cache.get(cache_key)
            if scaled is None:
                reader = QtGui.QImageReader(str(img_path))
                orig_sz = reader.size()
                if orig_sz.isValid() and orig_sz.width() > 0 and orig_sz.height() > 0:
                    scaled_sz = orig_sz.scaled(target_w, target_h, QtCore.Qt.AspectRatioMode.KeepAspectRatioByExpanding)
                    reader.setScaledSize(scaled_sz)
                img = reader.read()
                if not img.isNull():
                    if img.width() > target_w or img.height() > target_h:
                        cx = max(0, (img.width() - target_w) // 2)
                        cy = max(0, (img.height() - target_h) // 2)
                        img = img.copy(cx, cy, min(target_w, img.width()), min(target_h, img.height()))
                    scaled = QtGui.QPixmap.fromImage(img)
                    scaled.setDevicePixelRatio(dpr)
                    if len(self._wp_thumb_cache) > 16:
                        self._wp_thumb_cache.clear()
                    self._wp_thumb_cache[cache_key] = scaled
            if scaled is not None and not scaled.isNull():
                self.wp_preview_lbl.setPixmap(scaled)
        else:
            self.wp_preview_lbl.setText(f"{wp_id}\n(Image preview)")

    def apply_selected_wallpaper(self) -> None:
        variant = self.wallpaper_combo.currentData() or "standard"
        self.run_operation(
            "Applying wallpaper…",
            partial(noxforge_ctl.manage_wallpaper, str(variant)),
            lambda res: self.statusChanged.emit(f"Wallpaper applied: {res.get('label')} ({res.get('wallpaperId')})"),
        )

    def toggle_union(self, action: str) -> None:
        def done(res: dict[str, Any]) -> None:
            self.refresh_state()
            mode_str = res.get("mode", "hybrid").upper()
            self.statusChanged.emit(
                f"Plasma 6.8 Union Engine: {mode_str} (widgetStyle={res.get('widgetStyle')}, unionStyle={res.get('unionStyle')})"
            )

        self.run_operation("Updating Union style…", partial(noxforge_ctl.manage_union, action), done)

    def toggle_kwin_csd(self, checked: bool) -> None:
        action = "enable" if checked else "disable"
        self.run_operation(
            "Updating KWin decoration rules…",
            partial(noxforge_ctl.manage_kwin_csd, action),
            lambda res: self.statusChanged.emit(
                f"KWin 6.8 CSD Harmonizer: {action.upper()} (decocolor={res.get('decoColor')})"
            ),
            self.refresh_after_error,
        )

    def apply_profile(self, profile: str) -> None:
        self.apply_desktop_setup(profile)

    def apply_full_active_setup(self) -> None:
        self.apply_desktop_setup(None)

    def apply_desktop_setup(self, profile: str | None) -> None:
        def work() -> tuple[str, str]:
            active = profile or noxforge_ctl.get_current_status().get("profile", "graphite")
            if active not in ("graphite", "obsidian"):
                active = "graphite"
            noxforge_ctl.apply_setup(active)
            return active, noxforge_ctl.get_current_status().get("accentHex", "#A3FF47")

        def done(result: tuple[str, str]) -> None:
            active, accent = result
            self.refresh_state()
            self.themeChanged.emit(active, accent)
            if profile is None:
                self.statusChanged.emit(f"Complete {active.upper()} setup applied (Theme, Icons, Cursors, Wallpaper)")
            else:
                self.statusChanged.emit(f"Profile activated: {active.upper()} (complete desktop synchronized)")

        self.run_operation("Applying desktop setup…", work, done)

    def apply_accent(self, accent: str) -> None:
        sync_wp = self.chk_sync_wallpaper.isChecked()
        self.run_operation(
            "Applying accent…",
            partial(noxforge_ctl.set_accent, accent, sync_wallpaper=sync_wp),
            lambda res: self.accent_applied(res, f"Accent color activated: {accent.upper()}"),
        )

    def apply_quick_custom_accent(self) -> None:
        hex_val = self.quick_custom_hex.text().strip().upper()
        try:
            noxforge_ctl.validate_custom_accent_contrast(hex_val)
        except Exception as err:
            self.statusChanged.emit(f"Invalid custom accent {hex_val}: {err}")
            return
        sync_wp = self.chk_sync_wallpaper.isChecked()
        self.run_operation(
            f"Applying custom accent {hex_val}…",
            partial(noxforge_ctl.set_accent, "custom", custom_hex=hex_val, sync_wallpaper=sync_wp),
            lambda res: self.accent_applied(res, f"Custom accent {hex_val} applied!"),
        )

    def extract_accent_from_wallpaper_dialog(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Select Wallpaper to Extract WCAG-AA Accent",
            str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.webp *.svg)",
        )
        if path:
            self.run_operation(
                "Extracting wallpaper accent…",
                partial(noxforge_ctl.set_accent, "", from_wallpaper=path, sync_wallpaper=self.chk_sync_wallpaper.isChecked()),
                lambda res: self.accent_applied(res, f"Extracted accent {res.get('hex')} from {Path(path).name}"),
            )

    def accent_applied(self, res: dict[str, Any], message: str) -> None:
        self.refresh_state()
        status = noxforge_ctl.get_current_status()
        self.themeChanged.emit(status.get("profile", "graphite"), res.get("hex") or status.get("accentHex", "#A3FF47"))
        self.statusChanged.emit(message)

    def refresh_presets(self) -> None:
        if not hasattr(self, "preset_combo"):
            return
        current = self.preset_combo.currentData()
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        presets = noxforge_core.load_presets()
        if not presets:
            self.preset_combo.addItem("(No saved presets)", "")
        else:
            for name, meta in sorted(presets.items()):
                prof = str(meta.get("profile", "graphite")).capitalize()
                acc = str(meta.get("accent", "lime"))
                self.preset_combo.addItem(f"{name} ({prof} · {acc})", name)
        if current:
            idx = self.preset_combo.findData(current)
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)
        self.preset_combo.blockSignals(False)

    def save_named_preset(self) -> None:
        import os

        name = self.preset_name_input.text().strip()
        if not name:
            self.statusChanged.emit("Enter a preset name before saving.")
            return
        if noxforge_core.get_preset(name) is not None and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            reply = QtWidgets.QMessageBox.question(
                self,
                "Overwrite Named Preset",
                f"A preset named '{name}' already exists. Overwrite it with the current settings?",
                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                QtWidgets.QMessageBox.StandardButton.No,
            )
            if reply != QtWidgets.QMessageBox.StandardButton.Yes:
                return
        def done(_res: dict[str, Any]) -> None:
            self.preset_name_input.clear()
            self.refresh_presets()
            self.statusChanged.emit(f"Saved named preset: {name}")

        self.run_operation("Saving preset…", partial(noxforge_ctl.manage_presets, "save", name=name), done)

    def apply_named_preset(self) -> None:
        name = str(self.preset_combo.currentData() or "").strip()
        if not name:
            self.statusChanged.emit("No saved preset selected.")
            return
        self.run_operation(
            "Applying preset…",
            partial(noxforge_ctl.manage_presets, "apply", name=name),
            lambda res: self.accent_applied({}, f"Applied named preset: {res.get('name', name)}"),
        )

    def delete_named_preset(self) -> None:
        name = str(self.preset_combo.currentData() or "").strip()
        if not name:
            return

        def done(_res: dict[str, Any]) -> None:
            self.refresh_presets()
            self.statusChanged.emit(f"Deleted named preset: {name}")

        self.run_operation("Deleting preset…", partial(noxforge_ctl.manage_presets, "delete", name=name), done)

    def on_time_changed(self) -> None:
        if self.sched_check.isChecked():
            self._sched_debounce_timer.start()

    def _commit_schedule_time_change(self) -> None:
        if self.sched_check.isChecked():
            self.toggle_schedule(True)

    def toggle_schedule(self, checked: bool) -> None:
        self._sched_debounce_timer.stop()
        action = "enable" if checked else "disable"
        dt = self.day_time.time().toString("HH:mm")
        nt = self.night_time.time().toString("HH:mm")

        def done(_res: dict[str, Any]) -> None:
            self.refresh_state()
            self.statusChanged.emit(f"Day/Night automation: {action.upper()} ({dt} / {nt})")

        self.run_operation(
            "Updating Day/Night schedule…",
            partial(noxforge_ctl.manage_schedule, action, day_time=dt, night_time=nt),
            done,
            self.refresh_after_error,
        )

    def apply_decoration_mode(self, mode: str) -> None:
        self._deco_border_timer.stop()
        border = str(self.deco_border_combo.currentData() or "tiny")

        def done(res: dict[str, Any]) -> None:
            self.refresh_state()
            self.statusChanged.emit(
                f"Decoration updated: {res.get('mode', mode).upper()} ({res.get('status', 'ok')})"
            )

        self.run_operation(
            f"Switching decoration to {mode}…",
            partial(noxforge_ctl.manage_decoration, mode=mode, border_size=border),
            done,
            self.refresh_after_error,
        )

    def apply_decoration_border(self) -> None:
        self._deco_border_timer.start()

    def _commit_decoration_border(self) -> None:
        border = str(self.deco_border_combo.currentData() or "tiny")

        def done(res: dict[str, Any]) -> None:
            self.refresh_state()
            self.statusChanged.emit(f"Decoration border set to {res.get('borderSize', border)}")

        self.run_operation(
            f"Updating decoration border ({border})…",
            partial(noxforge_ctl.manage_decoration, mode="status", border_size=border),
            done,
            self.refresh_after_error,
        )

    def refresh_after_error(self, error: str) -> None:
        self.refresh_state()
        self.statusChanged.emit(f"Could not update desktop settings: {error}")
