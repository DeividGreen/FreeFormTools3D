"""Exercise the Qt input filter against the real panel gesture methods.
No FreeCAD GUI is required; the Qt event boundary is simulated.
"""
import ast, unittest, sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from test_paint_events import panel_class

BASE=Path(__file__).resolve().parents[1]
E=NS(MouseButtonPress=1,MouseButtonRelease=2,MouseButtonDblClick=3,MouseMove=4,ApplicationDeactivate=5,WindowDeactivate=6,Wheel=7)
Q=NS(QObject=object,QEvent=E,Qt=NS(LeftButton=1,RightButton=2,MiddleButton=4,ControlModifier=8),QTimer=lambda parent:Mock())

def widget(name,parent=None):return NS(metaObject=lambda:NS(className=lambda:name),parent=lambda:parent)

class QtInputTests(unittest.TestCase):
    def setUp(self):
        self.doc=Mock(); self.doc.Name='Doc'; self.app=NS(ActiveDocument=self.doc);self.report=Mock();self.gui=Mock()
        C=panel_class(self.app,self.gui,self.report);self.p=object.__new__(C);p=self.p
        p.doc=self.doc;p.obj=NS(Name='Box',Shape=Mock());p.shape=p.obj.Shape;self.doc.getObject.return_value=p.obj;p.shape.isEqual.side_effect=lambda other:other is p.shape
        p.closed=False;p.drag=None;p.hover=None;p.selected=set();p._replace_pending=False;p.status=Mock();p.method=NS(currentIndex=lambda:0);p.operation=NS(currentIndex=lambda:0)
        p.refresh_projection=Mock();p.redraw_cursor=Mock();p.redraw=Mock();p.sync=Mock();p.brush=Mock(return_value={'Vertex1'});p.box=Mock(return_value={'Vertex2','Vertex3'});p.view=Mock()
        self.qtapp=Mock();self.qtapp.widgetAt.return_value=None
        self.physical=False
        env=dict(QtCore=Q,QtGui=NS(QCursor=NS(pos=lambda:None)),QtWidgets=NS(QApplication=NS(instance=lambda:self.qtapp,mouseButtons=lambda:int(self.physical))),App=self.app,report=self.report,sys=NS(platform='linux'))
        tree=ast.parse((BASE/'freeform_tools_paint_input.py').read_text(encoding='utf-8'))
        exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))],type_ignores=[]),'paint_input','exec'),env)
        self.env=env;env['install'](p);self.guard=p._paint_input
        self.viewport=widget('QWidget',widget('Gui::View3DInventorViewer'))
        self.panel_widget=widget('QPushButton',widget('QDockWidget'))
    def tearDown(self):self.env['uninstall'](self.p)
    def event(self,kind,xy=(10,20),button=1,buttons=0,watched=None,delta=0,mods=0,physical=None):
        self.p.view.getCursorPos.return_value=xy
        self.physical=bool(buttons&1) if physical is None else physical
        e=NS(type=lambda:kind,button=lambda:button,buttons=lambda:buttons,angleDelta=lambda:NS(y=lambda:delta),pixelDelta=lambda:NS(y=lambda:0),modifiers=lambda:mods)
        return self.guard.eventFilter(self.viewport if watched is None else watched,e)
    def test_press_and_hold(self):
        p=self.p;self.assertTrue(self.event(E.MouseButtonPress,buttons=1));self.assertEqual(p.selected,{'Vertex1'})
        p.brush.return_value={'Vertex2'};self.assertTrue(self.event(E.MouseMove,(30,40),buttons=1));self.assertEqual(p.selected,{'Vertex1','Vertex2'})
        p.brush.return_value={'Vertex3'};self.assertTrue(self.event(E.MouseButtonRelease,(40,50)));self.assertIsNone(p.drag);self.assertEqual(p.selected,{'Vertex1','Vertex2','Vertex3'})
        p.brush.reset_mock();self.assertFalse(self.event(E.MouseMove,(50,60)));p.brush.assert_not_called()
    def test_lost_release(self):
        self.event(E.MouseButtonPress,buttons=1);self.p.brush.reset_mock();self.assertFalse(self.event(E.MouseMove,(80,80),buttons=0));self.assertIsNone(self.p.drag);self.p.brush.assert_not_called()
    def test_release_outside_viewport(self):
        self.event(E.MouseButtonPress,buttons=1);self.event(E.MouseMove,(20,30),buttons=1)
        self.assertTrue(self.event(E.MouseButtonRelease,(900,900),watched=self.panel_widget));self.assertIsNone(self.p.drag);self.p.brush.assert_called_with((10,20),(20,30))
    def test_press_in_task_panel(self):
        self.assertFalse(self.event(E.MouseButtonPress,watched=self.panel_widget));self.p.brush.assert_not_called();self.assertIsNone(self.p.drag)
    def test_middle_navigation(self):
        self.assertFalse(self.event(E.MouseButtonPress,button=4,buttons=4));self.assertFalse(self.event(E.MouseMove,buttons=4));self.assertFalse(self.event(E.MouseButtonRelease,button=4));self.p.brush.assert_not_called()
    def test_right_click_keeps_selection(self):
        self.p.selected={'Vertex7'};self.assertTrue(self.event(E.MouseButtonPress,button=2,buttons=2));self.assertTrue(self.event(E.MouseButtonRelease,button=2));self.assertEqual(self.p.selected,{'Vertex7'});self.p.sync.assert_called_with({'Vertex7'},{'Vertex7'})
    def test_right_cancels_pending_box(self):
        self.p.method.currentIndex=lambda:1;self.event(E.MouseButtonPress,buttons=1);self.event(E.MouseMove,buttons=1);self.event(E.MouseButtonPress,button=2,buttons=3);self.event(E.MouseButtonRelease,button=1);self.p.box.assert_not_called()
    def test_multiple_rectangles(self):
        p=self.p;p.method.currentIndex=lambda:1
        self.event(E.MouseButtonPress,(10,20),buttons=1);self.event(E.MouseButtonRelease,(20,30));p.box.return_value={'Vertex4'}
        self.event(E.MouseButtonPress,(15,25),buttons=1);self.event(E.MouseButtonRelease,(30,40));self.assertEqual(p.selected,{'Vertex2','Vertex3','Vertex4'})
    def test_deactivation(self):
        self.event(E.MouseButtonPress,buttons=1);self.event(E.ApplicationDeactivate);self.assertIsNone(self.p.drag);self.p.brush.reset_mock();self.event(E.MouseMove);self.p.brush.assert_not_called()
    def test_other_document(self):
        self.app.ActiveDocument=object();self.assertFalse(self.event(E.MouseButtonPress));self.p.brush.assert_not_called()
    def test_cleanup(self):
        self.env['uninstall'](self.p);self.qtapp.removeEventFilter.assert_called_once_with(self.guard);self.assertFalse(self.event(E.MouseButtonPress))
    def test_coin_fallback_release(self):
        p=self.p;p.begin_gesture((1,2));self.event(E.MouseButtonRelease,watched=self.panel_widget);self.assertIsNone(p.drag)

    def test_move_receiver_changes_does_not_cancel(self):
        p=self.p;self.event(E.MouseButtonPress,buttons=1)
        self.qtapp.widgetAt.return_value=self.viewport
        p.brush.return_value={'Vertex9'}
        self.assertTrue(self.event(E.MouseMove,(40,50),buttons=1,watched=widget('QWindow')))
        self.assertEqual(p.selected,{'Vertex1','Vertex9'});self.assertIsNotNone(p.drag)
        self.event(E.MouseButtonRelease,(40,50),watched=widget('QWindow'));self.assertIsNone(p.drag)

    def test_unrelated_window_deactivate_does_not_cancel(self):
        self.event(E.MouseButtonPress,buttons=1)
        self.event(E.WindowDeactivate,buttons=1,watched=self.panel_widget)
        self.assertIsNotNone(self.p.drag)

    def test_poll_motion_and_lost_release_commits_box(self):
        p=self.p;p.method.currentIndex=lambda:1
        self.event(E.MouseButtonPress,(10,20),buttons=1)
        self.qtapp.widgetAt.return_value=self.viewport
        p.view.getCursorPos.return_value=(50,60);self.guard.poll()
        self.assertEqual(p.drag,((10,20),(50,60)))
        self.physical=False;p.view.getCursorPos.return_value=(90,100);self.guard.poll()
        p.box.assert_called_once_with((10,20),(50,60));self.assertIsNone(p.drag)
        self.guard.timer.stop.assert_called()

    def test_poll_brush_no_paint_after_release(self):
        p=self.p;self.event(E.MouseButtonPress,buttons=1)
        self.qtapp.widgetAt.return_value=self.viewport;p.view.getCursorPos.return_value=(30,40)
        p.brush.return_value={'Vertex5'};self.guard.poll();self.assertIn('Vertex5',p.selected)
        p.brush.reset_mock();self.physical=False;p.view.getCursorPos.return_value=(50,70);self.guard.poll()
        p.brush.assert_not_called();self.assertIsNone(p.drag)

    def test_false_event_flag_while_physically_pressed(self):
        self.event(E.MouseButtonPress,buttons=1)
        self.assertTrue(self.event(E.MouseMove,(40,50),buttons=0,physical=True));self.assertIsNotNone(self.p.drag)

    def test_no_paint_over_panel_even_with_grab(self):
        self.event(E.MouseButtonPress,buttons=1);self.p.brush.reset_mock()
        self.qtapp.widgetAt.return_value=self.panel_widget
        self.assertTrue(self.event(E.MouseMove,(500,500),buttons=1));self.p.brush.assert_not_called();self.assertIsNotNone(self.p.drag)

    def test_duplicate_coin_press_keeps_box_anchor(self):
        self.p.method.currentIndex=lambda:1;self.event(E.MouseButtonPress,(10,20),buttons=1)
        self.guard.coin_button(True,(30,40));self.assertEqual(self.p.drag[0],(10,20))
        self.guard.coin_motion((50,60));self.event(E.MouseButtonRelease,(50,60));self.guard.coin_button(False,(50,60))
        self.p.box.assert_called_once_with((10,20),(50,60))

    def test_wheel_radius_and_zoom(self):
        p=self.p;p.radius=Mock();p.radius.value.return_value=14;p.radius.minimum.return_value=3;p.radius.maximum.return_value=60
        self.assertTrue(self.event(E.Wheel,delta=120));p.radius.setValue.assert_called_once_with(16)
        p.radius.setValue.reset_mock();self.assertFalse(self.event(E.Wheel,delta=120,mods=8));p.radius.setValue.assert_not_called()
        p.method.currentIndex=lambda:1;self.assertFalse(self.event(E.Wheel,delta=120));p.radius.setValue.assert_not_called()

    def test_wheel_high_resolution_and_limits(self):
        p=self.p;p.radius=Mock();p.radius.value.return_value=59;p.radius.minimum.return_value=3;p.radius.maximum.return_value=60
        self.event(E.Wheel,delta=60);p.radius.setValue.assert_not_called()
        self.event(E.Wheel,delta=60);p.radius.setValue.assert_called_once_with(60)
        p.radius.setValue.reset_mock();p.radius.value.return_value=3;self.event(E.Wheel,delta=-120);p.radius.setValue.assert_called_once_with(3)

    def test_wheel_on_panel_not_intercepted(self):
        self.p.radius=Mock();self.assertFalse(self.event(E.Wheel,delta=120,watched=self.panel_widget));self.p.radius.setValue.assert_not_called()

    def test_right_cancellation_consumes_late_left_release(self):
        self.event(E.MouseButtonPress,buttons=1);self.event(E.MouseButtonPress,button=2,buttons=3)
        self.assertTrue(self.event(E.MouseButtonRelease,button=1));self.assertIsNone(self.p.drag)
