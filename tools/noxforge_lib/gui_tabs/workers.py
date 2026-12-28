"""Async QThread worker and serialized operation runner for Control Center."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from PySide6 import QtCore, QtWidgets


def set_scoped_controls_enabled(root: QtWidgets.QWidget | None, enabled: bool, keep_enabled: set[Any]) -> None:
    """Toggle mutating child controls without blocking tabs, scrolling, filters, or report copy."""
    if root is None:
        return
    for widget_cls in (QtWidgets.QPushButton, QtWidgets.QCheckBox, QtWidgets.QComboBox, QtWidgets.QTimeEdit):
        for ctrl in root.findChildren(widget_cls):
            if ctrl in keep_enabled:
                continue
            if enabled:
                prev = ctrl.property("_nf_prev_enabled")
                if prev is not None:
                    ctrl.setEnabled(bool(prev))
                    ctrl.setProperty("_nf_prev_enabled", None)
            else:
                if ctrl.property("_nf_prev_enabled") is None:
                    ctrl.setProperty("_nf_prev_enabled", ctrl.isEnabled())
                ctrl.setEnabled(False)


def format_preset_import_summary(path: str) -> str:
    """Build a concise human-readable preview of a preset JSON file before import confirmation."""
    try:
        preview = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(preview, dict):
            return (
                f"File: {Path(path).name}\n"
                f"Profile: {preview.get('profile', 'graphite')}\n"
                f"Accent: {preview.get('accent', 'lime')} ({preview.get('accentHex', '')})\n"
                f"Wallpaper: {preview.get('wallpaperVariant', 'standard')}\n"
                f"Reduced Motion: {'Yes' if preview.get('reducedMotion') else 'No'}"
            )
    except Exception:
        pass
    return path


class CommandWorker(QtCore.QThread):
    """Run one operation without accessing widgets from the worker thread."""

    def __init__(self, action: Callable[[], Any], parent: QtCore.QObject) -> None:
        super().__init__(parent)
        self.action = action
        self.result: Any = None
        self.error: str | None = None
        self.cancelled = False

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

    def cancel(self) -> bool:
        """Mark the active operation as cancelled so UI callbacks are suppressed when it finishes."""
        if self.worker is None:
            return False
        self.worker.cancelled = True
        self.worker.requestInterruption()
        self.busyChanged.emit("Cancelling operation…")
        return True

    @QtCore.Slot()
    def _finish(self) -> None:
        worker = self.worker
        assert worker is not None
        try:
            if worker.cancelled:
                self._on_error("Operation cancelled.")
            elif worker.error is None:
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
