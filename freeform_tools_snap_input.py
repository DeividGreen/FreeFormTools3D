"""Capture one explicit snap-target click before native CAD navigation."""
import FreeCAD as App
from PySide import QtCore, QtGui
from freeform_tools_commands import QtWidgets, report
from freeform_tools_paint_input import is_viewport


class SnapInput(QtCore.QObject):
    def __init__(self,panel,app):
        super().__init__();self.panel=panel;self.app=app;self.owned=False
        app.installEventFilter(self)

    def detach(self):
        self.app.removeEventFilter(self);self.panel=None;self.owned=False

    def inside(self,watched):
        try:
            w=self.app.widgetAt(QtGui.QCursor.pos())
            if w is not None:return is_viewport(w)
        except Exception:pass
        return is_viewport(watched)

    def eventFilter(self,watched,event):
        p=self.panel
        if p is None or p.closed or App.ActiveDocument!=p.doc:return False
        E=QtCore.QEvent;k=event.type()
        try:
            if k==E.ApplicationDeactivate:
                self.owned=False;p.snap_pick.setChecked(False);return False
            if k==E.MouseButtonRelease and event.button()==QtCore.Qt.LeftButton and self.owned:
                self.owned=False;return True
            if k in (E.MouseButtonPress,E.MouseButtonDblClick) and event.button()==QtCore.Qt.LeftButton:
                self.owned=False
                r=getattr(p,'restrictions',None)
                if not p.snap_pick.isChecked() or (r is not None and r.pick.isChecked()) or not self.inside(watched):return False
                pos=tuple(p.view.getCursorPos());self.owned=True;p.choose_snap_reference(pos);return True
            if k==E.MouseMove and self.owned:
                if not (event.buttons()&QtCore.Qt.LeftButton):self.owned=False
                else:return True
            if k==E.KeyPress and event.key()==QtCore.Qt.Key_Escape and p.snap_pick.isChecked():
                p.snap_pick.setChecked(False);return True
        except Exception as exc:
            self.owned=False;report(exc)
        return False


def install(panel):
    app=QtWidgets.QApplication.instance()
    if app is not None and getattr(panel,'_snap_input',None) is None:panel._snap_input=SnapInput(panel,app)


def uninstall(panel):
    guard=getattr(panel,'_snap_input',None)
    if guard is not None:guard.detach();panel._snap_input=None
