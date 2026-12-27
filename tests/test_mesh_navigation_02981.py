"""Actual direct mesh event observer, mocked Qt and panel at the boundary."""
import ast, math, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

E=NS(MouseButtonPress=1,MouseButtonRelease=2,MouseButtonDblClick=3,MouseMove=4,ApplicationDeactivate=5)
Q=NS(LeftButton=1,RightButton=2,MiddleButton=4)
class BoxInput:
    def __init__(self,panel):
        self.panel=panel;self.last=None;self.owned=False;self.timer=Mock();self.pos=(0,0)
    def release(self):self.timer.stop();self.last=None;self.owned=False
    def move(self,p):
        if p!=self.last:self.last=p;self.panel.draw_box(p)
    def position(self):return self.pos
    def inside(self,watched=True):return bool(watched)
    def detach(self):self.release();self.panel=None

tree=ast.parse((Path(__file__).resolve().parents[1]/'freeform_tools_mesh_selection_input.py').read_text())
env=dict(math=math,BoxInput=BoxInput,QtCore=NS(QEvent=E,Qt=Q),report=Mock(),physical_left=lambda:False,is_viewport=bool)
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef)],type_ignores=[]),'observer','exec'),env)

class Navigation(unittest.TestCase):
    def setUp(self):
        p=self.p=NS(closed=False,box_start=None,brush_stroke=None,drag=None,area_active=lambda:True,draw_box=Mock(),click_element=Mock())
        p.begin_box=Mock(side_effect=lambda pos,ctrl:setattr(p,'box_start',(pos,ctrl)))
        p.finish_box=Mock(side_effect=lambda pos:setattr(p,'box_start',None))
        p.cancel_area=Mock(side_effect=lambda:setattr(p,'box_start',None))
        p.finish_pointer_drag=Mock(side_effect=lambda:setattr(p,'drag',None))
        self.g=env['MeshSelectionInput'](p)
    def event(self,kind,button=0,buttons=0,pos=(10,20),inside=True):
        self.g.pos=pos
        e=NS(type=lambda:kind,button=lambda:button,buttons=lambda:buttons)
        self.assertFalse(self.g.eventFilter(inside,e),'native event swallowed')
    def test_native_cube_without_coin_press(self):
        self.event(E.MouseButtonPress,1,1);self.event(E.MouseButtonRelease,1,0)
        self.p.begin_box.assert_not_called();self.p.click_element.assert_not_called()
    def test_middle_orbit(self):
        self.event(E.MouseButtonPress,4,4);self.assertTrue(self.g.navigation)
        self.g.arm_area((10,20),False);self.event(E.MouseMove,buttons=4)
        self.event(E.MouseButtonRelease,4,0);self.assertFalse(self.g.navigation)
        self.p.begin_box.assert_not_called()
    def test_right_first_pan(self):
        self.event(E.MouseButtonPress,2,2);self.event(E.MouseButtonPress,1,3)
        self.g.arm_click((10,20),False);self.event(E.MouseMove,buttons=3)
        self.event(E.MouseButtonRelease,2,1);self.assertTrue(self.g.navigation)
        self.event(E.MouseButtonRelease,1,0);self.p.click_element.assert_not_called()
    def test_left_first_pan_cancels_pending_area(self):
        self.event(E.MouseButtonPress,1,1);self.g.arm_area((10,20),False)
        self.event(E.MouseButtonPress,2,3);self.event(E.MouseButtonRelease,2,1)
        self.event(E.MouseButtonRelease,1,0);self.p.begin_box.assert_not_called()
    def test_chord_interrupts_active_area(self):
        self.g.arm_area((10,20),False);self.event(E.MouseMove,buttons=1,pos=(25,30))
        self.event(E.MouseButtonPress,2,3);self.p.cancel_area.assert_called_once()
        self.event(E.MouseButtonRelease,1,2);self.event(E.MouseButtonRelease,2,0)
        self.p.finish_box.assert_not_called()
    def test_click_once_after_release(self):
        self.g.arm_click((10,20),True);self.p.click_element.assert_not_called()
        self.event(E.MouseButtonRelease,1,0);self.g.finish((10,20))
        self.p.click_element.assert_called_once_with((10,20),True)
    def test_box_once_after_release(self):
        self.g.arm_area((10,20),True)
        self.event(E.MouseMove,buttons=1,pos=(30,40));self.event(E.MouseButtonRelease,1,0,pos=(50,60))
        self.g.finish((50,60));self.p.begin_box.assert_called_once_with((10,20),True)
        self.p.finish_box.assert_called_once_with((50,60))
    def test_drag_release_and_navigation(self):
        self.p.drag={'mode':0};self.g.arm_drag();self.event(E.MouseButtonRelease,1,0)
        self.p.finish_pointer_drag.assert_called_once();self.assertIsNone(self.p.drag)
        self.event(E.MouseButtonPress,4,4);self.event(E.MouseButtonRelease,4,0)
        self.p.finish_pointer_drag.assert_called_once()
    def test_lost_release_finishes_at_last_point(self):
        self.g.arm_area((10,20),False);self.g.move((30,40));self.g.pos=(90,100)
        self.g.poll();self.p.finish_box.assert_called_once_with((30,40))
    def test_deactivate_and_detach(self):
        self.g.arm_click((10,20),False);self.event(E.ApplicationDeactivate)
        self.assertIsNone(self.g.pending);self.g.detach()
        self.event(E.MouseButtonPress,1,1);self.p.click_element.assert_not_called()
    def test_cursor_move_cancels_non_edit_click(self):
        self.g.arm_click((10,20),False);self.event(E.MouseMove,buttons=1,pos=(50,60))
        self.event(E.MouseButtonRelease,1,0,pos=(50,60));self.p.click_element.assert_not_called()

if __name__=='__main__':unittest.main()
