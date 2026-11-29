#!/usr/bin/env python3
"""NoxForge Control Center v6 - Qt 6 Graphical Hub.

Unifies profile switching (Graphite <-> Obsidian), 6-accent Forge matrix,
wallpaper accent extraction, named presets, live surface preview, real-time
self-theming, depth & opacity configuration, Flatpak overrides, Fastfetch
Kinetic Studio v2, reversible ecosystem deployment/restoration, and diagnostics.
"""

from __future__ import annotations

import argparse
import importlib.machinery
import importlib.util
import json
import shutil
import subprocess
import sys
from functools import partial
from pathlib import Path
from typing import Any, Callable

from PySide6 import QtCore, QtGui, QtSvg, QtWidgets

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
for _local in reversed((str(SCRIPT_DIR), str(ROOT / "tools"), str(ROOT))):
    if _local in sys.path:
        sys.path.remove(_local)
    sys.path.insert(0, _local)
for _fallback in ("/usr/share/noxforge", str(Path.home() / ".local/share/noxforge")):
    if _fallback not in sys.path:
        sys.path.append(_fallback)

import noxforge_core  # noqa: E402


def get_app_version() -> str:
    candidates = [
        ROOT / "VERSION",
        SCRIPT_DIR.parent / "VERSION",
        Path("/usr/share/noxforge/VERSION"),
    ]
    for p in candidates:
        if p.is_file():
            try:
                v = p.read_text(encoding="utf-8").strip()
                if v:
                    return v
            except Exception:
                pass
    return "21.0.6"


APP_VERSION = get_app_version()

# Load noxforge-ctl module
ctl_candidates = [
    ROOT / "tools/noxforge-ctl",
    SCRIPT_DIR / "noxforge-ctl",
    Path(shutil.which("noxforge-ctl") or "/usr/bin/noxforge-ctl"),
    Path.home() / ".local/bin/noxforge-ctl",
    Path("/usr/bin/noxforge-ctl"),
]
ctl_path = next((p for p in ctl_candidates if p.is_file()), None)
if not ctl_path:
    raise FileNotFoundError("Could not find noxforge-ctl executable")

loader_ctl = importlib.machinery.SourceFileLoader("noxforge_ctl", str(ctl_path))
spec_ctl = importlib.util.spec_from_loader("noxforge_ctl", loader_ctl)
assert spec_ctl and spec_ctl.loader
noxforge_ctl = importlib.util.module_from_spec(spec_ctl)
spec_ctl.loader.exec_module(noxforge_ctl)

# Load opacity_gui module
try:
    from tools import opacity_gui
except ImportError:
    try:
        import opacity_gui
    except ImportError:
        opacity_candidates = [
            ROOT / "tools/opacity_gui.py",
            SCRIPT_DIR / "opacity_gui.py",
            Path("/usr/share/noxforge/opacity_gui.py"),
            Path.home() / ".local/share/noxforge/opacity_gui.py",
        ]
        opacity_path = next((p for p in opacity_candidates if p.is_file()), None)
        if not opacity_path:
            raise FileNotFoundError("Could not find opacity_gui.py")
        loader_op = importlib.machinery.SourceFileLoader("opacity_gui", str(opacity_path))
        spec_op = importlib.util.spec_from_loader("opacity_gui", loader_op)
        assert spec_op and spec_op.loader
        opacity_gui = importlib.util.module_from_spec(spec_op)
        spec_op.loader.exec_module(opacity_gui)

STYLE_SHEET = noxforge_core.build_qt_stylesheet()


class CommandWorker(QtCore.QThread):
    """Run one operation without accessing widgets from the worker thread."""

    def __init__(self, action: Callable[[], Any], parent: QtCore.QObject) -> None:
        super().__init__(parent)
        self.action = action
        self.result: Any = None
        self.error: str | None = None

    def run(self) -> None:
        try:
            self.result = self.action()
        except Exception as err:
            self.error = str(err) or type(err).__name__


class OperationRunner(QtCore.QObject):
    busyChanged = QtCore.Signal(str)

    def __init__(self, parent: QtCore.QObject) -> None:
        super().__init__(parent)
        self.worker: CommandWorker | None = None

    def run(
        self,
        message: str,
        action: Callable[[], Any],
        on_done: Callable[[Any], None],
        on_error: Callable[[str], None],
    ) -> bool:
        if self.worker is not None:
            return False
        self._on_done = on_done
        self._on_error = on_error
        self.worker = CommandWorker(action, self)
        self.worker.finished.connect(self._finish, QtCore.Qt.ConnectionType.QueuedConnection)
        self.busyChanged.emit(message)
        self.worker.start()
        return True

    @QtCore.Slot()
    def _finish(self) -> None:
        worker = self.worker
        assert worker is not None
        try:
            if worker.error is None:
                try:
                    self._on_done(worker.result)
                except Exception as err:
                    self._on_error(str(err))
            else:
                self._on_error(worker.error)
        finally:
            del self._on_done, self._on_error
            worker.deleteLater()
            self.worker = None
            self.busyChanged.emit("")


class OperationTab(QtWidgets.QWidget):
    statusChanged = QtCore.Signal(str)

    def __init__(self, parent: QtWidgets.QWidget | None, operations: OperationRunner | None) -> None:
        super().__init__(parent)
        self.operations = operations if operations is not None else OperationRunner(self)

    def run_operation(
        self,
        message: str,
        action: Callable[[], Any],
        on_done: Callable[[Any], None],
        on_error: Callable[[str], None] | None = None,
    ) -> bool:
        return self.operations.run(
            message, action, on_done,
            on_error or (lambda error: self.statusChanged.emit(f"{message} Failed: {error}")),
        )


class ProfileAccentTab(OperationTab):
    themeChanged = QtCore.Signal(str, str)

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        operations: OperationRunner | None = None,
    ) -> None:
        super().__init__(parent, operations)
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
        desc.setStyleSheet("color: #A6B4B9; margin-bottom: 8px;")
        p_layout.addWidget(desc)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_graphite = QtWidgets.QPushButton("NoxForge Graphite (Standard)")
        self.btn_graphite.setMinimumHeight(44)
        self.btn_graphite.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_DesktopIcon))
        self.btn_graphite.clicked.connect(lambda: self.apply_profile("graphite"))

        self.btn_obsidian = QtWidgets.QPushButton("NoxForge Obsidian (OLED)")
        self.btn_obsidian.setMinimumHeight(44)
        self.btn_obsidian.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_DesktopIcon))
        self.btn_obsidian.clicked.connect(lambda: self.apply_profile("obsidian"))

        btn_row.addWidget(self.btn_graphite)
        btn_row.addWidget(self.btn_obsidian)
        p_layout.addLayout(btn_row)

        # 1-Click Full Setup Action
        setup_row = QtWidgets.QHBoxLayout()
        self.setup_full_btn = QtWidgets.QPushButton("  ⚡  Apply Complete Setup (Global Theme, Icons, Cursors && Wallpaper)")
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

        self.timer_status_badge = QtWidgets.QLabel("○ TIMER INACTIVE")
        self.timer_status_badge.setAccessibleName("Systemd Timer Status")

        s_layout.addWidget(day_lbl)
        s_layout.addWidget(self.day_time)
        s_layout.addWidget(night_lbl)
        s_layout.addWidget(self.night_time)
        s_layout.addWidget(self.timer_status_badge)
        s_layout.addStretch()
        layout.addWidget(sched_group)

        layout.addStretch()
        scroll.setWidget(container)
        root_layout.addWidget(scroll)
        self.refresh_state()

    def play_test_shake(self) -> None:
        status = noxforge_ctl.get_current_status()
        profile = status.get("profile", "graphite")
        pal = noxforge_core.resolve_accent_palette(status.get("accentHex", "#A3FF47"), is_obsidian=(profile == "obsidian"))
        acc = pal["accent"]
        surf_sel = pal["surfaceSelected"]

        prev_anim = getattr(self, "_shake_anim", None)
        if prev_anim is not None and prev_anim.state() == QtCore.QAbstractAnimation.State.Running:
            prev_anim.stop()
            if hasattr(self, "_test_box_orig_rect"):
                self.test_box.setGeometry(self._test_box_orig_rect)
        orig_rect = self.test_box.geometry()
        self._test_box_orig_rect = orig_rect
        anim = QtCore.QSequentialAnimationGroup(self)
        for dx, dur in [(-8, 40), (8, 40), (-4, 40), (4, 40), (0, 60)]:
            step = QtCore.QPropertyAnimation(self.test_box, b"geometry")
            step.setDuration(dur)
            step.setStartValue(self.test_box.geometry())
            target_rect = QtCore.QRect(orig_rect.x() + dx, orig_rect.y(), orig_rect.width(), orig_rect.height())
            step.setEndValue(target_rect)
            anim.addAnimation(step)
        self.test_box.setStyleSheet(
            f"background-color: {surf_sel}; border: 2px solid {acc}; border-radius: 5px; "
            f"color: {acc}; padding: 6px 12px; font-size: 12px; font-weight: bold;"
        )
        def restore():
            self.test_box.setStyleSheet("")
            self.test_box.setGeometry(orig_rect)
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
        pix = QtGui.QPixmap(size, size)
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
            sheet = QtGui.QPixmap(size, size * frame_count)
            sheet.fill(QtCore.Qt.GlobalColor.transparent)
            painter = QtGui.QPainter(sheet)
            renderer.render(painter)
            painter.end()
            return sheet.copy(0, (sprite_frame % frame_count) * size, size, size)
        painter = QtGui.QPainter(pix)
        renderer.render(painter)
        painter.end()
        return pix

    def _sync_anim_timer(self) -> None:
        if not hasattr(self, "kinetic_timer"):
            return
        is_obs = getattr(self, "_active_profile", "graphite") == "obsidian"
        badge_bg = "#05080A" if is_obs else "#10191F"
        cyan_bg = "#08141A" if is_obs else "#16242C"
        anim_on = bool(self.anim_toggle.isChecked())
        if anim_on and not self.reduced_motion_active:
            if not self.kinetic_timer.isActive():
                self.kinetic_timer.start()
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
            self.btn_obsidian.setStyleSheet(active_btn_style)
            self.btn_graphite.setStyleSheet(inactive_btn_style)
        else:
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
        acc = accent_hex or "#A3FF47"

        self.swatch_bg.setText(f"BG {bg_hex}")
        self.swatch_bg.setStyleSheet(f"background-color: {bg_hex}; color: #A6B4B9; border: 1px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_surf.setText(f"SURF {surf_hex}")
        self.swatch_surf.setStyleSheet(f"background-color: {surf_hex}; color: #E8F0F2; border: 1px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_border.setText(f"BORDER {border_hex}")
        self.swatch_border.setStyleSheet(f"background-color: #1A2832; color: #E8F0F2; border: 2px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_text.setText(f"TEXT {text_hex}")
        self.swatch_text.setStyleSheet(f"background-color: #1A2832; color: {text_hex}; border: 1px solid {border_hex}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        self.swatch_accent.setText(f"ACCENT {acc}")
        self.swatch_accent.setStyleSheet(f"background-color: {acc}; color: #0D1419; border: 1px solid {acc}; border-radius: 4px; font-size: 10px; font-weight: 700; padding: 2px 6px;")

        try:
            cg, co = noxforge_ctl.validate_custom_accent_contrast(acc)
            ratio = co if is_obs else cg
            wcag_tier = "WCAG AAA" if ratio >= 7.0 else ("WCAG AA" if ratio >= 4.5 else "LOW")
            self.contrast_badge.setText(f"● {ratio:.2f}:1 ({wcag_tier})")
            badge_color = "#A3FF47" if ratio >= 4.5 else "#FF5555"
            bg_badge = "#192D1E" if ratio >= 4.5 else "#2D1919"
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
            pix = QtGui.QPixmap(str(img_path))
            if not pix.isNull():
                scaled = pix.scaled(
                    self.wp_preview_lbl.size(),
                    QtCore.Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    QtCore.Qt.TransformationMode.SmoothTransformation,
                )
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
        name = self.preset_name_input.text().strip()
        if not name:
            self.statusChanged.emit("Enter a preset name before saving.")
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
            self.toggle_schedule(True)

    def toggle_schedule(self, checked: bool) -> None:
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

    def refresh_after_error(self, error: str) -> None:
        self.refresh_state()
        self.statusChanged.emit(f"Could not update desktop settings: {error}")


class HealthTab(OperationTab):
    themeChanged = QtCore.Signal(str, str)

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        operations: OperationRunner | None = None,
    ) -> None:
        super().__init__(parent, operations)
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
        layout.setSpacing(14)

        header = QtWidgets.QLabel("NoxForge System Health && Ecosystem Status")
        header.setStyleSheet("font-size: 15px; font-weight: bold; color: #E8F0F2;")
        layout.addWidget(header)

        # Visual Health Summary Badges
        badges_row = QtWidgets.QHBoxLayout()
        badges_row.setSpacing(8)
        self.badge_core = QtWidgets.QLabel("Core: Checking")
        self.badge_palette = QtWidgets.QLabel("Palette: Checking")
        self.badge_gtk = QtWidgets.QLabel("GTK/Libadwaita: Checking")
        self.badge_flatpak = QtWidgets.QLabel("Flatpak: Checking")
        self.badge_eco = QtWidgets.QLabel("Ecosystem: Checking")
        self.badge_union = QtWidgets.QLabel("Union 6.8: Checking")
        self.badge_wayland = QtWidgets.QLabel("Wayland 6.8: Checking")
        self.badge_icons = QtWidgets.QLabel("Icons: Checking")
        for b in (
            self.badge_core,
            self.badge_palette,
            self.badge_gtk,
            self.badge_flatpak,
            self.badge_eco,
            self.badge_union,
            self.badge_wayland,
            self.badge_icons,
        ):
            b.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            b.setStyleSheet(
                "background-color: #141E25; border: 1px solid #2F414B; border-radius: 5px; "
                "padding: 6px 10px; font-size: 11px; font-weight: 700; color: #A6B4B9;"
            )
            badges_row.addWidget(b, stretch=1)
        layout.addLayout(badges_row)

        self.info_text = QtWidgets.QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMinimumHeight(240)
        layout.addWidget(self.info_text)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_refresh = QtWidgets.QPushButton("Run Health Check (Doctor)")
        self.btn_refresh.clicked.connect(self.run_doctor)
        self.btn_sync = QtWidgets.QPushButton("Synchronize && Remediate Desktop")
        self.btn_sync.setObjectName("applyButton")
        self.btn_sync.clicked.connect(self.align_desktop)

        btn_row.addWidget(self.btn_refresh)
        btn_row.addWidget(self.btn_sync)
        layout.addLayout(btn_row)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

        self.doctor_requested = False

    @staticmethod
    def _style_health_badge(badge: QtWidgets.QLabel, text: str, ok: bool) -> None:
        color = "#A3FF47" if ok else "#FBBF24"
        bg = "#192D1E" if ok else "#261D0E"
        badge.setText(text)
        badge.setStyleSheet(
            f"background-color: {bg}; border: 1px solid {color}; border-radius: 5px; "
            f"padding: 6px 10px; font-size: 11px; font-weight: 700; color: {color};"
        )

    @staticmethod
    def read_doctor_report() -> dict[str, Any]:
        doctor_candidates = [
            ROOT / "tools/noxforge-doctor",
            SCRIPT_DIR / "noxforge-doctor",
            Path(shutil.which("noxforge-doctor") or "/usr/bin/noxforge-doctor"),
            Path.home() / ".local/bin/noxforge-doctor",
            Path("/usr/bin/noxforge-doctor"),
        ]
        tool_doctor = next((p for p in doctor_candidates if p.is_file()), None)
        if tool_doctor is None:
            raise FileNotFoundError("Could not find noxforge-doctor utility.")
        try:
            result = subprocess.run(
                [sys.executable, str(tool_doctor), "--json"],
                capture_output=True, text=True, check=False, timeout=15,
            )
        except subprocess.TimeoutExpired as err:
            raise RuntimeError("Health check timed out after 15 seconds.") from err
        # Doctor returns 1 with a valid JSON report when it detects issues.
        if result.returncode not in (0, 1) or not result.stdout:
            raise RuntimeError(result.stderr.strip() or f"Doctor exited with status {result.returncode}.")
        data = json.loads(result.stdout)
        if not isinstance(data, dict):
            raise ValueError("Doctor returned an invalid JSON report.")
        return data

    def run_doctor(self) -> None:
        if self.run_operation(
            "Running Doctor…", self.read_doctor_report, self.show_doctor_report, self.show_doctor_error,
        ):
            self.doctor_requested = True
            self.info_text.setPlainText("Running NoxForge Doctor…")

    def show_doctor_error(self, error: str) -> None:
        message = f"Could not execute noxforge-doctor: {error}"
        self.info_text.setPlainText(message)
        self.statusChanged.emit(message)

    def show_doctor_report(self, data: dict[str, Any]) -> None:
        status = data.get("status", "ok")
        missing = data.get("missing", [])
        edition = data.get("edition", {}).get("kind", "complete-system")
        eco = data.get("ecosystem", {})
        flatpak = eco.get("flatpakThemesOverride", "ok")
        palette_sync = data.get("paletteSynchronization", {}).get("status", "synchronized")
        gtk_chain = data.get("gtkChainStatus", {}).get("status", "ok")
        core_status = data.get("noxforgeCoreStatus", "ok")
        eco_state = data.get("ecosystemState", {})

        self._style_health_badge(self.badge_core, f"● Core: {core_status.upper()}", core_status == "ok")
        self._style_health_badge(self.badge_palette, f"● Palette: {palette_sync.upper()}", palette_sync != "desynchronized")
        self._style_health_badge(self.badge_gtk, f"● GTK/Adw: {gtk_chain.upper()}", gtk_chain == "ok")
        self._style_health_badge(self.badge_flatpak, f"● Flatpak: {flatpak.upper()}", flatpak in ("ok", "configured"))
        self._style_health_badge(self.badge_eco, "● Ecosystem: REVERSIBLE", bool(eco_state.get("reversible", True)))
        union_info = data.get("unionStyleStatus", {})
        union_ok = union_info.get("status") == "ok"
        union_mode = union_info.get("mode", "hybrid").upper()
        self._style_health_badge(self.badge_union, f"● Union 6.8: {union_mode}", union_ok)
        wayland_info = data.get("waylandCompositor", {})
        wayland_ok = bool(wayland_info.get("waylandNative", True))
        self._style_health_badge(self.badge_wayland, f"● Wayland 6.8: {'OK' if wayland_ok else 'CHECK'}", wayland_ok)
        icon_matrix = data.get("iconLevelMatrix", {})
        icons_ok = icon_matrix.get("status") == "ok"
        self._style_health_badge(self.badge_icons, f"● Icons: {'Verified' if icons_ok else 'CHECK'}", icons_ok)

        text = "=== NOXFORGE DOCTOR REPORT ===\n"
        text += f"Schema Version: {data.get('schemaVersion', 14)}\n"
        text += f"Status: {status.upper()}\n"
        text += f"Edition: {edition}\n"
        text += f"Package Version: {data.get('packageVersion') or 'local / source'}\n"
        text += f"Core Library (noxforge_core.py): {core_status.upper()}\n"
        text += f"Palette Synchronization: {palette_sync.upper()}\n"
        sheets_info = icon_matrix.get("plasmaIconSheets", {})
        sheets_count = sheets_info.get("standard", 0) if isinstance(sheets_info, dict) else sheets_info
        text += (
            f"Kinetic Icon Matrix: {icon_matrix.get('status', 'unknown').upper()} "
            f"(Battery {icon_matrix.get('batteryLevels', 0)}, "
            f"Wi-Fi {icon_matrix.get('wifiLevels', 0)}, "
            f"Sheets {sheets_count})\n"
        )
        text += f"Union Style Engine (Plasma 6.8): {union_info.get('status', 'ok').upper()} ({union_mode})\n"
        text += f"Wayland Compositor Target: {wayland_info.get('targetPlasma', '>=6.8')} ({wayland_info.get('sessionType', 'wayland')})\n"
        text += f"GTK 3/4 & Libadwaita Chain: {gtk_chain.upper()}\n"
        text += f"Flatpak Themes Override: {flatpak}\n"
        if "qtStyleLoadable" in data:
            text += f"Qt 6 Native Style Loadable: {data['qtStyleLoadable'].get('status', 'unknown').upper()}\n"
        if "kwinBlurStatus" in data:
            text += f"KWin Blur Status: {data['kwinBlurStatus'].get('status', 'unknown').upper()}\n"
        if "dayNightTimerStatus" in data:
            text += f"Day/Night Timer: {data['dayNightTimerStatus'].get('status', 'unknown').upper()}\n"
        text += f"Missing Components: {len(missing)}\n"
        if missing:
            text += "  - " + "\n  - ".join(missing) + "\n"
        self.info_text.setPlainText(text)
        self.statusChanged.emit("Health check completed.")

    def align_desktop(self) -> None:
        def work() -> tuple[str, str, dict[str, Any] | str]:
            profile = noxforge_ctl.get_current_status().get("profile", "graphite")
            if profile not in ("graphite", "obsidian"):
                profile = "graphite"
            noxforge_ctl.sync_desktop(profile)
            accent = noxforge_ctl.get_current_status().get("accentHex", "#A3FF47")
            try:
                return profile, accent, self.read_doctor_report()
            except Exception as err:
                return profile, accent, str(err)

        def done(result: tuple[str, str, dict[str, Any] | str]) -> None:
            profile, accent, report = result
            self.themeChanged.emit(profile, accent)
            self.doctor_requested = True
            if isinstance(report, str):
                self.show_doctor_error(report)
            else:
                self.show_doctor_report(report)
                self.statusChanged.emit(f"Desktop successfully synchronized to {profile.upper()}!")

        self.run_operation("Synchronizing desktop…", work, done)


class AccessibilityTab(OperationTab):
    themeChanged = QtCore.Signal(str, str)
    motionChanged = QtCore.Signal(bool)

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        operations: OperationRunner | None = None,
    ) -> None:
        super().__init__(parent, operations)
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

        # Reduced Motion Section
        motion_group = QtWidgets.QGroupBox("Reduced Motion && Focus Indicators (WCAG 2.2.2 / 2.3.3)")
        m_layout = QtWidgets.QVBoxLayout(motion_group)

        m_desc = QtWidgets.QLabel(
            "Configure accessible kinetic motion policies across Plasma lock screens, "
            "SDDM greeters, and KWin TabBox switchers. When reduced motion is active, "
            "dynamic spring shakes are replaced by high-contrast static 220ms edge-flash borders."
        )
        m_desc.setWordWrap(True)
        m_desc.setStyleSheet("color: #A6B4B9; margin-bottom: 8px;")
        m_layout.addWidget(m_desc)

        # System-Wide Reduced Motion Live Toggle
        toggle_row = QtWidgets.QHBoxLayout()
        self.chk_reduced_motion = QtWidgets.QCheckBox("Enable System-Wide Reduced Motion (0ms animations, static focus rings)")
        self.chk_reduced_motion.setAccessibleName("Enable System-Wide Reduced Motion")
        self.chk_reduced_motion.setStyleSheet("font-weight: 600;")
        self.chk_reduced_motion.toggled.connect(self.toggle_reduced_motion)

        self.motion_status_badge = QtWidgets.QLabel("Mode: STANDARD KINETIC")
        self.motion_status_badge.setStyleSheet(
            "background-color: #16242C; color: #22D3EE; border: 1px solid #22D3EE; "
            "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
        )
        toggle_row.addWidget(self.chk_reduced_motion)
        toggle_row.addStretch()
        toggle_row.addWidget(self.motion_status_badge)
        m_layout.addLayout(toggle_row)

        # Simulation preview box
        sim_row = QtWidgets.QHBoxLayout()
        self.sim_input = QtWidgets.QLineEdit("Authentication Error Indicator")
        self.sim_input.setReadOnly(True)
        self.sim_input.setAccessibleName("Simulation preview box")
        self.sim_input.setStyleSheet(
            "background-color: #10191F; border: 1px solid #2F414B; border-radius: 5px; "
            "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
        )
        self.btn_sim_kinetic = QtWidgets.QPushButton("Test Kinetic Shake (Standard)")
        self.btn_sim_kinetic.clicked.connect(self.play_kinetic_shake)
        self.btn_sim_edge = QtWidgets.QPushButton("Test Static Edge-Flash (Reduced Motion)")
        self.btn_sim_edge.setStyleSheet("background-color: #1A2832; border: 1px solid #A3FF47; color: #A3FF47; font-weight: bold;")
        self.btn_sim_edge.clicked.connect(self.play_edge_flash)

        sim_row.addWidget(self.sim_input, stretch=1)
        sim_row.addWidget(self.btn_sim_kinetic)
        sim_row.addWidget(self.btn_sim_edge)
        m_layout.addLayout(sim_row)
        layout.addWidget(motion_group)

        # Custom Accent WCAG AA Calculator Section
        accent_group = QtWidgets.QGroupBox("Custom Accent WCAG AA Contrast Calculator")
        a_layout = QtWidgets.QVBoxLayout(accent_group)

        a_desc = QtWidgets.QLabel(
            "Test and apply custom accent colors. Enforces a minimum 4.5:1 contrast ratio against "
            "both dark graphite surfaces (#141E25) and pure OLED obsidian (#000000):"
        )
        a_desc.setWordWrap(True)
        a_desc.setStyleSheet("color: #A6B4B9; margin-bottom: 8px;")
        a_layout.addWidget(a_desc)

        input_row = QtWidgets.QHBoxLayout()
        self.hex_input = QtWidgets.QLineEdit("#A3FF47")
        self.hex_input.setPlaceholderText("#RRGGBB (e.g. #A3FF47)")
        self.hex_input.setMaxLength(7)
        self.hex_input.setAccessibleName("Custom Hex Input")
        self.hex_input.textChanged.connect(self.update_contrast_readout)

        self.btn_pick_color = QtWidgets.QPushButton("Pick Color…")
        self.btn_pick_color.setAccessibleName("Pick Custom Accent Color")
        self.btn_pick_color.clicked.connect(self.open_color_picker)

        self.color_swatch = QtWidgets.QLabel("  PREVIEW  ")
        self.color_swatch.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.color_swatch.setStyleSheet("background-color: #A3FF47; color: #0D1419; font-weight: bold; border-radius: 4px; padding: 6px 12px;")

        self.btn_apply_custom = QtWidgets.QPushButton("Apply Custom Accent")
        self.btn_apply_custom.clicked.connect(self.apply_custom_accent)

        input_row.addWidget(QtWidgets.QLabel("Custom Hex:"))
        input_row.addWidget(self.hex_input)
        input_row.addWidget(self.btn_pick_color)
        input_row.addWidget(self.color_swatch)
        input_row.addWidget(self.btn_apply_custom)
        a_layout.addLayout(input_row)

        self.contrast_label = QtWidgets.QLabel("Contrast: Graphite 13.65:1 (PASS) | Obsidian 16.95:1 (PASS)")
        self.contrast_label.setStyleSheet("color: #A3FF47; font-weight: 600; margin-top: 6px;")
        a_layout.addWidget(self.contrast_label)

        layout.addWidget(accent_group)
        layout.addStretch()

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

        self.refresh_state()

    def refresh_state(self, profile: str | None = None) -> None:
        if profile is None:
            status = noxforge_ctl.get_current_status()
            profile = status.get("profile", "graphite")
        self._active_profile = profile
        is_obs = profile == "obsidian"
        sunken_bg = "#05080A" if is_obs else "#10191F"
        self.sim_input.setStyleSheet(
            f"background-color: {sunken_bg}; border: 1px solid #2F414B; border-radius: 5px; "
            "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
        )
        if hasattr(noxforge_ctl, "manage_motion"):
            mot = noxforge_ctl.manage_motion("status")
            is_red = bool(mot.get("reducedMotion", False))
            self.chk_reduced_motion.blockSignals(True)
            self.chk_reduced_motion.setChecked(is_red)
            self.chk_reduced_motion.blockSignals(False)
            self._update_motion_badge(is_red)

    def _update_motion_badge(self, is_reduced: bool) -> None:
        is_obs = getattr(self, "_active_profile", "graphite") == "obsidian"
        cyan_bg = "#08141A" if is_obs else "#16242C"
        if is_reduced:
            self.motion_status_badge.setText("● Mode: REDUCED MOTION (0ms)")
            self.motion_status_badge.setStyleSheet(
                "background-color: #192D1E; color: #A3FF47; border: 1px solid #A3FF47; "
                "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )
        else:
            self.motion_status_badge.setText("● Mode: STANDARD KINETIC")
            self.motion_status_badge.setStyleSheet(
                f"background-color: {cyan_bg}; color: #22D3EE; border: 1px solid #22D3EE; "
                "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )

    def toggle_reduced_motion(self, checked: bool) -> None:
        action = "reduced" if checked else "standard"

        def done(_res: dict[str, Any]) -> None:
            self._update_motion_badge(checked)
            self.motionChanged.emit(checked)
            self.statusChanged.emit(f"Motion policy set to: {action.upper()}")

        def failed(error: str) -> None:
            self.refresh_state()
            self.statusChanged.emit(f"Could not update motion policy: {error}")

        self.run_operation("Updating motion policy…", partial(noxforge_ctl.manage_motion, action), done, failed)

    def open_color_picker(self) -> None:
        initial = QtGui.QColor(self.hex_input.text().strip() or "#A3FF47")
        chosen = QtWidgets.QColorDialog.getColor(initial, self, "Select Custom Accent Color")
        if chosen.isValid():
            self.hex_input.setText(chosen.name().upper())

    def play_kinetic_shake(self) -> None:
        prev_anim = getattr(self, "_sim_shake_anim", None)
        if prev_anim is not None and prev_anim.state() == QtCore.QAbstractAnimation.State.Running:
            prev_anim.stop()
            if hasattr(self, "_sim_orig_geom"):
                self.sim_input.setGeometry(self._sim_orig_geom)
        orig = self.sim_input.geometry()
        self._sim_orig_geom = orig
        anim = QtCore.QSequentialAnimationGroup(self)
        for dx, dur in [(-8, 40), (8, 40), (-4, 40), (4, 40), (0, 60)]:
            step = QtCore.QPropertyAnimation(self.sim_input, b"geometry")
            step.setDuration(dur)
            step.setStartValue(self.sim_input.geometry())
            step.setEndValue(QtCore.QRect(orig.x() + dx, orig.y(), orig.width(), orig.height()))
            anim.addAnimation(step)
        self.sim_input.setStyleSheet(
            "background-color: #2D1418; border: 2px solid #FF5555; border-radius: 5px; "
            "color: #FF7777; padding: 8px 12px; font-size: 13px; font-weight: bold;"
        )
        def restore():
            sunken_bg = "#05080A" if getattr(self, "_active_profile", "graphite") == "obsidian" else "#10191F"
            self.sim_input.setStyleSheet(
                f"background-color: {sunken_bg}; border: 1px solid #2F414B; border-radius: 5px; "
                "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
            )
            self.sim_input.setGeometry(orig)
        anim.finished.connect(restore)
        self._sim_shake_anim = anim
        anim.start()
        self.statusChanged.emit("Simulating kinetic spring shake (220ms)...")

    def play_edge_flash(self) -> None:
        sunken_bg = "#05080A" if getattr(self, "_active_profile", "graphite") == "obsidian" else "#10191F"
        self.sim_input.setStyleSheet(
            f"background-color: {sunken_bg}; border: 2px solid #FF5555; border-radius: 5px; "
            "color: #FF5555; padding: 8px 12px; font-size: 13px; font-weight: bold;"
        )
        def restore():
            bg = "#05080A" if getattr(self, "_active_profile", "graphite") == "obsidian" else "#10191F"
            self.sim_input.setStyleSheet(
                f"background-color: {bg}; border: 1px solid #2F414B; border-radius: 5px; "
                "color: #E8F0F2; padding: 8px 12px; font-size: 13px;"
            )
        QtCore.QTimer.singleShot(220, restore)
        self.statusChanged.emit("Simulating static edge-flash indicator (220ms, 0px translation)...")

    def update_contrast_readout(self, hex_text: str) -> None:
        clean = hex_text.strip()
        if len(clean) == 7 and clean.startswith("#"):
            try:
                cg, co = noxforge_ctl.validate_custom_accent_contrast(clean)
                self.color_swatch.setStyleSheet(f"background-color: {clean}; color: #0D1419; font-weight: bold; border-radius: 4px; padding: 6px 12px;")
                self.contrast_label.setText(f"Contrast: Graphite {cg:.2f}:1 (PASS) | Obsidian {co:.2f}:1 (PASS)")
                self.contrast_label.setStyleSheet("color: #A3FF47; font-weight: 600; margin-top: 6px;")
                self.btn_apply_custom.setEnabled(True)
            except Exception as err:
                self.contrast_label.setText(f"FAIL: {err}")
                self.contrast_label.setStyleSheet("color: #FF5555; font-weight: 600; margin-top: 6px;")
                self.btn_apply_custom.setEnabled(False)
        else:
            self.contrast_label.setText("Enter valid 7-character hex code (e.g. #A3FF47)")
            self.contrast_label.setStyleSheet("color: #A6B4B9; margin-top: 6px;")
            self.btn_apply_custom.setEnabled(False)

    def apply_custom_accent(self) -> None:
        clean = self.hex_input.text().strip()

        def done(_res: dict[str, Any]) -> None:
            status = noxforge_ctl.get_current_status()
            self.themeChanged.emit(status.get("profile", "graphite"), clean.upper())
            self.statusChanged.emit(f"Custom accent applied: {clean}")

        self.run_operation("Applying custom accent…", partial(noxforge_ctl.set_accent, "custom", custom_hex=clean), done)


class EcosystemTab(OperationTab):

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        operations: OperationRunner | None = None,
    ) -> None:
        super().__init__(parent, operations)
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
        layout.setSpacing(12)

        header = QtWidgets.QLabel("Developer Tools, Reversible Ecosystem && Flatpak")
        header.setStyleSheet("font-size: 15px; font-weight: bold; color: #E8F0F2;")
        layout.addWidget(header)

        desc = QtWidgets.QLabel(
            "Synchronize NoxForge themes with external developer applications, editors, and terminals. "
            "Deployments automatically create .noxforge.bak backups and stay synchronized when switching profiles or accents."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #A6B4B9; margin-bottom: 4px;")
        layout.addWidget(desc)

        # Flatpak Theme & Libadwaita Override Card
        self.flatpak_group = QtWidgets.QGroupBox("Flatpak && Libadwaita Sandbox Theme Access")
        fp_layout = QtWidgets.QHBoxLayout(self.flatpak_group)
        self.flatpak_status_lbl = QtWidgets.QLabel("Status: Checking...")
        self.flatpak_status_lbl.setStyleSheet("color: #A6B4B9; font-weight: 600;")
        self.btn_flatpak_enable = QtWidgets.QPushButton("Enable Flatpak Override")
        self.btn_flatpak_enable.setAccessibleName("Enable Flatpak Override")
        self.btn_flatpak_enable.clicked.connect(lambda: self.toggle_flatpak("enable"))
        self.btn_flatpak_disable = QtWidgets.QPushButton("Disable Override")
        self.btn_flatpak_disable.setAccessibleName("Disable Flatpak Override")
        self.btn_flatpak_disable.clicked.connect(lambda: self.toggle_flatpak("disable"))

        fp_layout.addWidget(self.flatpak_status_lbl, stretch=1)
        fp_layout.addWidget(self.btn_flatpak_enable)
        fp_layout.addWidget(self.btn_flatpak_disable)
        layout.addWidget(self.flatpak_group)

        # Fastfetch Kinetic Studio v2 Preset Selector (v21)
        self.fastfetch_group = QtWidgets.QGroupBox("Fastfetch Kinetic Studio v2")
        ff_layout = QtWidgets.QHBoxLayout(self.fastfetch_group)
        ff_lbl = QtWidgets.QLabel("Terminal Telemetry Preset:")
        ff_lbl.setStyleSheet("color: #A6B4B9;")
        self.fastfetch_combo = QtWidgets.QComboBox()
        self.fastfetch_combo.setAccessibleName("Fastfetch Preset Selector")
        self.fastfetch_combo.addItem("Main Studio (Balanced ANSI Logo + Telemetry)", "main")
        self.fastfetch_combo.addItem("Cyber Telemetry (Full GPU/WM/Theme Matrix)", "cyber")
        self.fastfetch_combo.addItem("Minimal Forge (Compact Clean Readout)", "minimal")
        self.btn_fastfetch_apply = QtWidgets.QPushButton("Apply Fastfetch Preset")
        self.btn_fastfetch_apply.setAccessibleName("Apply Fastfetch Preset")
        self.btn_fastfetch_apply.clicked.connect(self.apply_fastfetch_preset)
        ff_layout.addWidget(ff_lbl)
        ff_layout.addWidget(self.fastfetch_combo, stretch=1)
        ff_layout.addWidget(self.btn_fastfetch_apply)
        layout.addWidget(self.fastfetch_group)

        # Live Search Filter for Ecosystem v4 (25 tools)
        search_row = QtWidgets.QHBoxLayout()
        search_lbl = QtWidgets.QLabel("Filter:")
        search_lbl.setStyleSheet("color: #A6B4B9;")
        self.search_input = QtWidgets.QLineEdit()
        self.search_input.setPlaceholderText("Search 25 ecosystem apps (e.g. neovim, firefox, bat, delta, wofi)…")
        self.search_input.setAccessibleName("Filter Ecosystem Applications")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.filter_ecosystem_table)
        search_row.addWidget(search_lbl)
        search_row.addWidget(self.search_input, stretch=1)
        layout.addLayout(search_row)

        # Table for ecosystem apps
        self.table = QtWidgets.QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Application", "Status", "Theme Installed", "Deploy", "Restore Backup"])
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        # Buttons row
        btn_row = QtWidgets.QHBoxLayout()
        self.btn_apply_all = QtWidgets.QPushButton("Deploy All Detected Themes")
        self.btn_apply_all.setObjectName("applyButton")
        self.btn_apply_all.setMinimumHeight(36)
        self.btn_apply_all.clicked.connect(self.apply_all_detected)

        self.btn_restore_all = QtWidgets.QPushButton("Restore All Backups")
        self.btn_restore_all.setAccessibleName("Restore All Backups")
        self.btn_restore_all.setMinimumHeight(36)
        self.btn_restore_all.clicked.connect(self.restore_all_backups)

        self.btn_refresh = QtWidgets.QPushButton("Refresh Status")
        self.btn_refresh.setMinimumHeight(36)
        self.btn_refresh.clicked.connect(self.refresh_table)

        btn_row.addWidget(self.btn_apply_all)
        btn_row.addWidget(self.btn_restore_all)
        btn_row.addWidget(self.btn_refresh)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

        self.refresh_table()

    def apply_fastfetch_preset(self) -> None:
        preset = str(self.fastfetch_combo.currentData() or "main")
        self.run_operation(
            "Applying Fastfetch preset…",
            partial(noxforge_ctl.manage_fastfetch, preset=preset, action="apply"),
            lambda res: self.show_ecosystem_result(f"Fastfetch preset applied: {res.get('preset', preset).upper()}"),
        )

    def filter_ecosystem_table(self, query: str) -> None:
        needle = query.strip().lower()
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            haystack = ((item.text() if item else "") + " " + (item.toolTip() if item else "")).lower()
            self.table.setRowHidden(row, bool(needle) and needle not in haystack)

    def toggle_flatpak(self, action: str) -> None:
        self.run_operation(
            "Updating Flatpak override…",
            partial(noxforge_ctl.manage_flatpak, action),
            lambda res: self.show_ecosystem_result(f"Flatpak override {action}: {res.get('status')}"),
        )

    def refresh_table(self) -> None:
        fp_info = noxforge_ctl.manage_flatpak("status") if hasattr(noxforge_ctl, "manage_flatpak") else {"status": "unknown", "enabled": False}
        fp_enabled = bool(fp_info.get("enabled"))
        self.flatpak_status_lbl.setText(
            f"Flatpak GTK/Libadwaita Override: {'● ENABLED (xdg-data/themes + gtk-3.0/4.0)' if fp_enabled else '○ NOT CONFIGURED'}"
        )
        self.flatpak_status_lbl.setStyleSheet(f"color: {'#A3FF47' if fp_enabled else '#A6B4B9'}; font-weight: 600;")

        status = noxforge_ctl.ecosystem_status()
        self.table.setRowCount(len(status))
        for row, (app_id, info) in enumerate(status.items()):
            # Col 0: App Name + desc
            name_item = QtWidgets.QTableWidgetItem(f"{info['name']} ({app_id})")
            name_item.setToolTip(info["description"])
            self.table.setItem(row, 0, name_item)

            # Col 1: Detected
            det_str = "● Detected" if info["detected"] else "○ Not Found"
            det_item = QtWidgets.QTableWidgetItem(det_str)
            det_item.setForeground(QtGui.QBrush(QtGui.QColor("#A3FF47" if info["detected"] else "#748289")))
            det_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 1, det_item)

            # Col 2: Installed + Sync state
            synced_prof = info.get("syncedProfile")
            if info["installed"]:
                inst_str = f"✓ Synced ({synced_prof.capitalize()})" if synced_prof else "✓ Synced"
            else:
                inst_str = "○ Not Deployed"
            inst_item = QtWidgets.QTableWidgetItem(inst_str)
            inst_item.setForeground(QtGui.QBrush(QtGui.QColor("#22D3EE" if info["installed"] else "#748289")))
            inst_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 2, inst_item)

            # Col 3: Deploy Action button
            action_btn = QtWidgets.QPushButton(f"Deploy Theme to {info['name']}")
            action_btn.setAccessibleName(f"Deploy Theme to {info['name']}")
            action_btn.setStyleSheet("padding: 4px 10px; font-size: 11px;")
            action_btn.clicked.connect(lambda _, a=app_id: self.apply_app(a))
            self.table.setCellWidget(row, 3, action_btn)

            # Col 4: Restore Backup button
            restore_btn = QtWidgets.QPushButton("Restore Backup")
            restore_btn.setAccessibleName(f"Restore Backup for {info['name']}")
            restore_btn.setStyleSheet("padding: 4px 10px; font-size: 11px;")
            restore_btn.setEnabled(bool(info.get("hasBackup") or info.get("installed")))
            restore_btn.clicked.connect(lambda _, a=app_id: self.restore_app(a))
            self.table.setCellWidget(row, 4, restore_btn)
        if hasattr(self, "search_input") and self.search_input.text():
            self.filter_ecosystem_table(self.search_input.text())

    def show_ecosystem_result(self, message: str) -> None:
        self.refresh_table()
        self.statusChanged.emit(message)

    def apply_app(self, app_id: str) -> None:
        def done(res: dict[str, Any]) -> None:
            if res.get("errors"):
                message = f"Error deploying to {app_id}: {res['errors'].get(app_id)}"
            elif app_id in res.get("applied", []):
                message = f"Successfully deployed theme to {app_id}!"
            else:
                message = f"Skipped {app_id} (target configuration not detected)."
            self.show_ecosystem_result(message)

        self.run_operation(f"Deploying theme to {app_id}…", partial(noxforge_ctl.ecosystem_apply, [app_id]), done)

    def restore_app(self, app_id: str) -> None:
        def done(res: dict[str, Any]) -> None:
            if res.get("errors"):
                message = f"Error restoring {app_id}: {res['errors'].get(app_id)}"
            elif app_id in res.get("restored", []):
                message = f"Restored original configuration for {app_id}."
            else:
                message = f"No backup to restore for {app_id}."
            self.show_ecosystem_result(message)

        self.run_operation(f"Restoring {app_id}…", partial(noxforge_ctl.ecosystem_restore, [app_id]), done)

    def apply_all_detected(self) -> None:
        self.run_operation(
            "Deploying ecosystem themes…", noxforge_ctl.ecosystem_apply,
            lambda res: self.show_ecosystem_result(
                f"Ecosystem themes applied: {len(res.get('applied', []))} applications updated."
            ),
        )

    def restore_all_backups(self) -> None:
        self.run_operation(
            "Restoring ecosystem backups…", noxforge_ctl.ecosystem_restore,
            lambda res: self.show_ecosystem_result(f"Restored backups for {len(res.get('restored', []))} applications."),
        )


class ControlCenterWindow(QtWidgets.QMainWindow):
    def __init__(self, initial_tab: str | None = None) -> None:
        super().__init__()
        self.setWindowTitle("NoxForge Control Center")
        self.resize(1020, 780)
        self.setMinimumSize(880, 640)
        self.active_profile = "graphite"
        self.active_accent_hex = "#A3FF47"
        self.operations = OperationRunner(self)
        self.operations.busyChanged.connect(self.update_operation_status)
        self.close_pending = False
        self.operation_message = ""

        icon_candidates = [
            ROOT / "icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg",
            Path("/usr/share/icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg"),
            Path.home() / ".local/share/icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg",
        ]
        icon_path = next((p for p in icon_candidates if p.is_file()), None)
        if icon_path:
            self.setWindowIcon(QtGui.QIcon(str(icon_path)))

        central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QtWidgets.QVBoxLayout(central_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Top Status Header Banner
        self.header_banner = QtWidgets.QFrame()
        self.header_banner.setObjectName("headerBanner")
        hb_layout = QtWidgets.QHBoxLayout(self.header_banner)
        hb_layout.setContentsMargins(14, 8, 14, 8)
        hb_layout.setSpacing(10)

        self.header_title_lbl = QtWidgets.QLabel(f"◆  NOXFORGE CONTROL CENTER v{APP_VERSION}")
        self.header_title_lbl.setStyleSheet("font-size: 13px; font-weight: 800; letter-spacing: 0.8px;")

        self.header_profile_badge = QtWidgets.QLabel("● GRAPHITE")
        self.header_accent_badge = QtWidgets.QLabel("● #A3FF47")

        self.btn_export_preset = QtWidgets.QPushButton("Export Preset…")
        self.btn_export_preset.setAccessibleName("Export Preset")
        self.btn_export_preset.setStyleSheet("padding: 4px 10px; font-size: 11px;")
        self.btn_export_preset.clicked.connect(self.export_preset_dialog)

        self.btn_import_preset = QtWidgets.QPushButton("Import Preset…")
        self.btn_import_preset.setAccessibleName("Import Preset")
        self.btn_import_preset.setStyleSheet("padding: 4px 10px; font-size: 11px;")
        self.btn_import_preset.clicked.connect(self.import_preset_dialog)

        hb_layout.addWidget(self.header_title_lbl)
        hb_layout.addStretch()
        hb_layout.addWidget(self.header_profile_badge)
        hb_layout.addWidget(self.header_accent_badge)
        hb_layout.addWidget(self.btn_export_preset)
        hb_layout.addWidget(self.btn_import_preset)
        main_layout.addWidget(self.header_banner)

        # Tab Widget
        self.tabs = QtWidgets.QTabWidget()

        # Tab 1: Profile & Accent Hub
        self.tab_profile = ProfileAccentTab(operations=self.operations)
        self.tab_profile.statusChanged.connect(self.show_status)
        self.tab_profile.themeChanged.connect(self.refresh_theme)
        self.tabs.addTab(self.tab_profile, "Profile && Accent")

        # Tab 2: Opacity & Depth Configurator
        self.opacity_window = opacity_gui.OpacityConfiguratorWindow(operations=self.operations)
        self.tab_opacity = self.opacity_window
        opacity_inner = self.opacity_window.centralWidget()
        self.tabs.addTab(opacity_inner, "Transparency && Depth")

        # Tab 3: Accessibility & Motion
        self.tab_a11y = AccessibilityTab(operations=self.operations)
        self.tab_a11y.statusChanged.connect(self.show_status)
        self.tab_a11y.themeChanged.connect(self.refresh_theme)
        self.tab_a11y.motionChanged.connect(self.tab_profile.set_reduced_motion)
        self.tabs.addTab(self.tab_a11y, "Accessibility && Motion")

        # Tab 4: Health & Diagnostics
        self.tab_health = HealthTab(operations=self.operations)
        self.tab_health.statusChanged.connect(self.show_status)
        self.tab_health.themeChanged.connect(self.refresh_theme)
        self.tabs.addTab(self.tab_health, "System Health && Doctor")

        # Tab 5: Ecosystem & Developer Tools
        self.tab_eco = EcosystemTab(operations=self.operations)
        self.tab_eco.statusChanged.connect(self.show_status)
        self.tabs.addTab(self.tab_eco, "Ecosystem && Apps")

        tab_map = {
            "profile": 0,
            "accent": 0,
            "opacity": 1,
            "transparency": 1,
            "depth": 1,
            "a11y": 2,
            "accessibility": 2,
            "motion": 2,
            "health": 3,
            "doctor": 3,
            "ecosystem": 4,
            "apps": 4,
        }
        if initial_tab and initial_tab.lower() in tab_map:
            self.tabs.setCurrentIndex(tab_map[initial_tab.lower()])

        main_layout.addWidget(self.tabs)

        # Apply initial dynamic theme from active status
        status = noxforge_ctl.get_current_status()
        init_prof = status.get("profile", "graphite")
        if init_prof not in ("graphite", "obsidian"):
            init_prof = "graphite"
        init_acc = status.get("accentHex", "#A3FF47")
        self.refresh_theme(init_prof, init_acc)

        # Status Bar
        self.statusBar().showMessage(f"NoxForge Control Center v{APP_VERSION} ready.")
        self.tabs.currentChanged.connect(self.load_initial_health_report)
        self.load_initial_health_report()

    def load_initial_health_report(self) -> None:
        if self.tabs.currentWidget() is self.tab_health and not self.tab_health.doctor_requested:
            self.tab_health.run_doctor()

    @QtCore.Slot(str)
    def update_operation_status(self, message: str) -> None:
        self.centralWidget().setEnabled(not message)
        if message:
            self.statusBar().showMessage(message)
        elif self.close_pending:
            self.close()
        elif self.statusBar().currentMessage() == self.operation_message:
            self.statusBar().clearMessage()
        self.operation_message = message

    def refresh_theme(self, profile: str = "graphite", accent_hex: str = "#A3FF47") -> None:
        """Dynamically re-skin the Control Center GUI to match the active profile and accent."""
        self.active_profile = profile.lower() if profile.lower() in ("graphite", "obsidian") else "graphite"
        pal = noxforge_core.resolve_accent_palette(accent_hex or "#A3FF47", is_obsidian=(self.active_profile == "obsidian"))
        self.active_accent_hex = pal["accent"]
        surf_sel = pal["surfaceSelected"]
        qss = noxforge_core.build_qt_stylesheet(profile=self.active_profile, accent_hex=self.active_accent_hex)
        self.setStyleSheet(qss)

        self.header_title_lbl.setStyleSheet(
            f"font-size: 13px; font-weight: 800; color: {self.active_accent_hex}; letter-spacing: 0.8px;"
        )
        prof_label = "OBSIDIAN OLED" if self.active_profile == "obsidian" else "GRAPHITE"
        self.header_profile_badge.setText(f"● {prof_label}")
        self.header_profile_badge.setStyleSheet(
            f"background-color: {surf_sel}; color: #E8F0F2; border: 1px solid {self.active_accent_hex}; "
            "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
        )
        self.header_accent_badge.setText(f"● {self.active_accent_hex}")
        self.header_accent_badge.setStyleSheet(
            f"background-color: {self.active_accent_hex}; color: {pal['accentInk']}; "
            "border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 800;"
        )

        if hasattr(self.opacity_window, "refresh_theme"):
            self.opacity_window.refresh_theme(self.active_profile, self.active_accent_hex)
        self.tab_profile.refresh_state()
        self.tab_profile._studio_accent_hex = self.active_accent_hex
        self.tab_profile.update_kinetic_studio()
        self.tab_a11y.refresh_state(profile=self.active_profile)
        self.tab_eco.refresh_table()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        if self.operations.worker is not None:
            self.close_pending = True
            self.statusBar().showMessage("Finishing the current operation before closing…")
            event.ignore()
            return
        self.close_pending = False
        self.tab_profile.kinetic_timer.stop()
        super().closeEvent(event)

    def export_preset_dialog(self) -> None:
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Export NoxForge Preset",
            str(Path.home() / "noxforge-preset.json"),
            "JSON Files (*.json)",
        )
        if path:
            self.operations.run(
                "Exporting preset…",
                partial(noxforge_ctl.export_preset, path),
                lambda _res: self.show_status(f"Exported NoxForge preset to {path}"),
                lambda err: self.show_status(f"Error exporting preset: {err}"),
            )

    def import_preset_dialog(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Import NoxForge Preset",
            str(Path.home()),
            "JSON Files (*.json)",
        )
        if path:
            def done(res: dict[str, Any]) -> None:
                self.refresh_theme(res.get("profile", "graphite"), res.get("accentHex", "#A3FF47"))
                self.show_status(f"Imported NoxForge preset from {path}")

            self.operations.run(
                "Importing preset…",
                partial(noxforge_ctl.import_preset, path),
                done,
                lambda err: self.show_status(f"Error importing preset: {err}"),
            )

    def show_status(self, msg: str) -> None:
        self.statusBar().showMessage(msg, 5000)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NoxForge Control Center")
    parser.add_argument(
        "--tab",
        choices=["profile", "accent", "opacity", "transparency", "depth", "a11y", "accessibility", "motion", "health", "doctor", "ecosystem", "apps"],
        default=None,
        help="Initial tab to display",
    )
    parser.add_argument("-v", "--version", action="version", version=f"control-center {APP_VERSION}")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    available_styles = {key.lower(): key for key in QtWidgets.QStyleFactory.keys()}
    app.setStyle(available_styles.get("noxforge", "Fusion"))
    win = ControlCenterWindow(initial_tab=args.tab)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
