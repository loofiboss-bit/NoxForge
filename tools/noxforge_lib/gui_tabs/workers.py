"""Async QThread worker and serialized operation runner for Control Center."""

from __future__ import annotations

from typing import Any, Callable

from PySide6 import QtCore, QtWidgets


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
