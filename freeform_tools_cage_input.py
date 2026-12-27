"""Capture rectangular selection before native CAD navigation, only in box mode."""
from PySide import QtCore, QtGui
from freeform_tools_commands import QtWidgets, report
from freeform_tools_paint_input import is_viewport, physical_left

class BoxInput(QtCore.QObject):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.app=QtWidgets.QApplication.instance();self.last=None;self.owned=False;self.protection_button=None
        self.timer=QtCore.QTimer(self);self.timer.setInterval(25);self.timer.timeout.connect(self.poll)
        if self.app:self.app.installEventFilter(self)
    def release(self):
        self.timer.stop();self.owned=False;self.last=None
    def detach(self):
        self.release()
        if self.app:self.app.removeEventFilter(self)
        self.panel=None;self.app=None
    def position(self):return tuple(self.panel.view.getCursorPos())
    def inside(self,watched=None):
        try:
            w=self.app.widgetAt(QtGui.QCursor.pos())
            if w is not None:return is_viewport(w)
        except Exception:pass
        return is_viewport(watched)
    def finish(self,p=None):
        p=self.last if p is None else p;self.release()
        if p is not None:self.panel.finish_box(p)
    def move(self,p):
        if p!=self.last:self.last=p;self.panel.draw_box(p)
    def poll(self):
        try:
            if not self.owned:return
            if not self.panel or self.panel.closed or not self.panel.box_select.isChecked():self.release();return
            if not physical_left():self.finish();return
            if self.inside():self.move(self.position())
        except Exception as exc:self.release();report(exc)
    def eventFilter(self,watched,event):
        p=self.panel
        if p is None or p.closed:return False
        E=QtCore.QEvent;k=event.type();left=QtCore.Qt.LeftButton
        if k==E.ApplicationDeactivate:self.protection_button=None
        if self.protection_button is not None and k==E.MouseButtonRelease and event.button()==self.protection_button:
            self.protection_button=None;return True
        if p.restrictions.pick.isChecked():
            if k in (E.MouseButtonPress,E.MouseButtonDblClick) and event.button() in (left,QtCore.Qt.RightButton) and self.inside(watched):
                self.protection_button=event.button()
                try:p.restrictions.hit(self.position(),event.button()==QtCore.Qt.RightButton)
                except Exception as exc:report(exc)
                return True
            return False
        if not p.box_select.isChecked():return False
        try:
            if k==E.ApplicationDeactivate:
                self.release();p.box_select.setChecked(False);return False
            if k in (E.MouseButtonPress,E.MouseButtonDblClick) and event.button()==left:
                if self.owned:return True
                if not self.inside(watched):return False
                pos=self.position();p.begin_box(pos,bool(event.modifiers()&QtCore.Qt.ControlModifier));self.last=pos;self.owned=True;self.timer.start();return True
            if self.owned and k==E.MouseMove:
                if not physical_left():self.finish();return True
                if self.inside(watched):self.move(self.position())
                return True
            if self.owned and k==E.MouseButtonRelease and event.button()==left:
                self.finish(self.position() if self.inside(watched) else None);return True
        except Exception as exc:
            self.release();p.box_select.setChecked(False);report(exc)
        return False
