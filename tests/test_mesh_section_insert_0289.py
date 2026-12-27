import unittest, ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from freeform_tools_mesh_section_insert import insert_section
from freeform_tools_mesh_elements import Elements
from freeform_tools_mesh_ffd import validate,MeshBudgetError
from freeform_tools_mesh_contours import ContourIndex
from test_mesh_contours_0287 import tube

class InsertSection(unittest.TestCase):
    def setUp(self):self.p,self.f=tube(48)
    def test_interior_cut(self):
        p,f=self.p,self.f;r=insert_section(p,f,2,2.1);self.assertEqual(r.loops,2);self.assertEqual(r.added_vertices,192);self.assertEqual(len(r.faces),960)
        np.testing.assert_array_equal(r.points[:len(p)],p);self.assertAlmostEqual(validate(p,f),validate(r.points,r.faces),10)
        e=Elements(r.faces,len(r.points));np.testing.assert_array_equal(r.points[e.edges[list(r.edges)],2],2.1)
        self.assertFalse(np.any((r.points[r.faces,2].min(axis=1)<2.1)&(r.points[r.faces,2].max(axis=1)>2.1)))
        # Inner and outer loops are individually selectable via existing planar mode.
        idx=ContourIndex(r.points,e);seed=r.edges[0];c=idx.trace(seed,idx.plane_mask(seed,2,1e-8));self.assertTrue(c.closed);self.assertEqual(len(c.edges),96)
    def test_existing_ring(self):
        for z in [0.,4.,8.]:
            r=insert_section(self.p,self.f,2,z);self.assertEqual(r.loops,2);self.assertEqual(r.added_vertices,0);self.assertEqual(len(r.edges),96);np.testing.assert_array_equal(r.faces,self.f)
    def test_repeated(self):
        r=insert_section(self.p,self.f,2,2.1);s=insert_section(r.points,r.faces,2,2.1);self.assertEqual(s.added_vertices,0);self.assertEqual(s.loops,2);np.testing.assert_array_equal(s.faces,r.faces)
        t=insert_section(s.points,s.faces,2,6.2);self.assertEqual(t.loops,2);self.assertAlmostEqual(validate(t.points,t.faces),validate(self.p,self.f),10)
    def test_rotated(self):
        p=self.p[:,[2,0,1]]+[7,2,3];r=insert_section(p,self.f,0,9.1);self.assertEqual(r.loops,2);self.assertAlmostEqual(validate(p,self.f),validate(r.points,r.faces),10)
    def test_budget(self):
        with self.assertRaises(MeshBudgetError):insert_section(self.p,self.f,2,2,600)
    def test_outside(self):
        with self.assertRaises(ValueError):insert_section(self.p,self.f,2,9)
    def test_close_cut(self):
        with self.assertRaises(ValueError):insert_section(self.p,self.f,2,4+1e-10)
    def test_two_objects(self):
        p=np.vstack((self.p,self.p+[20,0,0]));f=np.vstack((self.f,self.f+len(self.p)));r=insert_section(p,f,2,2);self.assertEqual(r.loops,4)
    def test_irregular(self):
        p=self.p.copy();p[:,2]+=.15*np.sin(np.arange(len(p))*.7);r=insert_section(p,self.f,2,2.1);self.assertEqual(r.loops,2);self.assertAlmostEqual(validate(p,self.f),validate(r.points,r.faces),10)
    def test_crosses_exact_vertices(self):
        # Tetrahedron with two vertices exactly on the cutting plane.
        p=np.array([[0,0,0],[1,0,0],[0,1,-1],[0,0,1]],float);f=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
        if np.linalg.det(p[1:]-p[0])<0:f=f[:,::-1]
        r=insert_section(p,f,2,0);self.assertEqual(r.added_vertices,1);self.assertEqual(r.loops,1);self.assertEqual(len(r.edges),3)

# Test actual session history methods without a GUI runtime.
source=Path(__file__).resolve().parents[1]/'freeform_tools_mesh_edit.py'
t=ast.parse(source.read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel')
methods={'remember_topology','replace_topology','remember','undo','reset','changed'}
c.body=[n for n in c.body if isinstance(n,ast.FunctionDef) and n.name in methods];env={'np':np,'Elements':Elements,'tr':str};exec(compile(ast.Module(body=[c],type_ignores=[]),'sectionpanel','exec'),env)
class TopologyHistory(unittest.TestCase):
    def setUp(self):
        p,f=tube(12);x=self.x=env['MeshEditPanel']();x.points=p.copy();x.initial=p.copy();x.faces=f;x.initial_faces=f;x.mesh_field=SimpleNamespace(faces=f);x.history=[];x.revision=0;x.end_stage=Mock();x.cancel_area=Mock();x.redraw=Mock();x.mesh_face_node=Mock();x.selection_feedback=Mock();x.fields=[Mock()];x.ids=[1];x.element_ids=[1];x.elements=Elements(f,len(p))
        self.r=insert_section(p,f,2,2.1)
    def test_undo_topology_and_coordinates(self):
        x=self.x; x.remember_topology();x.replace_topology(self.r.points,self.r.faces);self.assertEqual(x.ids,[]);self.assertEqual(len(x.elements.faces),len(self.r.faces));self.assertIsNone(x.specular_index)
        x.remember();q=x.points+[0,0,.2];x.changed(q);x.undo();np.testing.assert_array_equal(x.points,self.r.points);x.undo();np.testing.assert_array_equal(x.points,x.initial);np.testing.assert_array_equal(x.faces,x.initial_faces);x.mesh_face_node.coordIndex.setNum.assert_called_with(len(x.faces)*4)
    def test_reset_undo(self):
        x=self.x;x.remember_topology();x.replace_topology(self.r.points,self.r.faces);x.reset();np.testing.assert_array_equal(x.faces,x.initial_faces);x.undo();np.testing.assert_array_equal(x.faces,self.r.faces);np.testing.assert_array_equal(x.points,self.r.points)
