import ast, math, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from freeform_tools_mesh_contours import ContourIndex, geometric_section, combine_selection, nearest_candidate
from freeform_tools_mesh_elements import Elements
from freeform_tools_mesh_gizmo_view import screen_scale
from freeform_tools_math import segment_distance, axis_parameter
from freeform_tools_gizmo_math import AXES,ring_points,ring_hit,radial
from test_mesh_contours_0287 import tube


class Sections(unittest.TestCase):
    def setUp(self):self.n=48;self.p,self.f=tube(self.n);self.e=Elements(self.f,len(self.p))
    def section(self,z,r):return geometric_section(self.p,self.e,2,z,[r,0,z])
    def test_smooth_cut_outer(self):
        q=self.section(2,5);self.assertTrue(q.closed);self.assertEqual(q.segments,96);self.assertEqual(len(q.vertices),96);self.assertTrue(np.all(np.linalg.norm(self.p[list(q.vertices),:2],axis=1)>4.99))
    def test_inner_not_outer(self):
        q=self.section(2,3);self.assertTrue(q.closed);np.testing.assert_allclose(np.linalg.norm(self.p[list(q.vertices),:2],axis=1),3)
    def test_existing_ring_exact(self):
        q=self.section(4,5);self.assertTrue(q.closed);self.assertEqual(len(q.edges),48);self.assertEqual(len(q.vertices),48);np.testing.assert_allclose(self.p[list(q.vertices),2],4)
    def test_coplanar_cap_no_diagonals(self):
        for r in (3,5):
            q=self.section(8,r);self.assertTrue(q.closed);self.assertEqual(len(q.edges),48);np.testing.assert_allclose(np.linalg.norm(self.p[list(q.vertices),:2],axis=1),r)
        self.assertFalse(self.section(8,4).edges)
    def test_multiple_sections_and_remove(self):
        a=self.section(2,3);b=self.section(6,5);self.assertFalse(set(a.edges)&set(b.edges));s=combine_selection(a.edges,b.edges);self.assertEqual(len(s),192);self.assertEqual(combine_selection(s,a.edges,True),set(b.edges))
    def test_rotated_axis(self):
        p=self.p[:,[2,0,1]];q=geometric_section(p,self.e,0,2,[2,5,0]);self.assertTrue(q.closed);self.assertEqual(q.edges,self.section(2,5).edges)
    def test_separate_components(self):
        p=np.vstack([self.p,self.p+[20,0,0]]);f=np.vstack([self.f,self.f+len(self.p)]);e=Elements(f,len(p));q=geometric_section(p,e,2,2,[25,0,2]);self.assertTrue(q.closed);self.assertTrue(min(q.vertices)>=len(self.p))
    def test_tangent_and_outside(self):
        self.assertFalse(geometric_section(self.p,self.e,2,50,[5,0,50]).edges)
    def test_irregular_ring(self):
        p=self.p.copy();p[:,2]+=0.12*np.sin(np.arange(len(p))*0.9)
        # choose point on an actual crossing edge at level 4
        a,b=p[self.e.edges].transpose(1,0,2);cross=np.flatnonzero((a[:,2]-4)*(b[:,2]-4)<0);i=cross[0];target=a[i]+(b[i]-a[i])*((4-a[i,2])/(b[i,2]-a[i,2]));q=geometric_section(p,self.e,2,4,target);self.assertTrue(q.closed);self.assertGreater(q.segments,48)

class ScreenScale(unittest.TestCase):
    def test_zoom_in_out(self):
        for k in (.02,.5,20,2000):
            project=lambda q:np.round(q[:2]*k)
            size=screen_scale(project,[1,2,3],[1,0,0],.1)
            self.assertLessEqual(abs(np.linalg.norm(project(np.array([1+size,2,3]))-project(np.array([1,2,3])))-85),1)
    def test_perspective_pivot_depth(self):
        project=lambda q:q[:2]*800/q[2]
        for z in (2,20,200):self.assertAlmostEqual(screen_scale(project,[0,0,z],[1,0,0],1),85*z/800)
    def test_right_vector_normalized(self):self.assertAlmostEqual(screen_scale(lambda q:q[:2]*10,[0,0,0],[0,2,0],1),8.5)

# Extract actual GUI event methods and exercise dispatch without FreeCAD.
path=Path(__file__).resolve().parents[1]/'freeform_tools_mesh_edit.py';tree=ast.parse(path.read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');cls.body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in {'mouse','click_element','select_contour','contour_probes','refresh_gizmo'}]
coin=SimpleNamespace(SoMouseButtonEvent=SimpleNamespace(BUTTON1=1),SoButtonEvent=SimpleNamespace(UP=0,DOWN=1))
env=dict(coin=coin,np=np,math=math,tup=tuple,vec=np.asarray,AXES=AXES,segment_distance=segment_distance,axis_parameter=axis_parameter,ring_points=ring_points,ring_hit=ring_hit,radial=radial,tr=str,report=Mock(),traceback=__import__('traceback'),ContourIndex=ContourIndex,geometric_section=geometric_section,combine_selection=combine_selection,nearest_candidate=nearest_candidate)
exec(compile(ast.Module(body=[cls],type_ignores=[]),'panel','exec'),env)

class PanelDispatch(unittest.TestCase):
    def setUp(self):
        p=self.p=env['MeshEditPanel']();p.closed=False;p.ids=[0,1];p.target=np.zeros(3);p.scale=85.;p.box_start=None;p.drag=None;p.area_active=lambda:False;p.selection_mode=SimpleNamespace(currentIndex=lambda:3);p.mode=SimpleNamespace(currentIndex=lambda:0);p.view=SimpleNamespace(getPointOnScreen=lambda q:tuple(q[:2]));p.ray=lambda pos:((pos[0],pos[1],-10),(pos[0],pos[1],10));p.end_stage=Mock();p.start_stage=Mock(return_value=SimpleNamespace(pivot=np.zeros(3)));p.select_contour=Mock();p.status=Mock();p.box_input=SimpleNamespace(navigation=False,arm_click=Mock(),arm_drag=Mock(),release=Mock(),finish=Mock())
    def click(self,pixel,ctrl=False):
        e=SimpleNamespace(getButton=lambda:1,getState=lambda:1,getPosition=lambda:SimpleNamespace(getValue=lambda:pixel),wasCtrlDown=lambda:ctrl);cb=SimpleNamespace(getEvent=lambda:e,setHandled=Mock());self.p.mouse(cb)
        cb.setHandled.assert_not_called()
        if self.p.box_input.arm_click.called:
            self.p.click_element(*self.p.box_input.arm_click.call_args.args)
        return cb
    def test_gizmo_has_priority_in_contour_mode(self):
        self.click((70,0));self.assertIsNotNone(self.p.drag);self.assertEqual(self.p.drag['axis'],0);self.p.select_contour.assert_not_called()
    def test_ctrl_bypasses_gizmo(self):
        self.click((70,0),True);self.p.select_contour.assert_called_once_with((70,0),True);self.assertIsNone(self.p.drag)
    def test_click_elsewhere_adds_contour(self):
        self.click((50,50));self.p.select_contour.assert_called_once_with((50,50),False);self.assertIsNone(self.p.drag)
    def test_camera_refresh(self):
        p=self.p;p.gizmo_overlay=object();p.gizmo_view_key=('old',(100,100));p.view.getCamera=lambda:'new';p.view.getSize=lambda:(100,100);p.redraw_gizmo=Mock();p.refresh_gizmo();p.redraw_gizmo.assert_called_once();p.redraw_gizmo.reset_mock();p.drag={};p.refresh_gizmo();p.redraw_gizmo.assert_not_called()

class PanelSection(unittest.TestCase):
    def setUp(self):
        p=self.p=env['MeshEditPanel']();p.points,f=tube();p.elements=Elements(f,len(p.points));p.contour_cache=None;p.contour_mode=SimpleNamespace(currentIndex=lambda:6);p.contour_angle=SimpleNamespace(value=lambda:25);p.contour_tol=SimpleNamespace(value=lambda:.01);p.element_mode=SimpleNamespace(currentIndex=lambda:1);p.element_ids=[];p.choose_side=Mock();p.expand=lambda ids:set(ids);p.select=lambda ids:setattr(p,'element_ids',sorted(ids));p.selection_feedback=Mock();p.view=SimpleNamespace(getPointOnScreen=lambda q:(q[0],q[2]));p.pick_facet=lambda click:(0,np.array([5,0,2]))
    def test_section_selection_and_subtraction(self):
        p=self.p;p.select_contour((5,2),False);self.assertEqual(len(p.element_ids),96);p.select_contour((5,2),True);self.assertEqual(len(p.element_ids),0)
    def test_feature_recovery_at_silhouette(self):
        p=self.p;p.contour_mode=SimpleNamespace(currentIndex=lambda:0);seed=p.elements.lookup(1)[(96,97)];fi=np.argwhere(p.elements.face_edges==seed)[0,0];p.pick_facet=lambda click:None if click==(5,8) else (fi,np.array([5,0,8]));p.select_contour((5,8),False);self.assertEqual(len(p.element_ids),48)

if __name__=='__main__':unittest.main()
