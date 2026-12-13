import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

BASE=Path(__file__).resolve().parents[1]
# Load the actual guard logic with a minimal Qt double. No GUI in CI.
E=SimpleNamespace(MouseButtonRelease=1, MouseMove=2, MouseButtonPress=3, ApplicationDeactivate=4)
Q=SimpleNamespace(QObject=object,QEvent=E,Qt=SimpleNamespace(LeftButton=1))
app=Mock()
W=SimpleNamespace(QApplication=SimpleNamespace(instance=lambda:app))
tree=ast.parse((BASE/'freeform_tools_drag_guard.py').read_text())
env={'QtCore':Q,'QtWidgets':W}
exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))],type_ignores=[]),'guard','exec'),env)

class GuardTests(unittest.TestCase):
    def setUp(self):
        app.reset_mock()
        self.p=SimpleNamespace(closed=False,drag={'active':True},status=Mock())
        env['install'](self.p); self.g=self.p._drag_guard
    def tearDown(self):env['uninstall'](self.p)
    def event(self,kind,button=1,buttons=0):
        e=SimpleNamespace(type=lambda:kind,button=lambda:button,buttons=lambda:buttons)
        return self.g.eventFilter(object(),e)
    def test_release_over_solid(self):
        self.assertFalse(self.event(E.MouseButtonRelease)); self.assertIsNone(self.p.drag)
        self.p.status.setText.assert_called_once()
    def test_right_release_does_not_finish(self):
        self.assertFalse(self.event(E.MouseButtonRelease,2));self.assertIsNotNone(self.p.drag)
    def test_move_with_button(self):
        self.assertFalse(self.event(E.MouseMove,buttons=1));self.assertIsNotNone(self.p.drag)
    def test_recover_lost_release(self):
        self.assertFalse(self.event(E.MouseMove));self.assertIsNone(self.p.drag)
    def test_recover_next_press(self):
        self.assertTrue(self.event(E.MouseButtonPress));self.assertIsNone(self.p.drag)
    def test_inactive_does_not_consume(self):
        self.p.drag=None;self.assertFalse(self.event(E.MouseButtonPress));self.p.status.setText.assert_not_called()
    def test_deactivate(self):
        self.assertFalse(self.event(E.ApplicationDeactivate));self.assertIsNone(self.p.drag)
    def test_closed(self):
        self.p.closed=True;self.assertFalse(self.event(E.MouseButtonRelease));self.p.status.setText.assert_not_called()
    def test_install_once(self):
        env['install'](self.p);app.installEventFilter.assert_called_once_with(self.g)
    def test_cleanup(self):
        env['uninstall'](self.p);app.removeEventFilter.assert_called_once_with(self.g);self.assertIsNone(self.p._drag_guard)
        self.assertFalse(self.event(E.MouseButtonRelease))
    def test_lifecycle_integrations(self):
        for filename,cls in [('freeform_tools_commands.py','MovePanel'),('freeform_tools_cage.py','CagePanel'),('freeform_tools_tangent_gizmo.py','TangentPanel'),('freeform_tools_tube_gizmo.py','TubeGizmo'),('freeform_tools_tube.py','TubePanel')]:
            t=ast.parse((BASE/filename).read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name==cls)
            for method,call in [('activate','install'),('cleanup','uninstall')]:
                f=next((n for n in c.body if isinstance(n,ast.FunctionDef) and n.name==method),None)
                if f is not None:
                    self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id==call for n in ast.walk(f)),(filename,method))
