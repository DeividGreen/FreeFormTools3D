"""Exercise actual session logic with doubles, not FreeCAD GUI."""
import ast, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from freeform_tools_mesh_transform_stage import TransformStage,neutral
from freeform_tools_mesh_selection import MirrorIndex
from test_mesh_ffd_0271 import P

BASE=Path(__file__).resolve().parents[1]
class Field:
    def __init__(self):self.v=0.;self.low=-1e7;self.high=1e7;self.blocked=False;self.cb=None
    def value(self):return self.v
    def setValue(self,v):
        self.v=round(max(self.low,min(self.high,v)),4)
        if self.cb and not self.blocked:self.cb(self.v)
    def blockSignals(self,b):old=self.blocked;self.blocked=b;return old
    def minimum(self):return self.low
    def maximum(self):return self.high
    def decimals(self):return 4
    def setRange(self,a,b):self.low=a;self.high=b;self.setValue(self.v)
    def setSuffix(self,x):pass
    def setSingleStep(self,x):pass

def write_field(w,v):
    old=w.blockSignals(True);w.setValue(v);w.blockSignals(old)

methods={'sync_fields','end_stage','new_stage','mode_changed','start_stage','remember','changed','apply_stage','undo','reset','numeric'}
t=ast.parse((BASE/'freeform_tools_mesh_edit.py').read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');c.body=[n for n in c.body if isinstance(n,ast.FunctionDef) and n.name in methods]
env=dict(np=np,TransformStage=TransformStage,neutral=neutral,MirrorIndex=MirrorIndex,MovePanel=SimpleNamespace(write_field=write_field),tr=str)
exec(compile(ast.Module(body=[c],type_ignores=[]),'panel','exec'),env)

class LivePanel(unittest.TestCase):
    def setUp(self):
        p=self.p=env['MeshEditPanel']();p.initial=P.copy();p.points=P.copy();p.ids=[1,5];p.fields=[Field() for _ in range(3)];p.stage=None;p.drag=None;p.cache=None;p.history=[];p.closed=False;p.revision=0;p.syncing_fields=False;p.mode=SimpleNamespace(currentIndex=lambda:self.mode);self.mode=0;p.weights=lambda:np.isin(np.arange(len(P)),p.ids).astype(float);p.mirror_active=lambda:False;p.side=lambda:1;p.redraw=Mock();p.cancel_area=Mock();p.status=Mock()
        for w in p.fields:w.cb=p.numeric
    def test_numeric_no_double_apply(self):
        p=self.p;p.fields[0].setValue(2);p.fields[0].setValue(3);p.fields[1].setValue(.5)
        np.testing.assert_allclose(p.points[p.ids],P[p.ids]+[3,.5,0]);self.assertEqual(len(p.history),1);p.undo();np.testing.assert_array_equal(p.points,P);self.assertEqual(p.fields[0].value(),0)
    def test_drag_then_numeric(self):
        p=self.p;p.start_stage();p.apply_stage([1.123456,0,0]);self.assertEqual(p.fields[0].value(),1.1235);p.fields[0].setValue(2);np.testing.assert_allclose(p.points[p.ids],P[p.ids]+[2,0,0]);self.assertEqual(len(p.history),1)
    def test_new_operation_and_reset(self):
        p=self.p;p.fields[0].setValue(2);p.new_stage();self.assertEqual(p.fields[0].value(),0);p.fields[0].setValue(3);np.testing.assert_allclose(p.points[p.ids],P[p.ids]+[5,0,0]);p.reset();np.testing.assert_array_equal(p.points,P);p.undo();np.testing.assert_allclose(p.points[p.ids],P[p.ids]+[5,0,0]);p.undo();np.testing.assert_allclose(p.points[p.ids],P[p.ids]+[2,0,0])
    def test_mode_neutral_and_no_extra_history(self):
        p=self.p;p.fields[0].setValue(2);self.mode=2;p.mode_changed();self.assertEqual([w.value() for w in p.fields],[1,1,1]);self.assertEqual(len(p.history),1);p.fields[2].setValue(2);self.assertEqual(len(p.history),2);p.fields[2].setValue(1);self.assertEqual(len(p.history),1)

E=SimpleNamespace(ShortcutOverride=1,KeyPress=2);Qt=SimpleNamespace(Key_Z=90,ControlModifier=1,ShiftModifier=2,AltModifier=4,MetaModifier=8)
app=Mock();app.activeModalWidget.return_value=None
qenv={'QtCore':SimpleNamespace(QObject=object,QEvent=E,Qt=Qt),'QtWidgets':SimpleNamespace(QApplication=SimpleNamespace(instance=lambda:app))}
t=ast.parse((BASE/'freeform_tools_mesh_undo_input.py').read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.ClassDef)],type_ignores=[]),'input','exec'),qenv)
class Shortcut(unittest.TestCase):
    def setUp(self):app.reset_mock();app.activeModalWidget.return_value=None;self.p=SimpleNamespace(closed=False,undo=Mock());self.g=qenv['MeshUndoInput'](self.p)
    def tearDown(self):self.g.detach()
    def event(self,kind,key=90,mods=1,repeat=False):
        e=SimpleNamespace(type=lambda:kind,key=lambda:key,modifiers=lambda:mods,isAutoRepeat=lambda:repeat,accept=Mock());return self.g.eventFilter(None,e)
    def test_override_then_keypress(self):
        self.assertTrue(self.event(E.ShortcutOverride));self.p.undo.assert_not_called();self.assertTrue(self.event(E.KeyPress));self.p.undo.assert_called_once()
    def test_other_keys_and_modal(self):
        self.assertFalse(self.event(E.KeyPress,key=88));self.assertFalse(self.event(E.KeyPress,mods=3));app.activeModalWidget.return_value=object();self.assertFalse(self.event(E.KeyPress));self.p.undo.assert_not_called()
    def test_autorepeat(self):self.assertTrue(self.event(E.KeyPress,repeat=True));self.p.undo.assert_not_called()
    def test_cleanup(self):self.g.detach();self.assertFalse(self.event(E.KeyPress));app.removeEventFilter.assert_called_once_with(self.g)

# 0.28.6: exercise the actual panel's persistent reference and live stages.
methods286=methods|{'symmetry_index','specular_toggled','specular_changed'}
t286=ast.parse((BASE/'freeform_tools_mesh_edit.py').read_text());c286=next(n for n in t286.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');c286.body=[n for n in c286.body if isinstance(n,ast.FunctionDef) and n.name in methods286]
env286=env.copy();exec(compile(ast.Module(body=[c286],type_ignores=[]),'panel286','exec'),env286)

class PersistentPanel(unittest.TestCase):
    def setUp(self):
        p=self.p=env286['MeshEditPanel']();p.initial=np.array([[-2,.01,0],[-2,1.01,0],[2,0,0],[2,1,0]],float);p.points=p.initial.copy();p.ids=list(range(4));p.fields=[Field() for _ in range(3)];p.stage=None;p.drag=None;p.cache=None;p.history=[];p.closed=False;p.revision=0;p.syncing_fields=False;p.mode=SimpleNamespace(currentIndex=lambda:self.mode);self.mode=2;p.weights=lambda:np.ones(4);p.mirror_active=lambda:True;p.side=lambda:1;p.redraw=Mock();p.cancel_area=Mock();p.status=Mock();p.specular_index=None;p.mirror_cache=None;p.sym_axis=SimpleNamespace(currentIndex=lambda:0);p.sym_offset=SimpleNamespace(value=lambda:0);p.sym_tol=SimpleNamespace(value=lambda:.02)
        for w in p.fields:w.cb=p.numeric
        p.mode_changed()
    def test_scale_then_move_then_undo(self):
        p=self.p;p.fields[1].setValue(4);q=p.points.copy();m=p.specular_index;self.assertIsNotNone(m);self.mode=0;p.mode_changed();p.fields[0].setValue(.3);np.testing.assert_allclose(p.points-q,[[-.3,0,0],[-.3,0,0],[.3,0,0],[.3,0,0]]);self.assertIs(p.specular_index,m);p.undo();np.testing.assert_allclose(p.points,q);p.undo();np.testing.assert_allclose(p.points,p.initial)
    def test_new_drag_same_selection(self):
        p=self.p;p.fields[1].setValue(4);m=p.specular_index;p.new_stage();p.start_stage();p.apply_stage([1,1.1,1]);self.assertIs(p.specular_index,m);self.assertEqual(len(p.history),2)
    def test_toggle_invalidates(self):
        p=self.p;m=p.symmetry_index();p.specular_toggled();self.assertIsNone(p.specular_index);self.assertIsNot(p.symmetry_index(),m)
