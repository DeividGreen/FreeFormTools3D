import unittest
from freeform_tools_paint_math import *
class PaintMath(unittest.TestCase):
    def test_segment(self):self.assertEqual(segment_distance((5,3),(0,0),(10,0)),3)
    def test_endpoint(self):self.assertEqual(segment_distance((13,4),(0,0),(10,0)),5)
    def test_click(self):self.assertEqual(segment_distance((3,4),(0,0),(0,0)),5)
    def test_fast_stroke(self):
        a=stroke_samples((0,0),(100,0));self.assertEqual((a[0],a[-1]),((0,0),(100,0)));self.assertLessEqual(max(math.dist(p,q) for p,q in zip(a,a[1:])),5)
    def test_box_both_directions(self):
        self.assertTrue(in_box((3,4),(10,10),(0,0)));self.assertFalse(in_box((11,4),(0,0),(10,10)))
    def test_add_remove(self):
        self.assertEqual(update_selection({'Vertex1'},{'Vertex1','Vertex2'}),{'Vertex1','Vertex2'});self.assertEqual(update_selection({'Vertex1','Vertex2'},{'Vertex1'},True),{'Vertex2'})
    def test_filter(self):
        info={'Document':'D','Object':'Box','Component':'Face1'};self.assertEqual(pick_matches(info,'D','Box','Face'),'Face1');self.assertIsNone(pick_matches(info,'D','Box','Vertex'));self.assertIsNone(pick_matches(info,'D','Other','Face'));self.assertIsNone(pick_matches(None,'D','Box','Face'))

from test_gizmo import function
from types import SimpleNamespace
from unittest.mock import Mock

class PaintFlow(unittest.TestCase):
    def panel(self,kind='Vertex'):
        return SimpleNamespace(current=lambda:kind, box_rule=SimpleNamespace(currentIndex=lambda:0), radius=SimpleNamespace(value=lambda:8),operation=SimpleNamespace(currentIndex=lambda:0), selected=set(), projected={'Vertex1':[(5,0)],'Vertex2':[(50,1)],'Vertex3':[(50,40)]}, samples={'Vertex1':['a'],'Vertex2':['b'],'Vertex3':['c']}, visible=Mock(return_value=True), through=SimpleNamespace(isChecked=lambda:False),doc=SimpleNamespace(Name='D'),obj=SimpleNamespace(Name='Box'))
    def test_drag_vertex(self):
        p=self.panel(); fn=function('freeform_tools_paint.py','brush',globals().copy(),'PaintPanel');self.assertEqual(fn(p,(0,0),(100,0)),{'Vertex1','Vertex2'})
    def test_visibility_gate(self):
        p=self.panel();p.visible.side_effect=lambda n,*_:n!='Vertex2';fn=function('freeform_tools_paint.py','brush',globals().copy(),'PaintPanel');self.assertEqual(fn(p,(0,0),(100,0)),{'Vertex1'})
    def test_box_group(self):
        p=self.panel();fn=function('freeform_tools_paint.py','box',globals().copy(),'PaintPanel');self.assertEqual(fn(p,(60,10),(0,-10)),{'Vertex1','Vertex2'})
    def test_faces_dispatch(self):
        p=self.panel('Face');p.face_hits=Mock(return_value={'Face1'});fn=function('freeform_tools_paint.py','brush',globals().copy(),'PaintPanel');self.assertEqual(fn(p,(0,0),(100,0)),{'Face1'});p.face_hits.assert_called_once_with((0,0),(100,0),8)
    def test_partial_box_dispatch(self):
        p=self.panel('Face');p.face_hits=Mock(return_value={'Face1'});fn=function('freeform_tools_paint.py','box',globals().copy(),'PaintPanel');self.assertEqual(fn(p,(3,3),(5,5)),{'Face1'});p.face_hits.assert_called_once_with((3,3),(5,5),complete=False)

class FaceIntersection(unittest.TestCase):
    def panel(self,through=True):
        # Two large triangles project to the same position; one is hidden.
        t=((0,0),(100,0),(0,100));rec=[(bounds(t),t)]
        p=SimpleNamespace(face_projection={'Face1':(bounds(t),rec),'Face2':(bounds(t),rec)},operation=SimpleNamespace(currentIndex=lambda:0),selected=set(),through=SimpleNamespace(isChecked=lambda:through),doc=SimpleNamespace(Name='D'),obj=SimpleNamespace(Name='Box'))
        p.view=SimpleNamespace(getObjectInfo=lambda xy,*r:{'Document':'D','Object':'Box','Component':'Face1'})
        fn=function('freeform_tools_paint.py','face_visible',globals().copy(),'PaintPanel');p.face_visible=lambda *a:fn(p,*a)
        hit=function('freeform_tools_paint.py','face_hits',globals().copy(),'PaintPanel');p.face_hits=lambda *a,**kw:hit(p,*a,**kw)
        return p
    def test_rectangle_inside_face_far_from_center(self):self.assertEqual(self.panel().face_hits((2,2),(4,4)),{'Face1','Face2'})
    def test_partial_edge_crossing_without_vertices(self):self.assertEqual(self.panel().face_hits((40,48),(70,53)),{'Face1','Face2'})
    def test_aabb_corner_is_not_face(self):self.assertEqual(self.panel().face_hits((80,80),(90,90)),set())
    def test_full_containment(self):
        p=self.panel();self.assertEqual(p.face_hits((2,2),(4,4),complete=True),set());self.assertEqual(p.face_hits((-1,-1),(101,101),complete=True),{'Face1','Face2'})
    def test_visible_only(self):self.assertEqual(self.panel(False).face_hits((2,2),(4,4)),{'Face1'})
    def test_brush_inside_face(self):self.assertEqual(self.panel().face_hits((3,4),(7,5),2),{'Face1','Face2'})
    def test_brush_visible_only(self):self.assertEqual(self.panel(False).face_hits((3,4),(7,5),2),{'Face1'})
    def test_brush_fast_crossing(self):self.assertEqual(self.panel().face_hits((-20,10),(120,10),2),{'Face1','Face2'})
    def test_brush_does_not_select_outside_triangle(self):self.assertEqual(self.panel().face_hits((80,80),(90,90),2),set())
    def test_brush_grazing_edge(self):self.assertEqual(self.panel().face_hits((50,-2),(60,-2),3),{'Face1','Face2'})
    def test_edge_contact_only(self):self.assertEqual(self.panel().face_hits((30,-4),(60,0)),set())
    def test_hole_respected(self):
        p=self.panel();p.face_projection={'Face1':((0,0,100,100),[(bounds(t),t) for t in (((0,0),(100,0),(100,30)),((0,0),(100,30),(0,30)),((0,70),(100,70),(100,100)),((0,70),(100,100),(0,100)))])};self.assertEqual(p.face_hits((40,40),(60,60)),set())
