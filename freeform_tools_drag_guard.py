"""Qt-level safety net for Coin gizmo drags.

FreeCAD navigation/selection can consume a button release before a Coin
callback sees it. Observe the actual Qt event before delivery, without
stealing release/motion events from the host. A drag is a press-and-hold
interaction; it must never survive a left release or an unpressed move.
"""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
from PySide import QtCore
try:
    from PySide import QtWidgets
except ImportError:
    from PySide import QtGui as QtWidgets


class DragGuard(QtCore.QObject):
    def __init__(self, panel, app):
        super().__init__()
        self.panel = panel
        self.app = app
        app.installEventFilter(self)

    def stop(self):
        panel = self.panel
        if panel is None or getattr(panel, 'closed', True) or panel.drag is None:
            return False
        panel.drag = None
        # All geometry remains in the panel preview; the dialog's Accept/Cancel
        # continues to control the transaction. No geometry/recompute here.
        try:
            if not getattr(panel,'snap_feedback',lambda:False)():
                panel.status.setText(_fftr('Arrastre finalizado. Usa otro manejador o pulsa Aceptar.'))
        except Exception:
            pass
        return True

    def eventFilter(self, watched, event):
        panel = self.panel
        if panel is None or getattr(panel, 'closed', True) or panel.drag is None:
            return False
        kind = event.type()
        if kind == QtCore.QEvent.MouseButtonRelease:
            if event.button() == QtCore.Qt.LeftButton:
                self.stop()
        elif kind == QtCore.QEvent.MouseMove:
            if not (event.buttons() & QtCore.Qt.LeftButton):
                self.stop()
        elif kind == QtCore.QEvent.MouseButtonPress:
            # Defensive recovery after a release was lost outside Qt. Do not
            # start a new handle from this recovery click.
            if event.button() == QtCore.Qt.LeftButton:
                return self.stop()
        elif kind == QtCore.QEvent.ApplicationDeactivate:
            self.stop()
        return False

    def detach(self):
        self.panel = None
        if self.app is not None:
            self.app.removeEventFilter(self)
            self.app = None


def install(panel):
    if getattr(panel, '_drag_guard', None) is not None:
        return
    app = QtWidgets.QApplication.instance()
    if app is not None:
        panel._drag_guard = DragGuard(panel, app)


def uninstall(panel):
    guard = getattr(panel, '_drag_guard', None)
    if guard is not None:
        guard.detach()
        panel._drag_guard = None
