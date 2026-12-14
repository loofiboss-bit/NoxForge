"""Shared runtime module discovery for NoxForge Control Center tabs."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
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


def get_app_version() -> str:
    candidates = [
        ROOT / "VERSION",
        SCRIPT_DIR.parent / "VERSION",
        noxforge_core.get_xdg_data_home() / "noxforge/VERSION",
        Path.home() / ".local/share/noxforge/VERSION",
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
    return "22.0.0"


APP_VERSION = get_app_version()

ctl_candidates = [
    ROOT / "tools/noxforge-ctl",
    SCRIPT_DIR / "noxforge-ctl",
    Path(shutil.which("noxforge-ctl") or "/usr/bin/noxforge-ctl"),
    Path.home() / ".local/bin/noxforge-ctl",
    Path.home() / ".local/share/noxforge/bin/noxforge-ctl",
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
            Path.home() / ".local/share/noxforge/bin/opacity_gui.py",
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
