import unittest, ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from freeform_tools_mesh_section_preview import preview_section,plane_frame,slider_level,level_slider
from freeform_tools_mesh_section_insert import insert_section
from freeform_tools_mesh_elements import Elements
from test_mesh_contours_0287 import tube

class SectionPreviewTests(unittest.TestCase):
    def setUp(self):self.p,self.f=tube(48);self.e=Elements(self.f,len(self.p))
    def compare(self,p,f,axis,level):
        e=Elements(f,len(p));a=preview_section(p,e,axis,level);b=insert_section(p,f,axis,level)
        self.assertTrue(a.closed);self.assertFalse(a.near_vertex);self.assertEqual(a.added_vertices,b.added_vertices);self.assertEqual(a.triangles,len(b.faces))
        be=Elements(b.faces,len(b.points));actual=b.points[be.edges[list(b.edges)]]
        canon=lambda ss:sorted(tuple(sorted(tuple(np.round(v,11)) for v in pair)) for pair in ss)
        self.assertEqual(canon(a.segments),canon(actual));return a
    def test_intermediate(self):self.compare(self.p,self.f,2,2.1)
    def test_existing_and_caps(self):
        for z in [0.,4.,8.]:self.compare(self.p,self.f,2,z)
    def test_axes_and_translation(self):
        for axis in (0,1,2):
            p=np.roll(self.p,axis-2,axis=1)+[20.,30.,40.];self.compare(p,self.f,axis,[20.,30.,40.][axis]+2.1)
    def test_irregular(self):
        p=self.p.copy();p[:,2]+=.15*np.sin(np.arange(len(p))*.7);self.compare(p,self.f,2,2.1)
    def test_no_mutation(self):
        p=self.p.copy();f=self.f.copy();preview_section(p,self.e,2,2.1);np.testing.assert_array_equal(p,self.p);np.testing.assert_array_equal(f,self.f)
    def test_outside_and_near_vertex(self):
        self.assertFalse(preview_section(self.p,self.e,2,100).closed);self.assertTrue(preview_section(self.p,self.e,2,4+1e-10).near_vertex)
    def test_two_objects(self):
        p=np.vstack((self.p,self.p+[20,0,0]));f=np.vstack((self.f,self.f+len(self.p)));self.compare(p,f,2,2.1)
    def test_frame(self):
        for a in range(3):np.testing.assert_array_equal(plane_frame(self.p,a,.123)[:,a],.123)
    def test_slider(self):
        lo,hi=-20,80
        for i in [0,1,2333,5000,10000]:self.assertEqual(level_slider(lo,hi,slider_level(lo,hi,i)),i)
        self.assertEqual(slider_level(lo,hi,-1),lo);self.assertEqual(slider_level(lo,hi,20000),hi)
    def test_vertex_hit(self):
        p=np.array([[0,0,0],[1,0,0],[0,1,-1],[0,0,1]],float);f=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
        if np.linalg.det(p[1:]-p[0])<0:f=f[:,::-1]
        self.compare(p,f,2,0.)

# Extract actual panel methods to verify drag and preview-only dispatch.
from freeform_tools_math import axis_parameter,segment_distance
from freeform_tools_gizmo_math import AXES
import math
path=Path(__file__).resolve().parents[1]/'freeform_tools_mesh_edit.py';tree=ast.parse(path.read_text());c=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');c.body=[n for n in c.body if isinstance(n,ast.FunctionDef) and n.name in {'section_mouse','section_motion','mouse','motion','finish_pointer_drag','undo','accept','close_section','area_active'}]
coin=SimpleNamespace(SoMouseButtonEvent=SimpleNamespace(BUTTON1=1),SoButtonEvent=SimpleNamespace(UP=0,DOWN=1))
env=dict(coin=coin,np=np,math=math,vec=np.asarray,AXES=AXES,segment_distance=segment_distance,axis_parameter=axis_parameter,tr=str,report=Mock(),traceback=__import__('traceback'))
exec(compile(ast.Module(body=[c],type_ignores=[]),'sectionpanel','exec'),env)
class SectionPanelTests(unittest.TestCase):
    def setUp(self):
        p=self.p=env['MeshEditPanel']();p.closed=False;p.section_active=True;p.drag=None;p.section_handle=((0,0,0),(70,0,0));p.view=SimpleNamespace(getPointOnScreen=lambda q:tuple(q[:2]));p.ray=lambda pos:((pos[0],pos[1],-10),(pos[0],pos[1],10));p.section_axis=SimpleNamespace(currentIndex=lambda:0);p.section_level=Mock();p.section_level.value.return_value=15.;p.section_info=Mock();p.select_contour=Mock();p.box_input=SimpleNamespace(navigation=False,arm_drag=Mock(),finish=lambda *a:p.finish_pointer_drag(),release=Mock())
    def click(self,pixel,state=1):
        e=SimpleNamespace(getButton=lambda:1,getState=lambda:state,getPosition=lambda:SimpleNamespace(getValue=lambda:pixel));cb=SimpleNamespace(getEvent=lambda:e,setHandled=Mock());self.p.mouse(cb);return cb
    def test_drag_absolute(self):
        self.click((50,0));self.assertTrue(self.p.drag['section']);cb=SimpleNamespace(getEvent=lambda:SimpleNamespace(getPosition=lambda:SimpleNamespace(getValue=lambda:(55,0))),setHandled=Mock());self.p.motion(cb);self.p.section_level.setValue.assert_called_once_with(20.);self.click((55,0),0);self.assertIsNone(self.p.drag)
    def test_no_normal_selection(self):
        self.click((20,30));self.assertIsNone(self.p.drag);self.p.select_contour.assert_not_called();self.assertFalse(self.p.area_active())
    def test_accept_requires_section_confirmation(self):self.assertFalse(self.p.accept());self.p.section_info.setText.assert_called_once()
    def test_undo_cancels_preview(self):self.p.close_section=Mock();self.p.undo();self.p.close_section.assert_called_once()
    def test_cancel_removes_overlay(self):
        p=self.p;p.section_timer=Mock();p.section_overlay=object();p.root=Mock();p.section_panel=Mock();p.editor_panel=Mock();p.redraw=Mock();p.close_section();self.assertFalse(p.section_active);self.assertIsNone(p.section_overlay);p.root.removeChild.assert_called_once();p.redraw.assert_called_once()
