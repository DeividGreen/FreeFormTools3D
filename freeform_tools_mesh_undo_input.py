"""Session-local Ctrl+Z, without changing global FreeCAD shortcuts."""
from PySide import QtCore
from freeform_tools_commands import QtWidgets

class MeshUndoInput(QtCore.QObject):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.app=QtWidgets.QApplication.instance()
        if self.app:self.app.installEventFilter(self)
    def eventFilter(self,watched,event):
        p=self.panel
        if p is None or p.closed or self.app.activeModalWidget() is not None:return False
        E=QtCore.QEvent;kind=event.type()
        if kind not in (E.ShortcutOverride,E.KeyPress):return False
        if event.key()!=QtCore.Qt.Key_Z:return False
        mods=event.modifiers()
        if not (mods & QtCore.Qt.ControlModifier) or (mods & (QtCore.Qt.ShiftModifier|QtCore.Qt.AltModifier|QtCore.Qt.MetaModifier)):return False
        event.accept()
        if kind==E.KeyPress and not event.isAutoRepeat():p.undo()
        return True
    def detach(self):
        if self.app:self.app.removeEventFilter(self)
        self.panel=None;self.app=None
