import ast, unittest
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from freeform_tools_mesh_direct_adaptive import refine_transform,face_parents
from freeform_tools_mesh_transform_stage import TransformStage
from freeform_tools_mesh_edit_core import influence
from freeform_tools_mesh_ffd import validate,edge_data
from freeform_tools_mesh_elements import Elements
from freeform_tools_mesh_geodesic import SurfaceGraph
from test_mesh_contours_0287 import tube
from test_mesh_live_panel_0285 import BASE,env,methods,Field
import traceback

class Adaptive(unittest.TestCase):
    def setUp(self):self.p,self.f=tube(24);self.e=Elements(self.f,len(self.p))
    def run_refine(self,mode=0,element_ids=(0,),geo=False,limit=300000,values=(0,0,.7),transform=0,tol=.02):
        p,f=self.p,self.f;ids=self.e.vertices(mode,element_ids);radius=5;d=None
        if geo:
            graph=SurfaceGraph(self.e.edges,len(p));w=graph.influence(p,ids,radius);d=graph.distances(p,ids,radius+np.linalg.norm(np.ptp(p,axis=0)))
        else:w=influence(p,ids,radius)
        stage=TransformStage(p,ids,transform,w);q=stage.preview(values)
        r=refine_transform(stage,f,q,values,radius,'smooth',tol,mode,element_ids,d,limit=limit)
        np.testing.assert_array_equal(r.points[:len(p)],q);validate(r.points,r.faces)
        self.assertTrue(np.all(edge_data(r.faces)[-1]==2));self.assertLessEqual(len(r.faces),limit)
        return r,stage
    def test_refine_translation(self):
        r,s=self.run_refine();self.assertGreater(len(r.faces),len(self.f));self.assertLessEqual(r.error,.02);self.assertEqual(r.elements,[0]);self.assertFalse(r.limited)
    def test_neutral(self):
        r,s=self.run_refine(values=(0,0,0));self.assertEqual(r.passes,0);np.testing.assert_array_equal(r.faces,self.f)
    def test_budget(self):
        r,s=self.run_refine(limit=len(self.f)+8,tol=.001);self.assertTrue(r.limited);self.assertEqual(len(r.faces),len(self.f)+8)
    def test_geodesic(self):
        r,s=self.run_refine(geo=True);self.assertGreater(r.passes,0);self.assertTrue(np.all(r.weights>=0))
    def test_geodesic_disconnected(self):
        p,f=self.p,self.f;self.p=np.vstack((p,p+[.1,0,15.]));self.f=np.vstack((f,f+len(p)));self.e=Elements(self.f,len(self.p));r,s=self.run_refine(geo=True)
        np.testing.assert_array_equal(r.points[len(p):2*len(p)],self.p[len(p):]);self.assertTrue(np.all(r.weights[len(p):2*len(p)]==0));self.assertTrue(np.all(r.weights[2*len(p):]>=0))
    def test_rotation_scale(self):
        for mode,values in ((1,(12,5,0)),(2,(1.2,.95,1))):
            r,s=self.run_refine(values=values,transform=mode,tol=.01);self.assertGreater(r.passes,0)
    def test_edge_selection(self):
        r,s=self.run_refine(1,[0,3]);e=Elements(r.faces,len(r.points));np.testing.assert_array_equal(e.edges[r.elements],self.e.edges[[0,3]])
    def test_face_selection(self):
        r,s=self.run_refine(2,[1,7]);e=Elements(r.faces,len(r.points));self.assertEqual({tuple(x) for x in e.faces[r.elements]}, {tuple(x) for x in self.f[[1,7]]})

local=dict(env,np=np,Elements=Elements,SurfaceGraph=SurfaceGraph,refine_transform=refine_transform,report=Mock(),traceback=traceback)
t=ast.parse((BASE/'freeform_tools_mesh_edit.py').read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');c.body=[n for n in c.body if isinstance(n,ast.FunctionDef) and n.name in methods|{'stage_geometry','finalize_refinement','replace_topology','remember_topology'}];exec(compile(ast.Module(body=[c],type_ignores=[]),'adaptivepanel','exec'),local)
class AdaptivePanel(unittest.TestCase):
    def setUp(self):
        p,f=tube(24);x=self.x=local['MeshEditPanel']();x.points=p.copy();x.initial=p.copy();x.faces=f;x.initial_faces=f;x.mesh_field=SimpleNamespace(faces=f);x.history=[];x.revision=0;x.redraw=Mock();x.mesh_face_node=Mock();x.selection_feedback=Mock();x.refine_feedback=Mock();x.status=Mock();x.cancel_area=Mock();x.fields=[Field() for i in range(3)];x.syncing_fields=False;x.closed=False;x.mode=SimpleNamespace(currentIndex=lambda:0);x.element_mode=SimpleNamespace(currentIndex=lambda:0);x.ids=[0];x.element_ids=[0];x.elements=Elements(f,len(p));x.drag=None;x.stage=None;x.cache=None;x.weights=lambda:influence(x.points,x.ids,5);x.mirror_active=lambda:False;x.side=lambda:1;x.proportional=SimpleNamespace(isChecked=lambda:True);x.auto_refine=SimpleNamespace(isChecked=lambda:True);x.radius=SimpleNamespace(value=lambda:5);x.falloff=SimpleNamespace(currentIndex=lambda:0);x.refine_tol=SimpleNamespace(value=lambda:.02);x.distance_mode=SimpleNamespace(currentIndex=lambda:0)
        for w in x.fields:w.setEnabled=Mock();w.cb=x.numeric
    def test_refine_adjust_undo(self):
        x=self.x;x.fields[2].setValue(.7);x.finalize_refinement();self.assertGreater(len(x.faces),len(x.initial_faces));self.assertEqual(len(x.history),1);self.assertEqual(x.fields[2].value(),.7)
        x.fields[2].setValue(.9);self.assertEqual(len(x.faces),len(x.initial_faces));x.finalize_refinement();np.testing.assert_allclose(x.points[0],x.initial[0]+[0,0,.9]);self.assertEqual(len(x.history),1);x.undo();np.testing.assert_array_equal(x.points,x.initial);np.testing.assert_array_equal(x.faces,x.initial_faces)
    def test_neutral_removes_refinement(self):
        x=self.x;x.fields[2].setValue(.7);x.finalize_refinement();x.fields[2].setValue(0);self.assertEqual(len(x.history),0);np.testing.assert_array_equal(x.points,x.initial);np.testing.assert_array_equal(x.faces,x.initial_faces)
    def test_successive_stages(self):
        x=self.x;x.fields[2].setValue(.7);x.finalize_refinement();q=x.points.copy();f=x.faces.copy();x.new_stage();x.fields[2].setValue(.1);x.finalize_refinement();self.assertEqual(len(x.history),2);x.undo();np.testing.assert_array_equal(x.points,q);np.testing.assert_array_equal(x.faces,f)
