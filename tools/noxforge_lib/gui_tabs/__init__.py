"""Modular Qt 6 Control Center tab widgets and worker infrastructure."""

from __future__ import annotations

from .a11y_tab import AccessibilityTab
from .ecosystem_tab import EcosystemTab
from .health_tab import HealthTab
from .profile_tab import ProfileAccentTab
from .runtime import (
    APP_VERSION,
    ROOT,
    SCRIPT_DIR,
    STYLE_SHEET,
    get_app_version,
    noxforge_core,
    noxforge_ctl,
    opacity_gui,
)
from .workers import (
    CommandWorker,
    OperationRunner,
    OperationTab,
    format_preset_import_summary,
    set_scoped_controls_enabled,
)

__all__ = [
    "APP_VERSION",
    "AccessibilityTab",
    "CommandWorker",
    "EcosystemTab",
    "HealthTab",
    "OperationRunner",
    "OperationTab",
    "ProfileAccentTab",
    "ROOT",
    "SCRIPT_DIR",
    "STYLE_SHEET",
    "format_preset_import_summary",
    "get_app_version",
    "noxforge_core",
    "noxforge_ctl",
    "opacity_gui",
    "set_scoped_controls_enabled",
]
