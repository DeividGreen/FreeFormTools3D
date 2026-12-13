"""Exercise the actual selector callbacks, not just the hit-test math."""
import unittest, ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from freeform_tools_paint_math import update_selection

FILE=Path(__file__).resolve().parents[1]/'freeform_tools_paint.py'

def panel_class(app,gui,report):
    tree=ast.parse(FILE.read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PaintPanel')
    env=dict(App=app,Gui=gui,report=report, message=report,coin=NS(SoMouseButtonEvent=NS(BUTTON1=1,BUTTON3=3),SoButtonEvent=NS(DOWN=1,UP=2)),MovePanel=NS(line=None,color=None),update_selection=update_selection, QtWidgets=NS(QApplication=NS(mouseButtons=lambda:1)),common=NS(QtCore=NS(Qt=NS(LeftButton=1))))
    exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[cls],type_ignores=[]),str(FILE),'exec'),env)
    return env['PaintPanel']

class Events(unittest.TestCase):
    def setUp(self):
        self.doc=Mock();self.app=NS(ActiveDocument=self.doc);self.gui=Mock();self.report=Mock()
        C=panel_class(self.app,self.gui,self.report);self.p=object.__new__(C);p=self.p
        p.doc=self.doc;p.obj=NS(Name='Box',Shape=Mock());p.shape=p.obj.Shape;self.doc.getObject.return_value=p.obj
        p.shape.isEqual.side_effect=lambda other:other is p.shape
        p.closed=False;p.drag=None;p.hover=None;p._replace_pending=False;p.selected=set();p.status=Mock();p.method=NS(currentIndex=lambda:0);p.operation=NS(currentIndex=lambda:0)
        p.refresh_projection=Mock();p.redraw_cursor=Mock();p.redraw=Mock();p.sync=Mock();p.brush=Mock(return_value={'Vertex1'});p.box=Mock(return_value={'Vertex2','Vertex3'})
    def cb(self,xy,state=1,button=1):
        cb=Mock();cb.getEvent.return_value=NS(getPosition=lambda:NS(getValue=lambda:xy),getButton=lambda:button,getState=lambda:state);return cb
    def test_unchanged(self):self.p.ensure_unchanged()
    def test_changed_shape(self):
        self.p.obj.Shape=Mock();self.p.obj.Shape.isEqual.return_value=False
        with self.assertRaises(ValueError):self.p.ensure_unchanged()
    def test_deleted_object(self):
        self.doc.getObject.return_value=None
        with self.assertRaises(ValueError):self.p.ensure_unchanged()
    def test_brush_press_move_release(self):
        p=self.p;down=self.cb((10,20));p.mouse(down);down.setHandled.assert_called_once();self.assertEqual(p.selected,{'Vertex1'})
        p.brush.return_value={'Vertex2'};p.motion(self.cb((30,20)));self.assertEqual(p.selected,{'Vertex1','Vertex2'})
        p.brush.return_value={'Vertex3'};p.mouse(self.cb((40,20),2));self.assertEqual(p.selected,{'Vertex1','Vertex2','Vertex3'});self.assertIsNone(p.drag);self.report.assert_not_called()
    def test_box_press_move_release(self):
        p=self.p;p.method.currentIndex=lambda:1;p.mouse(self.cb((10,20)));p.motion(self.cb((40,50)));self.assertEqual(p.selected,set());p.mouse(self.cb((45,55),2));p.box.assert_called_once_with((10,20),(45,55));self.assertEqual(p.selected,{'Vertex2','Vertex3'});self.assertIsNone(p.drag)
    def test_hover_not_consumed(self):
        cb=self.cb((10,20));self.p.motion(cb);self.assertEqual(self.p.hover,(10,20));self.p.redraw_cursor.assert_called_once();cb.setHandled.assert_not_called();self.p.brush.assert_not_called()
    def test_replacing(self):
        p=self.p;p.selected={'Vertex9'};p.operation.currentIndex=lambda:2;p.mouse(self.cb((10,20)));self.assertEqual(p.selected,{'Vertex1'})
    def test_removing(self):
        p=self.p;p.selected={'Vertex1','Vertex9'};p.operation.currentIndex=lambda:1;p.mouse(self.cb((10,20)));self.assertEqual(p.selected,{'Vertex9'})
    def test_accept_final_selection(self):
        p=self.p;p.selected={'Vertex2','Vertex1'};p.cleanup=Mock();self.doc.Name='Doc';self.assertTrue(p.accept());p.cleanup.assert_called_once();self.gui.Selection.addSelection.assert_any_call('Doc','Box','Vertex1');self.gui.Selection.addSelection.assert_any_call('Doc','Box','Vertex2')
    def test_shape_change_mid_drag(self):
        p=self.p;p.mouse(self.cb((10,20)));p.obj.Shape=Mock();p.obj.Shape.isEqual.return_value=False;p.mouse(self.cb((20,30),2));self.assertIsNone(p.drag);self.report.assert_called_once();self.assertEqual(p.selected,{'Vertex1'})
    def test_multiple_boxes_accumulate(self):
        p=self.p;p.method.currentIndex=lambda:1
        p.begin_gesture((1,1));p.end_gesture((8,8))
        p.box.return_value={'Vertex4'};p.begin_gesture((3,3));p.end_gesture((9,9))
        self.assertEqual(p.selected,{'Vertex2','Vertex3','Vertex4'})
    def test_empty_click_preserves_even_replace(self):
        p=self.p;p.operation.currentIndex=lambda:2;p.selected={'Vertex9'};p.brush.return_value=set()
        p.begin_gesture((1,1));p.end_gesture((1,1));self.assertEqual(p.selected,{'Vertex9'})
    def test_hover_after_release_does_not_paint(self):
        p=self.p;p.begin_gesture((1,1));p.end_gesture((2,2));p.brush.reset_mock()
        p.move_pointer((3,3));p.brush.assert_not_called();self.assertEqual(p.selected,{'Vertex1'})
    def test_cancel_gesture_preserves_selection(self):
        p=self.p;p.begin_gesture((1,1));p.cancel_drag();p.brush.reset_mock()
        p.move_pointer((3,3));p.brush.assert_not_called();self.assertEqual(p.selected,{'Vertex1'})
    def test_replace_only_first_nonempty_hit(self):
        p=self.p;p.selected={'Vertex9'};p.operation.currentIndex=lambda:2;p.brush.return_value=set();p.begin_gesture((0,0))
        p.brush.return_value={'Vertex1'};p.move_pointer((1,1));p.brush.return_value={'Vertex2'};p.end_gesture((2,2));self.assertEqual(p.selected,{'Vertex1','Vertex2'})
    def test_constructor_does_not_copy_geometry(self):
        cls=next(n for n in ast.parse(FILE.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='PaintPanel');init=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__');
        self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='copy' for n in ast.walk(init)))

class OCCIdentity(unittest.TestCase):
    def test_copy_identity(self):
        try:
            from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
            from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
        except ImportError:self.skipTest('OCP unavailable')
        maker=BRepPrimAPI_MakeBox(20,20,20);s=maker.Shape();self.assertTrue(s.IsEqual(maker.Shape()));self.assertFalse(s.IsEqual(BRepBuilderAPI_Copy(s).Shape()))
