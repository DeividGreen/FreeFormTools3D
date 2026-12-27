"""Session-local keyboard mode switches; never intercept mouse or commit edits."""
import FreeCAD as App
from PySide import QtCore
from freeform_tools_commands import QtWidgets, report
from freeform_tools_paint_input import is_viewport


def view_receiver(panel, watched):
    # The actual active editor view, not a spin box, tree or another 3D view.
    try:
        graphics = panel.view.graphicsView()
    except (AttributeError, RuntimeError):
        return is_viewport(watched)
    while watched is not None:
        if watched == graphics:
            return True
        try:
            watched = watched.parent()
        except (AttributeError, RuntimeError):
            return False
    return False


def pick_in_progress(panel):
    if getattr(panel, 'drag', None) is not None:
        return True
    snap = getattr(panel, 'snap_pick', None)
    if snap is not None and snap.isChecked():
        return True
    restrictions = getattr(panel, 'restrictions', None)
    return restrictions is not None and restrictions.pick.isChecked()


class PanelModeKeys(QtCore.QObject):
    def __init__(self, panel, group, app):
        super().__init__()
        self.panel, self.group, self.app = panel, group, app
        app.installEventFilter(self)

    def eventFilter(self, watched, event):
        E, Q = QtCore.QEvent, QtCore.Qt
        kind = event.type()
        if kind not in (E.ShortcutOverride, E.KeyPress):
            return False
        p = self.panel
        if p is None or p.closed or App.ActiveDocument != p.doc:
            return False
        if event.modifiers() != Q.ShiftModifier:
            return False
        keys = (Q.Key_G, Q.Key_R, Q.Key_S) if self.group == 'transform' else (Q.Key_V, Q.Key_E, Q.Key_F)
        if event.key() not in keys:
            return False
        if self.app.activeModalWidget() is not None or self.app.activePopupWidget() is not None:
            return False
        if self.app.mouseButtons() != Q.NoButton or pick_in_progress(p) or not view_receiver(p, watched):
            return False
        index = keys.index(event.key())
        widget = p.tabs if self.group == 'transform' else p.kind
        if not widget.isEnabled():
            return False
        # Planarity and other editor modes can disable individual tabs.
        if self.group == 'transform' and not widget.isTabEnabled(index):
            return False
        if self.group == 'selection' and not widget.model().item(index).isEnabled():
            return False
        event.accept()
        if kind == E.KeyPress and not event.isAutoRepeat():
            try:
                # The same control/signal path as a manual click. No new
                # geometry operation or selection semantics.
                if widget.currentIndex() != index:
                    widget.setCurrentIndex(index)
            except Exception as exc:
                report(exc)
        return True

    def detach(self):
        if self.app is not None:
            self.app.removeEventFilter(self)
        self.panel = self.app = None


def install(panel, group):
    uninstall(panel)
    app = QtWidgets.QApplication.instance()
    if app is not None:
        panel._mode_keys = PanelModeKeys(panel, group, app)


def uninstall(panel):
    keys = getattr(panel, '_mode_keys', None)
    if keys is not None:
        keys.detach()
        panel._mode_keys = None
