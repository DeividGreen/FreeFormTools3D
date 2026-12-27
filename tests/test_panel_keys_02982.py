"""Keyboard event boundary, independent of the installed Qt/FreeCAD version."""
import ast
import unittest
from pathlib import Path
from unittest.mock import Mock
from types import SimpleNamespace as NS

P=Path(__file__).resolve().parents[1]
E=NS(ShortcutOverride=1, KeyPress=2, KeyRelease=3, MouseButtonPress=4)
Q=NS(ShiftModifier=1, ControlModifier=2, AltModifier=4, KeypadModifier=8,
     NoButton=0, Key_G=71, Key_R=82, Key_S=83, Key_V=86, Key_E=69, Key_F=70)

class KeyboardTests(unittest.TestCase):
    def setUp(self):
        tree=ast.parse((P/'freeform_tools_panel_keys.py').read_text())
        self.doc=object(); self.app=Mock(); self.guiapp=NS(ActiveDocument=self.doc)
        self.app.activeModalWidget.return_value=None
        self.app.activePopupWidget.return_value=None
        self.app.mouseButtons.return_value=0
        self.view=object();self.receiver=NS(parent=lambda:self.view)
        self.widget=Mock();self.widget.currentIndex.return_value=0
        self.widget.isEnabled.return_value=True;self.widget.isTabEnabled.return_value=True
        self.widget.model().item().isEnabled.return_value=True
        self.p=NS(doc=self.doc,closed=False,drag=None,view=NS(graphicsView=lambda:self.view),tabs=self.widget,kind=self.widget)
        self.env=dict(App=self.guiapp,QtCore=NS(QObject=object,QEvent=E,Qt=Q),
                      QtWidgets=NS(QApplication=NS(instance=lambda:self.app)),
                      is_viewport=lambda w:False,report=Mock())
        exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))],type_ignores=[]),'keys','exec'),self.env)
        self.env['install'](self.p,'transform')
        self.guard=self.p._mode_keys

    def event(self,key=Q.Key_R,kind=E.KeyPress,mods=Q.ShiftModifier,receiver=None,repeat=False):
        e=NS(type=lambda:kind,key=lambda:key,modifiers=lambda:mods,isAutoRepeat=lambda:repeat,accept=Mock())
        result=self.guard.eventFilter(self.receiver if receiver is None else receiver,e)
        self.assertEqual(e.accept.called,result)
        return result

    def test_transform(self):
        for k,i in [(Q.Key_G,0),(Q.Key_R,1),(Q.Key_S,2)]:
            self.widget.currentIndex.return_value=-1
            self.assertTrue(self.event(k))
            self.widget.setCurrentIndex.assert_called_with(i)
    def test_selection(self):
        self.guard.group='selection'
        for k,i in [(Q.Key_V,0),(Q.Key_E,1),(Q.Key_F,2)]:
            self.widget.currentIndex.return_value=-1
            self.assertTrue(self.event(k))
            self.widget.setCurrentIndex.assert_called_with(i)
        self.assertFalse(self.event(Q.Key_G))
    def test_shortcut_override_and_repeat(self):
        self.assertTrue(self.event(kind=E.ShortcutOverride));self.assertTrue(self.event(repeat=True))
        self.widget.setCurrentIndex.assert_not_called()
    def test_same_index_does_not_clear_selection(self):
        self.guard.group='selection'
        self.assertTrue(self.event(Q.Key_V));self.widget.setCurrentIndex.assert_not_called()
    def test_not_global(self):
        for mods in (0,Q.ControlModifier,Q.ShiftModifier|Q.AltModifier,Q.ShiftModifier|Q.KeypadModifier):
            self.assertFalse(self.event(mods=mods))
        self.assertFalse(self.event(49));self.assertFalse(self.event(kind=E.MouseButtonPress))
        self.assertFalse(self.event(receiver=NS(parent=lambda:None)))
        self.widget.setCurrentIndex.assert_not_called()
    def test_disabled_tab(self):
        self.widget.isTabEnabled.return_value=False
        self.assertFalse(self.event());self.widget.setCurrentIndex.assert_not_called()
    def test_active_gestures(self):
        self.app.mouseButtons.return_value=1
        self.assertFalse(self.event());self.app.mouseButtons.return_value=0
        self.p.drag=object();self.assertFalse(self.event());self.p.drag=None
        self.p.snap_pick=NS(isChecked=lambda:True);self.assertFalse(self.event())
        self.p.snap_pick=None;self.p.restrictions=NS(pick=NS(isChecked=lambda:True))
        self.assertFalse(self.event())
    def test_modal_popup_and_other_document(self):
        self.app.activeModalWidget.return_value=object();self.assertFalse(self.event())
        self.app.activeModalWidget.return_value=None;self.app.activePopupWidget.return_value=object()
        self.assertFalse(self.event());self.app.activePopupWidget.return_value=None
        self.guiapp.ActiveDocument=object();self.assertFalse(self.event())
    def test_lifecycle(self):
        self.p.closed=True;self.assertFalse(self.event())
        self.env['uninstall'](self.p);self.app.removeEventFilter.assert_called_with(self.guard)
        self.assertIsNone(self.p._mode_keys);self.assertFalse(self.event())

if __name__=='__main__':unittest.main()
